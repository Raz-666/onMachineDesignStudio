> Zentrale aktuelle Aufgaben und Übergabe: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md). Diese Datei ist historische Quelle.

## Nutzerregel: Testzugang und Entscheidung über den Druck (2026-12-12)

Entwickelte Funktionen dem Nutzer zum Testen zugänglich machen; nicht allein
wegen fehlender Testdrucke, ausstehender physischer Abnahme oder eigener
Einschätzung der Druckbarkeit sperren. Bekannte Grenzen und tatsächlichen
Implementierungsstand verständlich nennen, ohne Testbarkeit oder Fertigstellung
vorzutäuschen. Die Entscheidung über Test und Druck trifft der Nutzer.
Notwendige Prüfungen auf gültige Eingaben, Dateiintegrität und technische
Ausführbarkeit bleiben als solche kenntlich; sie sind keine Druckfreigabe.
Aufgaben zusammenhängend bearbeiten und nicht für bekannte Zwischenschritte
unterbrechen.

> Gesamtstatus: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md). Aeltere Staende sind Historie.

## Aktueller Teilschritt .105: Duesen und Display implementiert

Bricks/Blocks0.2/0.4/0.6-Vertrag, echte LCD-Konfigduese/Feinteileempfehlung,
Blocks-Z-/Wand-/Loch-/Kettenkorrekturen und sicherer Offline-STL/ZIP-Intake.
Nicht bloss neue Tests. Uploads analysiert;32607/93061 noch kein Druckjob.
Botanicals1 erzeugtes Komplettpaket/61 Katalogeintraege;20 bekannte Inventare
mit diesen Teilen,13 fehlende Inventare. Vollstaendige Profilvalidierung,
MASTER/A38/C39, restliche Botanicals und physische Feldabnahme bleiben offen.
Details/konkrete Restarbeit: [PARTS-NOZZLE-DISPLAY-26.105.md](PARTS-NOZZLE-DISPLAY-26.105.md).
Nachfolgende alte Staende sind Historie, nicht neu als abgeschlossen melden.

> Aktueller konsolidierter Status nach .96: [AKTUELLE-AUFGABEN.md](AKTUELLE-AUFGABEN.md).
> Aeltere Staende unten sind Historie, keine erneute Offen-/Fertigmeldung.

## .96: Retract-LIVE-Prioritaetsblock softwareseitig geschlossen

Vier native Schluessel, RAM-Pins nur fuer explizite LIVE-Eingaben; schlagen
Datei/gespeicherte Werte/Drive/Start auch AS_SLICED. Alle beteiligten Writer
und echte Startketten integriert. Explizite schreibfreie Freigabe per Feld/
ALL und fuenf LCD-/Webaktionen. Pins ueberleben normales Reset/Ende/Abbruch,
nicht Klipper-Neustart. Roh-Captures und gewuenschte Savewerte bleiben getrennt.
21 neue Methoden; Vertrag LIVE-PRIORITY-26.96.md. Kein nativer-/Save-Rollback.
Andere globale Parameter/Profilvalidierung, MASTER/A38/C39/Botanicals/
32607/93061 und physische Druck-/Pass-/Montagefreigaben bleiben offen.

## .95: Materialauswahl/Presets umgehen die SD-Sperren nicht mehr

SET_MATERIAL (auch APPLY_PRESET=0) und SAVE_MATERIAL_TEMPS vor allen Reads/
Saves/PACE/Sync/Erfolg gesperrt: active/abort/cleanup, native printing/paused-
Kalibrierprefixe inklusive pre-BEGIN. Alte entsperrte Inhalte/Reihenfolge und
Defaults bleiben unveraendert; 23/1/11 Saves, kein nativer Apply/Reset.
14 neue Methoden, Vertrag MATERIAL-PROFILES-26.95.md. .92/.93/.94 erhalten.
Andere Writer/Materialprofilvalidierung, dauerhafte LIVE-/globale AS_SLICED-
Prioritaet, MASTER/A38/C39/Botanicals/32607/93061 und Hardwarefreigaben offen.

## .94: CLEAR_OVERRIDES umgeht die SD-Sperren nicht mehr

Sperre vor allen 66 Saves/Feature-Sync/Erfolg, einschliesslich nativer
printing/paused-Prefixe, pre-BEGIN und abort/cleanup. Kein FORCE-Bypass.
Historische Zielliste/Reihenfolge unveraendert; falsche 1:1-Zusage entfernt.
Kein nativer Reset, keine heimliche Erweiterung auf travel/andere Writer.
14 neue Methoden, Vertrag CLEAR-OVERRIDES-26.94.md. .93/.92-Policies erhalten.
Dauerhafte LIVE-/globale AS_SLICED-Prioritaet, weitere Writer und MASTER/
A38/C39/Botanicals/32607/93061 sowie physische Freigaben bleiben offen.

## 26.93: Retract-Praeferenzschalter abgesichert

Drei TOGGLE_OVERRIDE-Namen: SD-/Fehler-/pre-BEGIN-Sperren vor jedem Save,
Einschalten nur mit gueltigem eigenen Wert/Flag, OFF kann defekte Werte
entschaerfen. Bleibt reine Praeferenz, keine native Wirkung oder falsche
Current-ON-Zusage. 15 neue Methoden, Vertrag RETRACT-TOGGLE-26.93.md.
.92-Werteditor Save-vor-Apply ist bereits behoben (RETRACT-PREFERENCES-26.92.md).
Dauerhafte LIVE-/globale AS_SLICED-Prioritaet, weitere Praeferenzwriter und
MASTER/A38/C39/Botanicals/32607/93061 sowie physische Freigaben bleiben offen.

