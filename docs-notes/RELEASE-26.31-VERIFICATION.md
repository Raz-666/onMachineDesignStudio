# Sicherungsstand 26.31 – Verifikation und ehrlicher Restumfang

Datum: 2026-11-30. Branch: `arena/c9270225-onmachinedesignstudio`.
Vorgänger: Commit `f5a8e088ae64e25feaec20c6f34fa75f268b3b4d`, ZIP .30.
Die ZIP .30 bleibt unverändert. **Zwischenstand, keine Endfreigabe und noch
kein Merge nach main.** Die 81 Registerpositionen sind einzeln in
[REGISTER-81-26.31.md](REGISTER-81-26.31.md) eingeordnet.

## Neue Produktkorrekturen

- **Setup-Schlussteil wiederhergestellt:** Die LED-Entfernung hatte setup.sh
  nach KAMP abgeschnitten. RAM-/Dienstübersicht, optionale ZRAM-/Swapangebote,
  Zusammenfassung und Wiederholungsangebot aus dem historischen Stand
  `9ed0f08` zurückgeführt – ohne die entfernte LED-Installation. Check-Modus,
  EOF, Fremdprofile und unveränderte Nutzerabschnitte erneut simuliert.
- **Recovery-Menü wiederhergestellt:** `System > MCU Recovery` schaltet die
  vorhandene Host-Recovery. Kein LED-Modul und keine zusätzliche MCU-Last.
- **Fan-Randfälle:** HARD 0 bleibt als aktiver fester Nullwert erhalten;
  gespeicherte SCALE-Änderungen übersteuern aktives HARD nicht kurzzeitig.
  HARD aus respektiert die erste Schicht. M106 merkt auch dynamische
  Dateikurven und S0. Material-L2-Einstellung überschreibt keine aktive
  absolute Live-Wahl. Kompatibilitätspfade bleiben erhalten; der vollständige
  Zwei-Modi-Audit ist damit noch nicht pauschal abgeschlossen.
- **Preview-only:** numerisches `gen_out=0` wird nicht mehr durch `or 1` zu
  Queue/Selektion. String- und Zahlenformen sind getestet.
- **Dateisicherheit:** `.obj.gcode` wird im SD-Browser wie `.stl.gcode` als
  Datenexport blockiert, statt als G-Code gestartet. Reguläre G-Code-Dateien
  bleiben startbar.
- **Benennung/Kollisionen:** Versionsbuchstaben in Quellnamen korrekt
  entfernen, vorhandene Buchstabensuffixe weiter deduplizieren, bei restlos
  belegten Namen explizit verweigern statt überschreiben. Texturversionen
  laufen jetzt über V99 weiter; 113 Muster lassen sich im selben Ordner
  tatsächlich erzeugen. Das komplette verlangte neue Namensschema ist noch
  offen, siehe Register #20.
- **Readiness/Metadaten:** alle Schablonenplatten und Toolchain-Endergebnis
  vor Ready/Selektion finalisieren; Metadatenfehler blockieren Ready.
  Range schreibt sein Druckende vor der Signaturberechnung. Metadaten bleiben
  vor der terminalen M107/PRINT_END-Sequenz, PRINT_END bleibt letzte Zeile,
  ein sofortiger zweiter finalize-Aufruf ist byte-identisch und schreibt nicht.
- Beide Postprozessor-Dateien bleiben byte-identisch.

## Dokumentation und PDFs

- MANUAL enthält den vollständigen Katalog aus 113 Mustern auf 15 Menüseiten.
- Makroindex aus Code regeneriert: 407 Einträge = 272 öffentliche Makros,
  107 interne Makros und 28 delayed_gcode-Hooks.
- PDF-Makroindex liest denselben MANUAL-Abschnitt statt defekter, veralteter
  JSON-Kopie. Die übrige illustrierte Prosa ist weiterhin explizit zu pflegen,
  keine Behauptung einer vollständigen automatischen Markdown-Konvertierung.
- TEXTURING-Katalog liest die mehrzeilige Konfiguration; fehlende manuelle
  Kurztexte nutzen echte Musternamen/-beschreibungen, Presetzählung dynamisch.
- PREPRINT/POSTPROCESSING erzeugen ihre Messproben prozesslokal und schicken
  sie durch den echten aktuellen Postprozessor. Ein sauberer Checkout braucht
  keine ungetrackten statprobe.gcode-Dateien mehr.
- Alle 28 PDF-Builder erfolgreich neu ausgeführt; erster vollständiger
  Nachbau zusätzlich mit pypdf geprüft: 28/28 erste Seiten tragen .31.
  Abschließender Nachbau nach der Metadatenkorrektur wird unten protokolliert.
