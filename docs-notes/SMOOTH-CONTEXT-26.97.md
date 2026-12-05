# .97 – begrenzte Gueltigkeit abgeschlossener Smooth-SD-Ergebnisse

Nur `SMOOTH_SD_RESULT SEG=<ganze Linie>`: kein Gesamt-M01-/MASTER-Abschluss.
Die anderen fuenf Werkzeuge bleiben gemaess Ergebnismatrix offen. .96-LIVE-
Retract-Prioritaet, SD-/Abbruch-/Cleanup-Sperren bleiben unveraendert.

## Vertrag

BEGIN speichert Schema 1, eingefrorene Sweepwerte/Job, deklariertes Material,
Nozzle-/Filamentdurchmesser, rotation_distance und gear_ratio aus Klippers
Konfiguration, Material-Temperatur-/Fan-Vorgaben sowie vorhandene relevante
Temperatur-/Fan-/PA-/Flow-Praeferenzen. Wirkliche Testziele fuer Hotend/Bett,
initialer Fan und PA der Messlinien stehen getrennt unter `test`.
Fehlende/unplausible Pflichtdaten erzeugen keinen vertrauenswuerdigen Datensatz.
Der Capture-Helfer akzeptiert nur einmalig den frischen aktiven Smooth-Start;
der oeffentliche Ergebnisbefehl akzeptiert ausschliesslich SEG.

Nur der normale FINISH-Pfad publiziert das Ergebnis. Zur Uebernahme muessen
Save-Datensatz und RAM-Zeuge identisch und Kontext/Praeferenzen aktuell gleich
sein. Eine wirksame `FLOW_SD_FAN`-Aenderung ist verriegelt, auch nach Rueckkehr
zum alten Fanwert. Ein wirkungsloser Befehl bleibt unschaedlich. Unterschiedliche
PA-Messlinien werden ebenfalls verriegelt. Sweepeditor-Edits und normales
Abkuehlen veraendern weder Kontext noch eingefrorene Rechnung.

Neustart ohne RAM-Zeuge, Legacy/defekte/extern veraenderte Save-Daten,
abweichendes Material/Hardware/Praeferenzen, nichtganzzahlige/ungueltige Linie,
aktiver/pausierter Druck und Abbruch-/Cleanup-Zustaende lehnen vor Save, nativer
PA-Aenderung, Bewegung oder Erfolgsmeldung ab. Kein heimliches Heizen.
Wertuebernahme delegiert weiter an den vorhandenen `PA_SMOOTH_RESULT`-Pfad;
keine neue Storage-Transaktion oder Rollback-Zusage.

## Nachweis und Grenzen

`tools/test_release99_smooth_context.py`: gepinnter echter GCode-/VirtualSD-
Dispatch mit simulierten thermischen/mechanischen Geraeten. Die SHA-fixierte
.96-Fixture belegt vorherige Uebernahme nach Materialwechsel, die aktuellen
Gegenproben belegen write-freie Ablehnung. Vorhandene 20 Smooth-Tests erhalten;
nur der bisher erfolgreiche Referenzlauf bekommt nun bekannte Material-/
Hardwaredeklarationen statt erfundener Defaults. CI fuehrt die neue Suite aus.
Abschlussmesswerte/Logs: `verification-26.97/summary.json`, nach Qualifikation.

Keine physische Duesen-/Spulen-/Extrudererkennung. Ein ungemeldeter Umbau oder
manipulierendes Administrator-GCode kann nicht erkannt werden. Der Vertrag
vergleicht aktuelle Deklarationen, nicht jeden vergangenen zwischenzeitlichen
Profilwechsel. Der Fan-Latch betrifft den unterstuetzten SD-Fanpfad, PA den
Messlinienpfad, nicht beliebige direkte *_BASE-/Adminbefehle. Kein pauschaler
Kontextschutz fuer `PA_SMOOTH_RESULT VALUE=...`: dieser bleibt ein expliziter
manueller Rechner/Editor mit bestehenden Grenzen. Kein vollstaendiger
physikalischer Provenienznachweis fuer alle Testbedingungen.

## Historische Evidenz

Unveraenderte .87-Pruefsummen bleiben bestehen. Die grosse damalige
`macro-precommit.txt.gz` liegt verlustfrei als `.gz.delta.xz` vor:
`python tools/restore_evidence_delta.py docs-notes/verification-26.87/macro-precommit.txt.gz.delta.xz NEUE_DATEI`.
Header, Rohtext und exakter urspruenglicher gzip-Container werden SHA-geprueft;
keine Logkuerzung, ZIP-Loeschung oder Lockerung der Reviewgrenzen.

Auch .86 `workflow-06.txt.gz` liegt als gleichnamiger `.delta.xz` vor, exakt
rekonstruierbar mit demselben Werkzeug und unveraenderter SHA256SUMS-Datei.
