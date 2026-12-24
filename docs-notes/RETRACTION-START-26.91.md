# 26.91: Retract erst nach der Startentscheidung

## Drei konkret beseitigte Startfehler

PRINT_START rief _APPLY_OV_RETRACT bereits beim Oeffnen des Dialogs auf.
Damit konnten gespeicherte Werte nativ wirken, obwohl noch niemand Overrides
gewaehlt hatte oder anschliessend abbrach. _RUN_PRINT_START setzte ausserdem
die Unretractgeschwindigkeit auf die Retractgeschwindigkeit statt auf den
eigenen konfigurierten Wert. Markierter und alter Legacy-Core schrieben drei
ret_*-Spiegel blind hinter den Dateiinterceptor: dessen freundliche Ablehnung
konnte alte Firmware bei neuen (falschen) RAM-Werten hinterlassen.
Historische .90-Makros bleiben SHA-fixiert als Gegenbeispiele vorhanden.

## Gemeinsamer nativer Startpfad

Kein Retract-Apply mehr in PRINT_START vor der Entscheidung. Dialog oeffnen
und Entscheidung Cancel speichern laesst native Retractwerte unveraendert.
_RUN_PRINT_START uebergibt sein explizites APPLY=0|1 an _START_RETRACTION,
NICHT ein eventuell veraltetes ignore_overrides-Flag. Auch _APPLY_OVERRIDES_CORE
fuehrt dieselbe gepruefte Anwendung mit APPLY=1 aus. Kein Umweg durch den
Dateiinterceptor, kein synthetischer File-Capture und keine doppelten Spiegel.

APPLY=0 liest keine gespeicherten Retract-Praeferenzen. APPLY=1 ersetzt nur
die jeweils aktivierte Laenge/Retractgeschwindigkeit/Unretractgeschwindigkeit.
Die Basis jedes Feldes ist sein eigener printer.cfg-Wert; fehlt ein solcher
Eintrag, wird ausschliesslich der tatsaechliche aktuelle native Status dieses
Feldes genutzt. Insbesondere kein ru=rs und keine erfundenen .75/20/35-Defaults.
Extra bleibt der tatsaechliche aktuelle native Wert wie .89/.90; kein neues
Extra-On, keine gespeicherte Extra-Ersatzquelle. Das ist KEIN Versprechen,
einen vom Slicer nicht gesetzten Extra-Wert auf einen besonderen Wert zu
resetten. Spaetere Datei-SET_RETRACTION-Befehle behalten ihren .88-Vertrag.

Vor Writes effektive Laenge/Extra endlich >=0, beide Geschwindigkeiten endlich
>=1 und endliche Laenge-plus-Extra-Summe pruefen. Native Annahme vor vier RAM-
Spiegeln und Retract-Erfolgsmeldung. Keine SAVE_VARIABLE-/File-/Live-Flag-Writes
im Helfer. Fehlendes optionales Modul bei expliziten E-Dateien: keine erfundenen
Werte oder Spiegel, nur erklaertes Ueberspringen; kein behaupteter nativer Erfolg.

CHECK=1 validiert schreibfrei. _RUN_PRINT_START und Legacy-Core rufen diesen
Check vor ihrer ersten ausgegebenen Wirkung auf, also vor Homing/Heizkommandos
oder anderen Core-Einstellungen. Bei ungueltigen aktivierten Praeferenzen oder
benoetigten Werten bricht der Start klar ab, statt mit vermeintlich neuen
Werten weiterzulaufen. Vor der nativen Annahme spaeter nochmals validieren.
Interne Syntax exakt APPLY=0|1, optional CHECK=0|1, keine weiteren Parameter.

Gleiche sechs SD-/abort_pending-/cleanup_pending-/native Pre-BEGIN-Sperren.
Direkter Helfer ohne CHECK meldet nur die bestehende RESPOND/M117-Sperre;
Start-Preflight CHECK=1 wirft einen Fehler und stoppt damit die ganze normale
Startsequenz vor deren Writes. Bestehende SD-Pause/Weiter/Abbruch bleiben nutzbar.

