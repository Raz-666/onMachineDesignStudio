# R2-2026-11-26.37 — automatische Konsolendiagnose ohne Dauerflut

Stand: 2026-11-30. **Zwischenstand, keine Gesamt- oder Hardware-Endfreigabe.**

## Datensicherung vor dem Weiterarbeiten

Der gelieferte lokale Workspace stand erneut auf `9cc3896` mit alten lokalen
Änderungen, obwohl .36 bereits sicher gemergt war. Zuerst alle Änderungen
inklusive ungetrackter Dateien per Stash geborgen. Der erste Fast-forward wurde
wegen der flachen Historie verweigert: kein Reset erzwungen, sondern Historie
mit `git fetch --unshallow origin` ergänzt, danach sicher auf den gemergten
.36-Stand `30c238a979b95c287d725ef598ab0a1d12e46feb` vorgezogen.

Der geborgene 6.987.006-Byte-Binärpatch ist **bytegleich** zur vorhandenen
`recovery-26.33/workspace-before-sync.patch.gz`. Alle fünf früher ungetrackten
Dateien entsprechen bytegenau dem .30-Commit `f5a8e08` (zwei wurden seitdem
absichtlich weiterentwickelt). Kein alter Patch blind angewendet, Stash erhalten.
Beleg `verification-26.37/workspace-recovery.json`. Kein Branchwechsel,
Reset, Force-Push oder Löschen alter ZIPs.

## Register #35: konkrete wiederholte R2-Erfolgsechos

Neuer Schalter **`SET_CONSOLE_VERBOSE ENABLE=1`**, standardmäßig **OFF**.
`ENABLE=0` beendet die Diagnose; ohne Parameter ebenfalls OFF. Nur exakte Werte
0 und 1 erlaubt, ungültige Eingaben brechen mit verständlicher Fehlermeldung ab.
Nur `_STATE`/RAM, kein SAVE_VARIABLE, nach Klipper-Neustart wieder OFF.
`SHOW_STATUS` nennt den Wert und die Diagnosemöglichkeit.

Nur automatische R2-Erfolgsechos in folgenden häufigen Pfaden sind opt-in:

- M104/M109/M140/M190: Temperatur-Umleitungen, nicht Heiz-/Wartehinweise.
- M106: LIVE/HOLD/SCALE-/L1-Umleitungen; Lüfterwerte und Dateiwert-Capture bleiben.
- M204: Beschleunigungsumleitung, M220: automatische L1-Kappungsmeldung.
- M221: Pre-Print-Umleitung; ausdrücklich als Live-Bedienung behandelter
  Laufzeitpfad behält seine Rückmeldung (seine bestehende Semantik unverändert).
- SET_PRESSURE_ADVANCE und SET_RETRACTION: Datei→Override-Erfolgsechos.
- APPLY_TYPE: Feature-/Shaper-Erfolgsechos. **Bestehender** Signaturfilter pro
  Feature bleibt im Verbose-Modus erhalten, keine zusätzliche Dauerflut für
  identische Features. Echte Shaper-Aus-/Wiederherstellung wird weiter ausgeführt.

Nicht nur Textsuche: **792 Alt-/Neu-Vergleiche** gegen eingefrorene .36-Makros
belegen dieselben Nicht-Konsolenbefehle für elf geänderte Hotpath-Makros,
Quiet/Verbose, Layer 1/2, Overwrites/AS SLICED, Printing/Paused/Idle und
SCALE/HOLD/LIVE. Nur die bereits vorhandenen `fecho_*`-Diagnosecache-Schreibungen
sind beim Vergleich ausgenommen (ohne Verbose muss kein Echo gecacht werden).
Nachweis `old-command-parity.json`; Makro-Druckfunktionen nicht umgeschrieben.

