# Pruefbelege 26.82: gemeinsame Z-Sperre fuer vier historische LCD-Tasten

Vertrag und Grenzen: `docs-notes/CALIBRATION-Z-26.82.md`.
Vier BABYSTEP-Aliase delegieren bei active/abort_pending/cleanup_pending an
FLOW_SD_Z; keine eigene Offsetbewegung, kein falscher Sound-Erfolg bei
Ablehnung. Initiale Heizphasen und offene Fehlersperren kein Z-Bypass;
+/-0.12mm im SD-Test absichtlich gesperrt. Normale Bodies parsergenau erhalten.

Die neue Suite prueft sechs gepinnte echte VirtualSD-Reader, nativen Dispatch
und PauseResume mit simulierten Geraeten. Offsetgeraet ist Recording-/
Statusdouble, kein Hardware-/MCU-/Motorbeweis. Running und paused uebernehmen
+0.04mm in die naechste positive Extrusionsbewegung und stellen am Ende den
gespeicherten Offset wieder her. Weitere Orakel: Bett-/Hotend-Heizgate, echte
Temp-Zwischenstufe mit expliziter Benutzerpause, beide injizierten Fehler mit
bewegungslosem Cancel-Retry. Isolierte Latch-/Phasen-/Zustands-/NaN/Inf-
Mutationen sind Robustheitstests; normale Nicht-Kalibrierung idle/printing/
paused sowie fehlendes SD-Makro sind ausdrueckliche Status-Doppelgaenger.
LCD-Zuordnung und Body-Gleichheit gegen .81 separat geprueft.

Historische Fixture: exakt geparste .81-Bodies aus 4a511f2, SHA gepinnt.
Zwei Gegenzeugen: Bewegung waehrend offenem Cleanup (+0.12 ueber 0.5-Grenze)
und Bewegung waehrend initialem Heizgate trotz ablehnender dedizierter Taste.
Vor-Fix-Regression scheitert absichtlich an fehlendem MOVE_SPEED=2 ueber alle
sechs Werkzeuge. Erster Versuch traf vorher Sound-Status, nach reinem Sound-
transportdouble wiederholt; keine Produkt-/Bewegungsassertion abgeschwaecht.
Erster Produktlauf: 12 Tests, ein Fehler und ein Fehlschlag. Jinja float mit
String-Default lieferte bei garbage einen String statt NaN: Produkt umgebaut
auf float(none), explizite Zahlpruefung VOR Addition. Temp-Test setzte fehlende
Benutzerpause voraus: korrigiert auf echten PAUSE/RESUME am nativen Gate,
keine direkte Latchmanipulation. Beide Korrekturtests gruen, Logs erhalten.
Finale Suite um Freigabe nach Cancel/Finish auf 13 Methoden erweitert.

24 zusaetzliche strukturierte Reader-Szenarien (vier je Werkzeug), sechs
Produzenten bytegleich .81. Keine Geometrie, FIFO, Ergebnisformel, Heizgrenze
oder Bauteiltoleranz geaendert. 23 Goldens mit altem In-Memory-Stempel gegen
.81 belegt; nur Release-Stempel in beiden Legacy-Engines geaendert.

Final: 13/13 Z-, 14/14 Motion-, 14/14 Cleanup-, 13/13 Stopp- und 13/13
Temperaturtests unter Shapely 2.2.0 und 1.8.5.post1 erfolgreich:
67 Testmethoden je Umgebung. Alle acht lokalen Workflow-Schritte exit 0:
2078/2078 Makrochecks, 23/23 Goldens, R197 481/481, 82 Auditdateien ohne
Fehler, 224 Megatestlaeufe/237 Dateien ohne Fehler. GitHub-Quell-CI
47405677000 auf 94ac57b completed/success, PR-64-Mergebaum identisch zum
Quellbaum. Alle 28 PDFs neu gebaut, Stempel/Hashes geprueft. Vier normale
Alias-Bodies nach Entfernen des aeusseren Guards parsergenau gleich .81.
Vollstaendiges ZIP mit 3351 Dateien aus genau diesem Quellcommit:
exakte Git-Blobs/Modi/CRC/Sidecar, zwei komplette Bauten bytegleich.
Historische Archive .69 bis .81 unveraendert. Paket-/Belegcommit folgt
separat; Quell-CI-Erfolg bezeichnet nicht den spaeteren selbstreferentiellen
Paket-/Belegstand. Keine Gesamtfreigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische Druck-,
Haftungs-, Passungs-, Montage-, Hardware-Heizschutz- oder MCU-Stoppzeitfreigabe.