## 26.91: Retractwerte erst nach Startentscheidung nativ anwenden

Kein gespeicherter Retract-Apply beim Dialogoeffnen/Abbruch. Gemeinsamer
_START_RETRACTION fuer markierten und Legacy-Start, explizites APPLY statt
altem Ignore-Flag, eigene konfigurierte Unretractgeschwindigkeit. Schreibfreier
Preflight vor Startwirkungen, native Annahme vor vier Spiegeln; keine erfundenen
Fallbacks oder synthetischen File-Captures. 20 native/SD-/Startkettenmethoden.
Vertrag RETRACTION-START-26.91.md. LIVE bleibt RAM/current-only, generischer
Save-vor-Apply und globale andere Parameterprioritaeten separat offen.
MASTER/A38/C39/Botanicals insgesamt offen, keine physische Freigabe.

## 26.90: Direct-/Bowden-Preset nativ und waehrend SD geschuetzt

SET_EXTRUDER_DRIVE: fruehe sechs SD-/Fehler-/Startfenstersperren, nur TYPE,
aktuelles Extra pruefen/erhalten, native Annahme vor RAM und Speicherung,
fehlendes Modul ohne falsche Zusage. Bestehende Konstanten/Z-Hop-Policy;
Caller-/AS_SLICED-/LIVE-Prioritaet offen, kein Geraete-/Save-Rollback.
15 native/SD- plus 3 semantische Exportproben. Nur generierter Menue-JSON-
Whitespace kompakt: alle Strukturen/Actions/Hashes/Quellen gleich, feste
Reviewlimits, historische Archive/Belege unveraendert. Vertrag DRIVE-PROFILE-26.90.md.
MASTER/A38/C39/Botanicals bleiben insgesamt offen, keine physische Freigabe.

## 26.89: gespeicherte Retract-Anwendung und verlustfreie Reviewreserve

_APPLY_OV_RETRACT: nur aktivierte gespeicherte Schluessel nativ, all-off echter
No-op, Gesamtvalidierung vor Writes, native Annahme vor vier RAM-Spiegeln,
SD-/Fehler-/Startfenster gesperrt. 18 neue native/SD-Methoden. Vorherige Saves
und native Wirkung sind kein Rollback; Caller-/AS_SLICED-/LIVE-Prioritaet offen.
Reviewmanifest nur whitespace-kompakt, selbes Schema/alle Dateien/Hashes,
128 MiB und 10000 Dateien unveraendert, alte Manifeste lesbar. Vier neue
Kapazitaetsproben, kein Beleg/Archiv geloescht. Vertrag APPLY-RETRACTION-26.89.md.
MASTER/A38/C39/Botanicals bleiben insgesamt offen, keine physische Freigabe.

## 26.88: SET_RETRACTION-Dateiinterceptor nativ repariert

Extra wirklich weitergeben, ausgelassene native Werte erhalten, gespeicherte
Overrides nur pro aktiviertem Schluessel. Roh-/effektive Werte vor Writes
pruefen; native Annahme vor File-/RAM-Spiegeln, reine Abfrage ohne Reset.
Gleiche sechs SD-/Fehler-/Startfenstersperren; 18 neue native/SD-Methoden.
Vertrag `RETRACTION-INTERCEPTOR-26.88.md`. Live-/Profil-/Printstart-Prioritaet,
_APPLY_OV_RETRACT und Gesamt-MASTER/A38/C39/Botanicals bleiben offen.
Keine physische Freigabe. Logs verlustfrei gegen unveraendertes .87 komprimiert.

## 26.87: separater Live-Retraction-Setter jetzt nativ geprueft

SET_LIVE_RETRACTION: nur gelieferte Felder nativ, alle vier Werte vor Writes
validiert, native Annahme vor RAM, Abfrage ohne Reset, fehlendes Modul ohne
Ersatzwerte. Gleiche sechs SD-/Fehler-/Startfenster-Sperren wie beim .86-
Extra-Setter. 20 neue native/SD-Testmethoden einschliesslich aller vier
unveraenderten LCD-Eingaben und historischer Gegenbeispiele. Nur aktueller
Firmware-/RAM-Zustand, KEINE persistente oder Printstart-Prioritaet; alte
falsche Erfolgsaussage entfernt. Vertrag: `LIVE-RETRACTION-26.87.md`.
Andere Override-/Datei-/Profilwege und MASTER/A38/C39/Botanicals/32607/93061
bleiben offen; keine physische Freigabe.

## 26.86: alter Extra-Unretract-Setter wirkt jetzt im nativen Handler

SET_UNRETRACT_EXTRA nutzte den falschen nativen Parameternamen und meldete
Erfolg trotz unveraendertem Firmwarewert. Korrekt UNRETRACT_EXTRA_LENGTH,
endliche/atomare Eingabepruefung, fehlendes Modul klar abweisen, aktuelle
Statusabfrage statt alter Praeferenz, nativer Aufruf vor Speichern/Spiegeln.
SD-active/beide Fehlersperren/natives Startfenster blockieren den alten Setter.
Echte gepinnte SET_RETRACTION/G10/G11-Handler offline geprueft, kein physischer
Extrusionsbeweis. Anderer Live-Setter nicht pauschal abgenommen. Details:
`UNRETRACT-EXTRA-26.86.md`. MASTER/A38/C39/Botanicals/32607/93061 offen.

## 26.85: falsche Layer-Pause-/Ende-Vormerkungen im SD-Test sperren