**Stromtest:** 1020 Zyklen (51 Objekte × 20 Lagen), jeweils M106, Datei-PA und
Retraction: **3060 → 0 direkte R2-Erfolgsechos**, gleiche Nicht-Konsolenbefehle.
Das ist ein deterministischer Offline-Render, **keine gemessene MCU-/Pi-Last**.
Die Templates werden aus echten Konfigurationsabschnitten mit Klipper-Dialekt
und aktuellen `_STATE`-Defaults geladen, State zwischen Renders angewendet.

## Was ausdrücklich sichtbar bleibt

- NOTIFY mit Info/OK/Warn/Error und LCD-Ausgabe; Alarm-/Fehlertexte nicht gefiltert.
- Explizite Live-Regler, Startentscheidung, Zustandswechsel, Pause/Runout,
  geplantes Ende, Heiz-/Wartehinweise, L2-Rückgabe und Temp-Tower-Bänder.
- Startdialog erinnert bewusst alle **8 × 2 = 16 Sekunden**, inklusive
  Micro-Move-Warnung. Kein Druck- oder Sicherheitsdialog stillgeschaltet.
- **Native Klipper-Echos** von SET_PRESSURE_ADVANCE_BASE, SET_INPUT_SHAPER,
  Heiz-Wartebefehlen etc. bleiben möglich. Kein globaler RESPOND-Interceptor.
- `Stats`/MCU-Meldungen in klippy.log, Moonraker/Mainsail-eigene Meldungen und
  Watcher-stdout/stderr im Servicejournal bleiben unangetastet.

Kein MCU-Heilversprechen: die Zahl ausgeführter Druckbefehle wird nicht pauschal
reduziert, keine Sicherheits-/Recoveryfunktion abgeschaltet. Eingrenzung realer
Shutdowns weiterhin anhand echter Pi-/MCU-Logs und Feldmessungen.

## Quellenbilanz, keine erfundene Ereignisrate

`tools/r2_console_audit.py` liefert read-only JSON mit Datei/Zeile/Abschnitt,
Anweisungsart und Aufrufklasse für alle aktiven Makro-Konsolenquellstellen.
**1116 Quellstellen: 699 RESPOND, 416 NOTIFY-Aufrufe, 1 action_respond_info.**
NOTIFY-Aufrufe und der zentrale RESPOND sind verschiedene Quellstellen, keine
addierbaren Laufzeit-Ereignisse. LCD-only M117, Kommentare, Abschnittsnamen und
Beschreibungen zählen nicht als Konsolenausgaben. Ausgabe ist in
`verification-26.37/console-source-sites.json` dauerhaft enthalten.

Hotpath, periodischer State-Watcher (Übergänge/L2/Tower), 16-s-Startdialog,
zeitversetzte Hooks sowie manuelle/indirekte Aufrufe werden getrennt ausgewiesen.
**Offen:** dynamische Häufigkeit weiterer/indirekter Aufrufe, externe Makros,
reale native Klipper-Echos und Journalraten. #35 bleibt daher **V/O/F**, nicht
als vollständige Konsolenfreiheit ausgegeben.

## Tests und Dokumentation

Neue Suite `tools/test_release37_console.py`: 10 Tests, inklusive 396
Konfigurationen für Quiet/Verbose-Parität, Stromtest, Shaper-Restore, PA-Smooth-
only, Heater-off, strengem Schalter, Warnungs-/Live-Erhalt, Quellenbilanz und
Mutationstest (fehlender Lüfterausgang wird entdeckt). In CI aufgenommen.
Ältere Makro-Render-Erfolgsechoasserts laufen jetzt **explizit mit Verbose=True**;
die echte leise Voreinstellung wird zusätzlich eigenständig getestet.

Erste lokale Testversuche waren noch nicht grün: frische Umgebung ohne Jinja,
danach neuer Test-Helper am `_STATE`-Namen in einem Kommentar statt am echten
Abschnitt hängen geblieben und Live-Feedback auf falscher Lage erwartet. Helper
verankert, L1-/L2-Fälle getrennt, nichts an der Drucksemantik dafür gelockert.
Validator fand außerdem ein Semikolon im neuen SHOW_STATUS-Text (Klipper trennt
Kommentare dort), vor Freigabe durch Bindestrich ersetzt.