## Keine umfassende Transaktion oder globale Prioritaetsabnahme

Native Ausnahme nach Wirkung kann Firmware neu und Spiegel alt lassen. Fehler
nach dem fruehen Check (z.B. waehrend Aufheizen oder nativer Annahme) rollen
bereits ausgefuehrte Infrastruktur-/Heizkommandos NICHT automatisch zurueck.
Kein physisch gepruefter Start oder automatischer Heizungs-Rollback behauptet.
Die komplette Nicht-Retract-Infrastruktur ist in diesen Routingtests gedoubelt.

SET_LIVE_RETRACTION bleibt in .91 ausdruecklich RAM/current-only: spaetere
Datei-/Profilbefehle duerfen nach bestehendem Vertrag aendern. Ein bleibender
per-key LIVE-Prioritaetslock ist NICHT implementiert. Der generische
SET_OVERRIDE_VALUE kann weiterhin vor _APPLY_OV_RETRACT speichern; eine spaetere
Ablehnung rollt dies nicht zurueck. PA/Flow/Temperatur/Accel und der gesamte
AS_SLICED-Start sind damit NICHT pauschal als 1:1 freigegeben. Geschlossen ist
der oben beschriebene Retract-Entscheidungs-/Basis-/Annahmeweg, nicht das ganze
MASTER-/Prioritaetsproblem. _APPLY_OV_RETRACT und explizites Drive-Profil behalten
ihre .89/.90-Policy unveraendert; kein naiver Ignore-Guard in diesen Helfern.

## Belege und unveraenderte Grenzen

20 neue Methoden: volle PRINT_START -> Pending-Entscheidung oder Dialog/Waiter
-> _RUN-Ketten (AS_SLICED, With-Overrides, Legacy, ohne Dialog, beide alte Ignore-
Zustaende), 32 Masken-/Apply-/Ignore-Kombinationen, native G10/G11-E-/Feed-Worte,
CHECK ohne Writes, config/native Fallback, fehlerhafte Werte und optionale Module,
Ausnahme vor/nach nativer Wirkung, Legacy-Core und historische Gegenbeispiele.
Sechs echte gepinnte SD-Reader jeweils paused/running, beide initialen Heizgates,
erstes Reactor-Yield vor BEGIN, Cancel-/Cleanupfehler mit Retry, einzelne Latches
vor fehlendem Kontext. Originalhandler-Pin/SHA wie .86-.90, keine ersetzte
native Retract-Implementierung. Config/Status/Geraetetransport und normale
Nicht-Retract-Startinfrastruktur sind Doubles; keine physische Extrusion.

Zwei alte Renderproben pruefen jetzt Delegation UND deren nativen Output, statt
dass die alten inline Strings weiter in _RUN stehen muessen. Keine globale
optionale Firmware-Attrappe in Minimalfixtures. Alle sechs Produzenten,
LCD-Menuequelle, kompakter JSON-Export und Exporter bytegleich .90; Engines
nur Versionsstempel. 23 alte Goldens vor/mit altem In-Memory-Stempel und nach
bewusstem Refreeze, 28 PDF-Neubauten/Stempel/Hashes, zwei Shapely-Umgebungen,
volle Workflows, exakte Quell-CI und zwei vollstaendige Produkt-ZIPs separat.

Feste 128-MiB-/10000-Reviewgrenzen, unveraenderte Filter und historische Archive/
Belege. Neue 28 native Logs gemeinsam verlustfrei TAR/XZ mit Memberhashes,
Workflowlogs wie bisher verlustfreie Deltas gegen unveraenderte .87-Basis.
MASTER/A38/C39/Botanicals/32607/93061 bleiben insgesamt offen. Ausschliesslich
bestehende .3-mm-Duese und 53451-Sondernahtzugabe, keine erfundenen Originaldaten,
keine physische Druck-/Passungs-/Montage-/Hardwarefreigabe.