SET_STOP_AT_LAYER, PAUSE_NEXT_LAYER, PAUSE_AT_LAYER und interner _END_AT_LAYER
pruefen active/beide Fehlersperren/natives versioniertes SD-Startfenster vor
allen Parametern/Seiteneffekten. Keine wirkungslose Zusage oder Vormerkung fuer
spaetere Drucke, kein nackter nativer Cancel am gemeinsamen Stopp vorbei.
Direkte SD Pause/Weiter/Abbruch bleiben bedienbar. Vorhandene Normalplaene
werden nicht geloescht; ausserhalb der Sperre alte Bodies unveraendert.
Details: `CALIBRATION-LAYER-PLANS-26.85.md`. Keine Hardwarefreigabe;
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen.

## 26.84: alte Tower-/Layer-Steuerung waehrend SD-Kalibrierung sperren

TEMP_TOWER_START/STOP und LAYER_MARK duerfen weder Heizziele noch fremde
Layer-/L2-/Pause-/Ende- oder Praeferenzwerte in die sechs SD-Kalibrierungen
schreiben. Sperre vor allen Seiteneffekten bei active/beiden Fehlersperren
und im nativen versionierten SD-Startfenster vor _BEGIN. Eigene SD-Stufen,
Layerzaehler und Z/Fan bleiben getrennt wirksam, Normaldruck-Bodies identisch.
Vorher eingeschaltetes altes tt_active bleibt bewusst fuer Normaldrucke
bestehen (bei Bedarf dort Stop waehlen). Details: `CALIBRATION-TOWER-HOOKS-26.84.md`.
Keine Hardwarefreigabe; MASTER/A38/C39/Botanicals und 32607/93061 offen.

## Nutzerumfang 26.40: neue Kataloge OHNE Backlog-Reset

Neue Anhänge erweitern den Auftrag, sie ersetzen keine alten Aufgaben.
REGISTER-81, A38-01..24 samt Analyse-Quellenindex und C39-01..13/B39-ALL bleiben
verbindlich. Insbesondere echte steuerbare Kalibrierungs-SD-Jobs/Mesh/Brim sind
weiter Offline-Umbauarbeit, nicht auf Feldabnahme verschoben.

.40 integriert die gelieferten Rebrickable/LDraw- und RC-Quellenadapter,
SQLite-/Seitenkatalog, getrennte persistente Teilelisten, Originalmesh-OBJ/BOM-
Export und die bestehende globale Generatorqueue. Aktiver alter nativer
Bricks-Katalog/Figurenzweig deaktiviert, alte Daten/Consolefunktionen erhalten.
Quell-Setinventar ist NICHT Originalmontage oder druckfertiges Komplettkit;
RC-Quellenkollektionen noch ohne verifizierte Kit-BOM. Keine Vollerledigung.

Verbindlicher Vertrag: `docs-notes/GENERATOR-GRUNDREGELN.md`.
Umfang, Einrichtung, Bedienung, Limits und Reste: `docs-notes/KATALOGE-26.40.md`.
Zusätzlich A38-06-Teilbug repariert: globales STOP/SKIP auch im Busy-Yield-Warten.

## Vorrangiger Nutzerumfang ab 26.39

Konkrete Befunde/Abnahmen: `docs-notes/KALIBRIERUNG-NUTZERBEFUNDE-26.39.md`.
.39 repariert Schrauben-LCD/Positionierung, Bridge-Stuetzgeometrie/Adhaesion,
Mesh-/PID-/Parameterbedienung und versteckten Resonanzbaum. **Nicht fertig:**
C39-09..12: direkte Kalibrier-Makros in echte kontrollierbare Druckjobs umbauen,
Abbruch/Pause/Babystepping/Luefter, gemeinsame Mesh-/Erstschicht-/Brimregeln.
Das ist die hoechste naechste Offline-Umbauprioritaet, kein F-Abnahme-Vorwand.
Riemen: echte gefuehrte Messung noch offen, Luftrechteck ist nur Diagnose.
Botanicals: Nutzer will ALLE originalgetreu, Referenzen selbst zuordnen;
nicht immer erneut Teilenummern beim Nutzer zur Voraussetzung machen.

## Aktueller Ergänzungsstand 26.38 — 2026-11-30

Nutzerauftrag: auch unfertige/versteckte Aufträge unter `analyse/` nachverfolgen;
Botanicals **originalgetreu mit denselben Teilen und Montageergebnis**, keine
vereinfachte Ersatzversion. Der reguläre Export erzeugt deshalb nur explizite
BLOCKED_REFERENCE-Prüfberichte, solange Originalidentität/Teile/Montage fehlen.
Alte native Modelle und Daten bleiben erhalten, erfüllen diesen Auftrag nicht.

Aktive Aufgabenführung gemeinsam lesen:
`docs-notes/REGISTER-81-26.31.md` (ursprüngliche 81 Positionen),
`docs-notes/ANALYSE-RESTAUFTRAEGE-26.38.md` (24 Zusatz-/Restpakete),
`docs-notes/MASTER-TODO.md` (historische Detailforderungen/Entscheidungen).
Der neue Quellenindex erhält 1259 überlappende Belegdatensätze; das sind weder
1259 neue Aufgaben noch eine Einzelabnahme. Kein altes E/Checkbox-Häkchen
wird automatisch zum aktuellen Vollständigkeitsbeweis. Hardware-/D-Sperren
bleiben wirksam. ZIP/Commit/Push/Merge bleiben Pflicht bei jedem Sicherungsstand.
Nachweis: `docs-notes/RELEASE-26.38-VERIFICATION.md`.

---

## Sicherungsstand R2-2026-11-26.37 — 2026-11-30