MANUAL.md und PDF-Builder erklären Default/Schalter/Grenzen, Makroindex um den
neuen Befehl ergänzt: **414 Einträge, 277 öffentlich + 108 intern + 29 Hooks**.
Golden-Beweis: .37-Engine mit ausschließlich auf .36 zurückgestelltem
Release-Stempel reproduziert alle 23 alten Inhalte/Summaries bytegleich, erst
danach .37-Stempelreferenzen aktualisiert. Audio, Botanicals-Geometrie,
importierte Originale und frühere Beispiele bleiben unverändert.

**Finaler lokaler Abschluss: 50 Prüfprogramme mit Exit 0.**

- Neue Konsolensuite **10/10**, Makrorender **2078/2078**, R197 **481/481**.
- Megatest **224 Läufe / 237 Dateien / 0 Fehler**, Audit **82 Dateien / 0 Fehler**,
  Golden **23/23**, R91 vollständig grün inklusive V100/Verkettung.
- Naming **13/13**, .34-Integration **13/13**, .35-Geometrie **10/10**,
  Audio **6/6**, .30/.31-Regressionssuiten **5/5 + 11/11**.
- Zusätzlicher Override-/Flow-Nachlauf **17/17**, Kalibrier-/Pause-Guards **9/9**,
  Hardwareprofil-Leser **4/4**. Vier Parserfälle im ersten Extra-Lauf zunächst
  übersprungen, weil die optionale Referenz im frischen Workspace fehlte.
  Danach exakte gepinnte Klipper-Datei per GitHub-API geladen, vorhandenen
  SHA256 geprüft und Suite **ohne Skips** erneut ausgeführt. Referenz verbleibt
  ausschließlich lokal/ignoriert, Provenienz im JSON; keine Pi-Installation.
- Konfigurationsvalidator: **318 _STATE-Variablen, keine Fehler**;
  Menüparität sowie r165/r265 strikt grün.
- **28/28 PDF-Builder**, alle PDFs mit .37 auf Seite 1. MANUAL zusätzlich auf
  Quiet-Default, Schalter, Botanicals-Aussage und dynamische **414 Einträge**
  geprüft. Aktueller Quellenindex im PDF jetzt mit tatsächlicher Anzahl,
  außerdem Datei-Handle im Builder ordentlich geschlossen.

Erster breiter Lauf: alter .31-Doku-Test erwartete hart 413 statt nun 414.
Nicht nur Zahl erhöht: Assertion vergleicht jetzt das **vollständige aktuelle
Makroset** gegen den Handbuchindex und prüft den neuen Schalter ausdrücklich.
Ersten Fehlversuch im JSON erhalten, vollständige .31-Suite erneut grün.
Die zusätzliche PDF-Inhaltsprüfung verlangte anfangs 414, das PDF zeigte zwar
alle Tabellen, aber keine Gesamtanzahl. Diese wird jetzt aus demselben aktuellen
Index erzeugt; MANUAL neu gebaut und Inhalte/Stempel erneut geprüft.

Tatsächliche Resultate unter `verification-26.37/`. 36 frühere ZIPs unverändert,
36 relevante Audio-/Botanicals-/Original-/Beispieldateien bytegleich zu .36.
Paketprüfung separat dokumentiert. Weder ein grüner Testprogramm-Exit noch die
Quellstellenbilanz ist eine Abnahme aller historischen Testdateien oder Hardware.

## Bewusster Restumfang

Kein Abschluss des 81er-Registers. Naming-Migration weiterer Generatoren/Cake/
Previews/Toolchain (#20), Botanicals-Original-Clip-/Kugelgelenke/Finnenstützen,
weitere O-Aufträge und reale Passungs-/Druck-/Timing-Abnahme bleiben offen.
Die .33-Audioklangbasis und die Opt-ins für seltene Idle-Töne/Space-Intro werden
in dieser Runde nicht verändert; kein Host→MCU-Beeper-Fallback hinzugefügt.