- `r165_doc_check` sauber; `r265_manual_check --streng` ohne Abweichung.

## Testreparaturen sind begründet, keine pauschale Abschwächung

- PIXEL-/9-Schriften-/Flip-Erwartungen durch die beschlossene 8-Schriften-
  Oberfläche und echten SMOOTH-Fallback ersetzt.
- Mehrfachstempel nicht länger fälschlich verweigern; zwei echte Labelobjekte
  werden gezählt. Dichtungs-Z-Verfahren zwischen Layer- und Feature-Tag zulassen.
- Rahmen-Skins von äußerem Bottom/Top und internen Vollschichten unterscheiden;
  aktuelle Noppen-Z-Geometrie prüfen. Velocity-Menü enthält zusätzlich Speed%.
- Reset-Test erlaubt zusätzliche VELOCITY-Grenze neben ACCEL, statt die
  tatsächliche vollständige Reset-Zeile abzulehnen.
- Watcher-Busy-Zählung nach LED-Entfernung an die realen Hold-/Releasepfade
  angeglichen; andere Sicherheitsbedingungen bleiben bestehen.
- Installerfixtures kopieren nur Releaseinhalt, nicht sämtliche alten ZIPs
  (vorher mehr als 1 GB pro Test und Prozessabbruch). Audioauswahl konsumiert
  zwei Antworten vor dem Geometriewizard; SAVE_CONFIG ist kein Teil des
  letzten Nutzerabschnitts.
- Stage7 prüft Pfadlänge (29 Strecken × 28 mm), nicht Stückzahl in einer
  längengewichteten Statistik. Reine E-Retracts sind in der Generatormatrix
  erlaubt, negative XY-Druckextrusion bleibt verboten.
- Versteckte Kompatibilitätszeilen hatten Inline-Kommentare hinter `{False}`;
  Webauswertung wurde dadurch null/undecidable. Kommentare stehen jetzt auf
  eigenen Zeilen, fünf boolesche Enable-Ausdrücke sind gezielt getestet.
- Web-Buildkennung aus Engine statt alter hartcodierter R280-Annahme.
- r197 prüft berechnete Endzeit gegen die echten eigenen Wege; eine kleine
  Range mit Floor/Brim muss nicht zwingend kürzer dauern als die Quelle.
  Der dabei gefundene echte Idempotenzfehler wurde im Produkt behoben.
- Wörterbuchlauf: technische Audio-/Preset-/Parameterwörter nach Sichtung
  explizit freigegeben; Formatplatzhalter nicht als Wörter behandeln.
  Fremdsprachige Benutzer-Meldung ins Englische übersetzt. Keine globale
  Deaktivierung des Spellchecks; optionales `pyspellchecker` wurde installiert.

## Bisher gesicherte Ergebnisse

| Prüfung | Ergebnis |
|---|---|
| Erste serielle Gesamtbatterie | 120 Suiten, 106 Exit 0; 14 nicht grün, Ausgangslage – nicht Endstand |
| Konfigurationsvalidator / Menü-Sync | fehlerfrei / synchron; 317 STATE-Variablen, 2425 Menüsektionen |
| Release-.30-Regressionssuite | 5/5 |
| Neue `test_release31_regressions.py` | 11/11 inkl. Range-Idempotenz, Preview 0, Fan-Randfälle, Modellschutz und Readiness-Reihenfolge |
| r81 Golden | 23/23 nach begründetem Re-Freeze, siehe unten |
| r110 Installersimulation | alle 10 Profile inkl. Setup, Update, EOF/check, Idempotenz, Flat-ZIP-Refusal und Literalheilung |
| r142 Coverage | 142 Checks, 0 Fehler |
| r142 Spelling mit Wörterbuch | 1968 Benutzerstrings, 0 Verdachtsfälle |
| r216 Shape / Stage7 | 18/18 bzw. 37/37 |
| r217 Generatormatrix | 1423 Checks, 0 Fehler |
| r218 WebUI | 26/26 |
| r238 | 67 Checks, 0 Fehler; alle Muster werden end-to-end texturiert |
| r244 Recovery | 26 Checks, 0 Fehler |
| r91 Simulation | vollständig erfolgreich, inkl. 120 eindeutiger Texturausgaben über V99 hinaus |
| Systemtest | 214 Checks, 26 Dateien, 0 Fehler |
| Audit Sweep | 82 Dateien, 0 Fehler |
| Makro-Vollprüfung vor letzten zwei Korrekturen | 2076/2078; ungültige Semikolonmeldung und alter reiner STL-Stringtest korrigiert, abschließender Lauf unten |