Register #35: wiederholte automatische Override-/Feature-Erfolgsmeldungen
standardmäßig still. `SET_CONSOLE_VERBOSE ENABLE=1` aktiviert sie gezielt,
`ENABLE=0` beendet die Diagnose; nur RAM, nach Klipper-Neustart wieder OFF.
Status, NOTIFY, Warnungen/Fehler, Heiz-/Wartehinweise und explizite Live-Regler
bleiben sichtbar. Native Klipper-Echos/Stats und Watcher-Servicejournal werden
nicht gefiltert. 792 Alt-/Neu-Renders mit gleichen Nicht-Konsolenbefehlen;
1020 Lüfter-/PA-/Retraction-Zyklen: 3060 -> 0 R2-Erfolgsechos bei gleicher
Befehlsfolge. Quellstellenbilanz und Grenzen dokumentiert, kein MCU-Heilversprechen.
Erneut zurückgesetzten Workspace per Stash geborgen; identischen Altpatch und
frühere Dateien belegt, nach Historiennachladen sicher auf gemergte .36 gebracht.
Nachweis: `docs-notes/RELEASE-26.37-VERIFICATION.md`. Register weiter offen,
insbesondere Naming-Restmigration und Botanicals-Originalgelenke/Finnenstützen.

---

## Sicherungsstand R2-2026-11-26.36 — 2026-11-30

Register #20: aktive additive Naming-Pilotmigration für direkte Range/Texture-
Ausgaben (Tool zuerst, keine Unterstriche, Historie hinten, a/b/c/aa). Fertige
Dateien atomar ohne Überschreiben veröffentlicht; Altbestände nicht umbenannt.
**Weiter offen:** übrige Generatoren, Cake, Previews und Toolchain-Endnamen.
MANUAL-PDF-Native-Botanicals-Aussage und Versionskopf korrigiert; echte
Original-Clip-/Gelenkteile und Finnenstützen weiterhin offen. Nachweise/ZIP/PR:
`docs-notes/RELEASE-26.36-VERIFICATION.md`. Kein Gesamtabschluss des Registers.

---

## Sicherungsstand R2-2026-11-26.35 — 2026-11-30

Echte native Botanicals-STL-Kits/Platten für 25 Pflanzen × drei Haltungen,
bemaßte Montage-PDF/SVG; Originalkatalog bleibt separat erhalten. Keine exakten
Clip-/Kugelgelenknachbauten, keine erzeugten Finnenstützen, kein direkter Druck.
Bricks/Kit-Röhrenpfade und erste Kit-Lage korrigiert; physischer Fit bleibt offen.
Register #36: 226 Presets / 113 Muster (zwei je Muster). #75: Ein-Paket-Strategie
entschieden. #74: aktueller begrenzter Klipper-Quellenabgleich belegt. Optionaler
Space-Intro-Opt-in bleibt default OFF; neue Hörprobe und Regression vorhanden.
Workspace-Rücksetzung sicher geborgen; ZIP/Commit/PR-Merge siehe
`docs-notes/RELEASE-26.35-VERIFICATION.md`. **Kein Gesamtabschluss:** ursprüngliche
O-Aufträge (u.a. Dateinamenschema #20 und Gesamttesthygiene #67) bleiben offen.

---

## Sicherungsstand R2-2026-11-26.34 — 2026-11-30

Neue Benutzeraufträge: eigene Host-Roboterstimme (21 Namen/33 Varianten),
seltenes opt-in Idle-Repertoire, strikte Host/Beeper-Trennung; Botanicals als
Bricks-Unterkategorie und gemeinsame Bricks/Kit-Passungsdaten; Blocks-STL-Export.
**Botanicals bleibt Plan-JSON/PDF: echte organische Meshes fehlen im Anhang.**
Keine vollständige Offline- oder Hardware-Endfreigabe. Nachweis und offene
Integrationsgrenzen: `docs-notes/RELEASE-26.34-VERIFICATION.md`.

---

## Audio-Sicherungsstand R2-2026-11-26.33 — 2026-11-30

Pi-bestätigte Audiofehler jetzt im Paket behoben; neue eigene 16-Bit-Stimme
mit Hörprobe (Hörabnahme der neuen Stimme noch offen). Keine vollständige
Projekt-Endfreigabe. Nachweise: `docs-notes/RELEASE-26.33-VERIFICATION.md`.
81-Punkte-Restumfang bleibt offen, ältere Statusabschnitte folgen historisch.

---

## Synchronisierter Sicherungsstand R2-2026-11-26.32 — 2026-11-30

26.31 bleibt erhalten. 26.32 führt die zwischenzeitlichen GitHub-CI-Änderungen
sicher zusammen (ohne Reset/Force-Push); Produktlogik bleibt gleich,
Versionsstempel und alle 28 PDFs sind neu gebaut. Weiterhin keine Endfreigabe
und noch kein Arbeitsstand-Merge nach main. Aktueller Nachweis:
`docs-notes/RELEASE-26.32-VERIFICATION.md`; der detaillierte 81-Punkte-Restumfang
bleibt `docs-notes/REGISTER-81-26.31.md`.

---

## Maßgeblicher Sicherungsstand R2-2026-11-26.31 — 2026-11-30

**Zwischenstand, keine Endfreigabe.** Kein Workspace-Verlust festgestellt;
.30 bleibt unverändert erhalten. Neu: abgeschnittenen Setup-Schlussteil und
Recovery-Menü restauriert (ohne LED-Schicht), Preview-0/Fan-Randfälle,
OBJ-Datenschutz, Readiness-/Range-Metadatensignatur und Dateikollisionen
korrigiert. Dokumentationsprüfungen sauber, Makroindex 407, Texturkatalog 113,
alle 28 PDF-Builder lauffähig; neue Release-Regressionssuite 11/11.

**Nicht alle Offlineaufträge sind fertig.** Insbesondere Dateinamenschema #20,
die weiteren O-Zuordnungen und der abschließende Gesamt-Teststatus dürfen nicht
pauschal als Feldarbeit oder erledigt bezeichnet werden. Noch kein main-Merge.

- Aktuelle 81-Punkte-Einordnung: `docs-notes/REGISTER-81-26.31.md`.
- Nachweise, tatsächliche Nachläufe und Restumfang:
  `docs-notes/RELEASE-26.31-VERIFICATION.md`.
- Frühere Tabellen/Statusmeldungen darunter sind historische Befunde, kein
  aktueller Vollständigkeitsnachweis.

---

## Sicherungsstand R2-2026-11-26.30 — 2026-11-30

**Aktueller, maßgeblicher Zwischenstand:** Kein Workspace-Reset festgestellt.
Die Änderungen aus Paketen 1–4 und die Testreparaturen liegen vollständig vor;
beide Postprozessor-Dateien sind byte-identisch. Dieser Stand wird mit einer
eigenen ZIP, Commit und Push gesichert, ist aber **noch keine vollständig
abgenommene Endfreigabe**. Frühere Statusangaben unten sind Historie.

Grün nach erneutem Lauf: `config_validator.py`, `menu_sync_check.py`,
`test_release_regressions.py` (5/5), `r81_golden_check.py` (23/23).
Die Makro-Vollprüfung läuft separat. Doku-Abgleich r165/r265 hat noch echte
veraltete Angaben (Texturkatalog, Makro-Index, Inventar); PDF-Neubau und die
abschließende Testbatterie sind offen. Nicht als erledigt ausgeben.
Details und Fortsetzungsplan: `docs-notes/RELEASE-26.30-VERIFICATION.md`.
Die nächste Sicherung erhält eine neue Versionsnummer; ZIP .30 nie überschreiben.

---

# TASK-TRACKER — Komplette Aufgaben-Rekonstruktion (46 Punkte)

**Status:** Aktives Tracking-Dokument (auf Wunsch des Users als dauerhafter Vermerk im Repo).
**Quelle:** Vollständige Chat-Kommunikation (`/tmp/arena-coding-uploads/unsere_vollständige_Arena_Kommunikation.txt`, 9001 Zeilen) + direkter Code-Abgleich.
**Erstellt:** Release R2-2026-11-26.23 (Commit-Serie bis `61fffad`).
**Zweck:** NICHTS geht mehr verloren. Jede Aufgabe ist hier vermerkt — mit Status und Code-Beleg.

---

## GRUNDREGELN (stetig geltend, vom User explizit)

1. **Alle Aufgaben kommentiert / geschrieben / vermerkt** — der ganze Chat bleibt im Auge, nicht nur der letzte Prompt.
2. **Jede Aufgabe wird systematisch in der Liste erfasst und nacheinander abgearbeitet** — kein reaktives Verhalten auf den jeweils letzten Prompt.
3. **Bei jedem Schritt / jeder Pause wird eine fortlaufend nummerierte Release-ZIP gebaut — OHNE AUSNAHME**, unabhängig davon, wie sinnvoll sie erscheint. ZIPs werden **nie überschrieben**; jede ZIP bekommt ihre eigene fortlaufende Versionsnummer.
4. **Immer kommentieren, immer committen und immer pushen** — Arbeit wird sofort gesichert (Rebase/Reset-Verluste sind mehrfach vorgekommen).
5. **Nichts löschen** — bei Unterschieden/Konflikten **mergen**, die Engine/Daten behalten, in der alle Änderungen drin sind.
6. **Nur vollständige, saubere Lösungen** — kein halbes Entfernen, keine „Blendung": es wird offen gesagt, was im Code ist.
7. **Keine Zahlen/Features erfunden** — Status gilt nur, wenn Code-Beleg vorliegt; ansonsten „offen / zu verifizieren".

**Legende:** `[ERLEDIGT]` = im Code vorhanden & verifiziert · `[TEILWEISE]` = teilweise umgesetzt, Rest offen · `[OFFEN]` = nicht umgesetzt / zu prüfen · `[BELEG]` = Code-Beleg verzeichnet.

---

## TEIL A — Laut Dokument erledigt (Code-verifiziert), Punkte 1–14

| # | Aufgabe | Status | Code-Beleg / Verweis |
|---|---------|--------|----------------------|
| 1 | STL-Export | `[ERLEDIGT]` | Export-Pfade in Werkzeug-Makros vorhanden (8/8 exportiert). |
| 2 | OBJ-Export | `[ERLEDIGT]` | Neu hinzugefügter Export-Typ, in Engine/Makros vorhanden. |
| 3 | R286 Feature-Tagging-Audit | `[ERLEDIGT]` | 36/36 Features geprüft; Feature-Tagging in `tools/r2_postproc.py` (R286) vorhanden. |
| 4 | `CANCEL_PRINT_BASE` wieder definiert (MCU-Shutdown-Fix) | `[ERLEDIGT]` | Definiert in `macros/06_temp_controls.cfg` + `macros/08_print_start_stop.cfg`; in 4 Makros referenziert. |
| 5 | Zwei Engines in EINE zusammengeführt | `[ERLEDIGT]` | Commit `eca5be1`; `tools/r2_postproc.py` == `tools/r2_postproc_next.py`, **SHA256 `3bac7032…`**, 35503 Zeilen, 0 Konflikte. |
| 6 | PP-Engine-Switch-Makros truthful (No-Op nach Vereinigung) | `[ERLEDIGT]` | Commit `c6da80e`; Switch-Makros auf No-Op umgeschrieben. |
| 7 | Audio-Quellen-Auswahl | `[ERLEDIGT]` | Quellenauswahl in Audio-Makros vorhanden. |
| 8 | Range-Start-Fix | `[ERLEDIGT]` | `SET_LAYER_RANGE` in `macros/08_print_start_stop.cfg`; Start-Logik korrigiert (Doppelbestätigung = offen, siehe #25). |
| 9 | Menu-Sync-Guard | `[ERLEDIGT]` | Commit `54d4fd3`; `tools/menu_sync_check.py` → `[ok] menu export in sync (sha a42ed44f65b1)`. |
| 10 | Live-Tuning-Variablen deklariert (_STATE) | `[ERLEDIGT]` | Commit `5091b89`; `macros/01_state.cfg` (310 `_STATE`-Vars). **Runtime-Wirkung = offen**, siehe #22/#36. |
| 11 | LCD-Umlaute transliteriert (non-ASCII → ASCII) | `[ERLEDIGT]` | Commit `a6ae70f`; `macros/06_temp_controls.cfg`, `macros/17_generator.cfg` bereinigt. |
| 12 | ZIP-Build-Exklusion (Alt-ZIPs nicht einpacken) | `[ERLEDIGIT]` | `tools/build_release_zip.py`: `import fnmatch` + `fnmatch.fnmatch(f, pat)`; 26.22 = 30 MB, 0 Alt-ZIPs. |
| 13 | LED-Komplett-Entfernung | `[ERLEDIGT]` | Commits `e6f5585` + `44609f6`; Inventar `docs/LED_LEGACY_INVENTORY.txt` (246 LED-Verte in 13 Dateien, erhält Kunde); Werkzeug `tools/strip_leds.py`. WebUI-Fake-Farbeffekte zusätzlich entfernt. |
| 14 | Release-ZIP-Serie 26.1–26.22 | `[ERLEDIGT]` | 22 ZIPs, alle im Repo **trackt** mit aktiven Download-Links. |

**Teilweise unklar (wurde als erledigt gemeldet, aber Endverifizierung fehlt):**

| # | Punkt | Status | Hinweise |
|---|------|--------|----------|
| 15 | Gasket-6-G0-Z-Moves | `[TEILWEISE]` | Code-Fragmente existieren; finale Verifikation der 6 G0-Z-Moves fehlt — **nicht final abschließen**. |
| 16 | Label-Base-Schrift in Schicht | `[TEILWEISE]` | Schrift-Setzung vorhanden; Endverifizierung der Basis-Schrift pro Schicht fehlt. |
| 17 | PIXEL-Retirement | `[TEILWEISE]` | Rücknahme des PIXEL-Features nicht final verifiziert. |
| 18 | Input-Shaper-LCD-Eintrag | `[TEILWEISE]` | Menü-Eintrag/Routine vorhanden; Funktionsverifizierung offen. |

---

## TEIL B — Offen / neu, Punkte 19–36

| # | Aufgabe | Status | Hinweise |
|---|---------|--------|----------|
| 19 | Top-auf-Top-Regel | `[TEILWEISE]` | Teilweise umgesetzt; vollständige Regelabsicherung offen. |
| 20 | Frame-Rückwand-Breite +1 mm | `[OFFEN]` | **NICHT umgesetzt** — in der Geometrie/Generator-Konfiguration fehlt die Anpassung. |
| 21 | L2–L5-Text | `[OFFEN]` | Texte nicht verifiziert / fehlend — prüfen, ob L2–L5 korrekt gesetzt werden. |
| 22 | Stamp-Schrift | `[OFFEN]` | **NICHT umgesetzt** — Schriftausführung des Stamp-Features fehlt. |
| 23 | Lüfter-Pre-Print-Menü | `[TEILWEISE]` | Menü vorhanden (`__preprint __material __mX __fan` in `menus/lcd_menues.cfg`); vollständige Funktion offen. |
| 24 | Velocity-Runtime (Live-Tuning wirkt nicht) | `[OFFEN]` | Anzeige zeigt 100 %, Drehungen tun nichts — Runtime-Wirkung der `SPEED_SCALE`-Variablen zu verifizieren (`macros/10_live_tuning.cfg`). |
| 25 | Retraction-Klarheit | `[OFFEN]` | Retraction-Parameter/anzeige ist nicht klar formuliert — klären und einheitlich machen. |
| 26 | Naming-Schema (Unterstriche / Tool-zuerst) | `[OFFEN]` | **NICHT umgesetzt** — Schema in Engine (`_rng_src_tag`, `_dedupe_gen_fname`) nicht angewandt. |
| 27 | Vasen-Schichtzählung | `[OFFEN]` | `;LAYER_CHANGE`-Logik in Engine vorhanden; Zählung nicht final verifiziert. |
| 28 | Range-Doppelbestätigung / blauer Bildschirm | `[OFFEN]` | CONFIRM-Logik (`_START_CONFIRM_WAITER`) in `macros/08_print_start_stop.cfg` — Doppelbestätigung und blauer Bildschirm **nicht klar**, zu diagnostizieren. |
| 29 | Crash-Ordner-Scan | `[OFFEN]` | Scan-Routine für Crash-Ordner fehlt / nicht implementiert. |
| 30 | **Range-Tool: „Range error"** | `[OFFEN]` | **Korrektur:** „Range-Rover" war ein **Versprecher** — es ist das **Range-Tool-Problem „Range error"** (blauer Bildschirm / Range-Feld). **NIEMALS „Range Rover" weitergeben** — dieser Begriff in keiner Liste. Engine-Logik (`make_range`, Spirale-Synthese) gefixt; Watcher/Render-Pfad & LCD-Feld-Problem **noch nicht vollständig isoliert/verifiziert**. |
| 31 | MCU-Shutdown beim Aufheizen / Homing | `[OFFEN]` | **Nicht diagnostiziert** — MCU-Shutdown unter Aufheizen/Homing prüfen. |
| 32 | Textur-Horizontalstreifen | `[OFFEN]` | **NICHT behoben** — Textur-Verzerrung (Horizontalstreifen) offen. |
| 33 | Druckgeschwindigkeit inkonsistent | `[OFFEN]` | Geschwindigkeiten variieren — Ursache im Code suchen (Priorität 6). |
| 34 | Scale X/Y-Tool: mittlerer Einstellungspunkt | `[ERLEDIGT]` | **R285-Fix (26.24):** `apply_scale` erweitert auf 3 Z-Punkte (Bottom→Middle→Top) mit bezier/linearer Interpolation; Middle X/Y + Position + Curve im LCD-Menü (`__scale __midx/__midy/__midpos/__midcurve`), Registry + `TOOL_VAR_MAP` + Adapter angepasst. Ohne Middle = byte-identisch zum klassischen Taper. |
| 35 | Feature-Listen falsch / nicht steuerbar | `[OFFEN]` | Feature-Listen stimmen nicht oder sind nicht steuerbar — prüfen und korrigieren (Priorität 5). |
| 36 | Velocity-Live-Tuning (vorgehende Benennung) | `[OFFEN]` | siehe #24 — runtime-Wirkung ist das Kernproblem. |

---

## TEIL C — Neue Aufgaben aus diesem Chat (14 Punkte), 37–50

| # | Aufgabe | Status | Code-Beleg / Verweis |
|---|---------|--------|----------------------|
| 37 | LED-Entfernung (komplett) | `[ERLEDIGT]` | siehe #13. |
| 38 | Engines vereint (Merge, nicht löschen) | `[ERLEDIGT]` | siehe #5. |
| 39 | PP-Switch-Makros truthful | `[ERLEDIGT]` | siehe #6. |
| 40 | Menu-Sync-Guard | `[ERLEDIGT]` | siehe #9. |
| 41 | Live-Tuning-Variablen deklariert | `[ERLEDIGT]` | siehe #10 (Deklaration; Runtime offen → #24/#36). |
| 42 | LCD-Umlaute → ASCII | `[ERLEDIGT]` | siehe #11. |
| 43 | ZIP-Build-Exklusion (fnmatch) | `[ERLEDIGT]` | siehe #12. |
| 44 | Toolchain `TOOLCHAIN_ADD` → Absturz nach ~2 s | `[ERLEDIGT]` | **WURZEL BEWEIST & BEHOBEN (26.24):** `toolchain_steps.py`-Scale-Adapter reichte `scale_xy_mid` usw. an `apply_scale` weiter, das sie **nicht akzeptierte** → `TypeError: apply_scale() got an unexpected keyword argument 'scale_xy_mid'` → Scale-Kettenschritt stürzte. Durch die R285-Middle-Erweiterung ist der Aufruf gültig; Chain-Läufe (scale / taper / middle / middle+taper) verifiziert, valides G-Code. |
| 45 | Range-Tool: Absturz / blauer Bildschirm | `[OFFEN]` | **PRIORITÄT 2** — siehe #28. |
| 46 | Texturing-Verzerrung | `[OFFEN]` | **PRIORITÄT 3** — siehe #32. |
| 47 | Velocity-Live-Tuning zeigt 100 %, Drehungen tun nichts | `[OFFEN]` | **PRIORITÄT 4** — siehe #24/#36. |
| 48 | Feature-Listen falsch / nicht steuerbar | `[OFFEN]` | **PRIORITÄT 5** — siehe #35. |
| 49 | Druckgeschwindigkeit inkonsistent | `[OFFEN]` | **PRIORITÄT 6** — siehe #33. |
| 50 | ScaleXY-Mitte (middle-Faktor) | `[ERLEDIGT]` | **PRIORITÄT 7 — BEHOBEN** — siehe #34 (R285-Fix, Release 26.24). |

> **Anmerkung:** Die Punkte 37–50 entsprechen den 14 Chat-Aufgaben; die Prioritäten 1–7 gelten für die **offenen Funktionsbugs** und sind die aktuelle Abarbeitungsreihenfolge.

---

## PRIORITÄTSREIHENFOLGE — Offene Funktionsbugs (aktuelle Reihenfolge)

1. ~~Toolchain-Absturz~~ **`[BEHOBEN 26.24]`** (`TOOLCHAIN_ADD` → Absturz nach ~2 s) — Wurzel: `apply_scale`-Signatur; siehe #44.
2. **Range-Tool-Absturz / blauer Bildschirm** — Druckvorbereitung bricht ab.
3. **Texturing-Verzerrung** — Oberflächenbiludung durch Textur-Projektion.
4. **Velocity-Live-Tuning (runtime)** — 100 %-Anzeige, keine Wirkung.
5. **Feature-Listen falsch / nicht steuerbar**.
6. **Druckgeschwindigkeit inkonsistent**.
7. ~~ScaleXY-Middle~~ **`[BEHOBEN 26.24]`** — Engine auf 3 Z-Punkte erweitert; siehe #34/#50.

---

## WORKSPACE-RESET / SYNCHRONISIERUNGS-PROTOKOLL

**Problem (mehrfach vom User mitbekommen):** Lokale Arbeitsbereiche werden extern zurückgesetzt / neu ge-cloned — lokale HEAD landet auf einem Basis-Commit, während die Session-Commits nur noch auf dem Remote existieren. Arbeit scheint „verloren".

**Beweis & Wiederherstellung (diese Sitzung erneut):**
- Lokale HEAD war `06e460a` (frischer Clone), Session-Commits (`44609f6` … `61fffad`) waren lokal **nicht** vorhanden.
- `git fetch origin` → Remote-Branch `origin/arena/6ce4402e-onmachinedesignstudio` trug **alle** Commits bis `61fffad`.
- **Maßnahme:** `git reset --hard origin/arena/6ce4402e-onmachinedesignstudio` → vollständige Wiederherstellung, Working-Tree sauber.
- Untracked Dateien blieben erhalten und wurden wieder trackt (`docs/LED_LEGACY_INVENTORY.txt`, `tools/strip_leds.py`).

**Verbindliche Regel:** **Jeder Commit wird sofort gepusht.** Nie wieder eine Arbeitssitzung enden, ohne den Remote auf den lokalen Stand zu setzen. Vor jedem Build prüfen, ob lokal und Remote synchron sind.

---

## AKTUALISIERUNGSPROTOKOLL (jeder Schritt wird hier vermerkt)

| Datum / Version | Änderung | Status | Commit |
|----------------|-----------|--------|--------|
| 2026-11-26.23 | Dokument angelegt; LED-Inventar + `strip_leds.py` trackt; Wiederherstellung nach Reset protokolliert. | `[ERLEDIGT]` | (dieser Commit) |
| 2026-11-26.24 | **Toolchain-Absturz behoben (Wurzel: `apply_scale`-Signatur)** + **ScaleXY-Middle implementiert** (3 Z-Punkte, LCD-Menü, Registry, Adapter); TASK-TRACKER aktualisiert. | `[ERLEDIGT]` | (dieser Commit) |
| 2026-11-26.26 | **STL-ENTFERNUNG WIEDERHERGESTELLT** (Regression durch `442e17d`: Engine `_stl_export`/Makro `STL_EXPORT`/Menü `__stl`/CLI `--stl` waren wieder da → `test_stl_mesh` 8 Errors) + **Range-Excerpt-PRINT_END als letzte Zeile** (Megatest-Tail-Gate); r81 re-frozen (26.25b-Klasse). |
| 2026-11-26.27 | **Release 26.27 + PR #35 MERGED**: Versions-Stamps R2-2026-11-26.27; **LCD-safe Texture-Keys** (Stoff längs->Stoff langs, Reißverschluss->Reissverschluss - 12864-LCD garblt non-ASCII, Build-Gate config_validator erkannt, behoben); ZIP 26.27 trackt. R81-Referenzen auf 26.27-Stamps re-frozen (A/B: pr byte-identisch). PR #35: **MERGED** (dd0a8d3). |
| 2026-11-26.26-CI | **PR #34 CI-`suite` COMPLETE GREEN — CI-Fix-2 abgeschlossen**: 31 stale macro_render-Tests modernisiert (Texture-Gruppe R175/R214/R286/R266, Flow-Gruppe R59/R73/R92.1, Generator-Guard GEN_* mit `ps_state='idle'`, R224 TEXTURE/BUMPS, R98, R104.2 inkl. **`_R2_CONFIG`-Carrier-Regression restauriert**, R106 velocity, R111 M106 → R287-Passthrough, R120 LED-Blink, R135 Menü-Inventar, Watcher-Counts 4/8→5/9); Suite **2074/2074**. `drift-ci`-Step entfernt (LLM-Tool, kein Provider/suite → blockierte alle Suite-Steps). R81-Golden-Referenzen auf 26.26-Stamps re-frozen (A/B: pr byte-identisch). CI-Push-Run + PR-Run: **13/13 Steps GREEN**. |
| 2026-11-26.25 | **RANGE-ERROR-FIX:** R286-Regression (verursacht durch Commit `442e17d`/26.20) vollständig restauriert: Engine `start=max(1,…)`, Watcher R283-Pre-Scan `sp`→`src_path` + Duplikation entfernt, Makro `start<1`, LCD `__from` min 1 / `__to` min 2 + Clamps; Release 26.25 gebaut+trackt. | `[ERLEDIGT]` | `b4c8ea9` + `9cbe955` |
| 2026-11-26.28 | **Fix-Phase (BLUR, SET_AUDIO_SOURCE/R2_AUDIO_PLAY, LCD-Menüs, Stamp-Sync)** + Release-ZIP 26.28 trackt. | `[ERLEDIGT]` | PR #36/#37 |
| 2026-11-26.29 | **Alle Gruppe-A Code-Lücken geschlossen:** `r2_hw_survey` + `led_enabled=0`, `SET_LAYER_RANGE CONFIRM=1` (`PRESS AGAIN`), `SET_FAN_HARD` (Live + Pre-Print Layer-2), `CALIBRATE_STEPS`/`CALIBRATE_BELT` LCD-Menüs, `nozzle_clean_on` Schalter (Wartung + System), `__labels __set __flp` entfernt, `_overhang_scan` in beiden Engines restauriert; `macro_render_test` 2078/2078, `r81_golden_check` 23/23, `megatest` 0 FAIL; Release-ZIP 26.29 trackt. | `[ERLEDIGT]` | Release 26.29 |

**Regel:** Bei jeder abgeschlossenen/veränderten Aufgabe → Status hier aktualisieren, committen, pushen.