### Golden-Änderung

Referenzen wurden bewusst zweimal aktualisiert: zunächst nur wegen Release
.31, danach wegen der behobenen Metadatensignatur-/Endsequenzreihenfolge.
Range-Endkommandos sind jetzt Teil der gehashten endgültigen Datei; damit
ändern sich deterministischer Signaturstempel und Metadatensignatur. Kein
Versuch, diese Produktänderung als reine Versionsänderung zu verschweigen.
Normaler Check ohne `--update` anschließend 23/23 erfolgreich.

## Abschließende Läufe und Paketprüfung

Alle gestarteten Schlussprüfungen sind abgeschlossen. Dauerhafte Einzelbelege
stehen in `docs-notes/verification-26.31/`.

| Abschließender Lauf | Ergebnis |
|---|---|
| macro_render_test, seriell/isoliert | **2078/2078**, Exit 0, 357.58 s |
| r197_gen_sweep danach | **480 Checks, 0 Fehler**, Exit 0, 47.64 s |
| r234_field_check danach | **38/38**, Exit 0, 63.33 s |
| Megatest mit ausreichender Laufzeit | **224 Läufe, 237 Dateien, 0 Fehler**, Exit 0 |
| Alle 28 PDF-Builder nach Metadatenfix | **28/28 Exit 0** |
| PDF-Inspektion am endgültigen Baum | **28/28 Erstseiten mit .31**, Seitenzahlen und SHA256 gespeichert |

Drei letzte Testursachen sind ebenfalls explizit korrigiert: Der ruhige
HOST_CHECK-Test las noch die echte Sandbox-Last statt seines Szenarios
(`/proc/loadavg` nun nur in diesem Test gemockt; echte Überlasttests bleiben).
r197 verlangte die Signatur als allerletzte Zeile, obwohl PRINT_END jetzt
korrekt dahinter bleibt; Footer- und Idempotenzprüfung bleiben strikt.
Der historische G0-Installer benötigt seinen damaligen 03_leds-Include:
dieser existiert jetzt ausschließlich im temporären historischen Testprofil,
nicht im heutigen Produkt. Die historische Commitversion wird tatsächlich
geladen, nicht versehentlich die aktuelle Version getestet.

Die erste 120er-Batterie wird nicht umgeschrieben: ihre 14 roten/abgebrochenen
Suiten sind durch erfolgreiche, dokumentierte Einzel-/Gruppennachläufe
überholt. Es wurde danach nicht noch einmal ein einziger zusammenhängender
120er-Lauf am fertigen ZIP durchgeführt. Das ist von einer vollständigen
Offline-Aufgabenabnahme klar zu unterscheiden.

## Noch offen – ausdrücklich Offlinearbeit

1. Vollständiges Dateinamenschema ohne Unterstriche, Tool zuerst, alte Tags
   hinten und gewünschte a/b/c-Semantik (#20). Teilweise Kollisionsreparaturen
   ersetzen diese Implementierung nicht.
2. Preset-Zählung belegt eine weitere echte Lücke: 113 Muster mit genau einem
   Preset pro Muster, statt der geforderten mindestens zwei. Einzelzählung in
   `verification-26.31/preset-coverage.json`. Alle weiteren O-Zuordnungen in REGISTER-81-26.31.md abschließend in konkrete
   Test-/Code-Belege oder neue Implementierungen auflösen (u.a. Presets pro
   Muster, Konsolenhäufigkeit, Paketstrategie, Erweiterungswünsche).
3. Vor der Endfreigabe die vollständige Testbatterie nochmals am fertigen
   Releasebaum seriell ausführen. Die zuerst roten Suiten sind durch die
   obigen erfolgreichen Nachläufe behoben; keine Hardwareausrede daraus machen.
4. PDF-Prosa außerhalb des gemeinsamen Index nicht pauschal als vollständig
   synchron bezeichnen. Reproduzierbarer Bau beweist keinen Satz-für-Satz-Audit.
5. Erst nach belegtem Abschluss aller Offlinepunkte abschließende ZIP erstellen
   und PR nach main mergen. Nutzerautorisierung zum späteren Merge besteht.

## Echte Feldprüfung (nicht mit obiger Offlinearbeit vermischen)

Pi-/MCU-Timing, reale RAM-Last, Audioausgabe/ALSA-Hardware, LCD-Klickfolgen,
Passungen, Haftung, sichtbare Texturstreifen und tatsächlich erreichbare
Druckgeschwindigkeiten benötigen Hardware/echte Drucke. Keine Nutzer-
printer.cfg wurde verändert. Keine vollständige Druckerfreigabe behauptet.
