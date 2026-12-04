# Pruefbelege 26.76

26 Temperatur-SD-unittests (inklusive fuenf importierter Kalibrier-Guards)
unter Shapely 2.1.2 und 1.8.5.post1 erfolgreich. Echte gepinnte Klipper-
Dispatch/VirtualSD/PauseResume-Implementierungen mit simulierten Geraeten.
Drei zusaetzliche vollstaendige SD-Reader-Laeufe mit korrigiertem Statusschema:
Default 250 Layer/1300 Moves, aufsteigend 10/88, Dezimalfall 18/132.
Jeder Blockgate samt Ziel/Ist vor simulierter Waermeuebertragung und Park-Z
aufgezeichnet. Alle complete, Heizer aus, MCR restauriert; keine Hardwareabnahme.

Wichtiger zusaetzlicher .75-Fix: Schichtzaehler liegt in Klippers Status unter
print_stats.info.current_layer, nicht auf oberster Ebene. Retract-Abschluss
korrigiert, gemeinsames Test-Statusmodell dagegen berichtigt. Unveraenderte
GPLv3-Upstream-Datei print_stats.py aus demselben gepinnten Commit wie der
SD-Reader hinzugefuegt. Positivtest fuer Temp/Retract und gezielte negative
Mutation auf den alten flachen Zugriff. Die .75-Tests hatten diesen API-Fehler
nicht erkannt; kein physischer Erfolg wird daraus nachtraeglich behauptet.

Initiale Testdiagnosen bleiben erhalten: Ein externer Abbruch ohne laufenden
simulierten Reactor-Worker wartete in echtem VirtualSD.do_pause; Tests auf
reale Worker-/Gate-Grenzen korrigiert. Z war im Benutzer-Pause-Kuehlgate noch
von der allgemeinen Druckphasen-Sperre blockiert; eng begrenzte Temp-Ausnahme
nur bei gehomtem Z, aktivem Messblock, Auto-Wartegate UND User-Pause ergaenzt.
Reader-Join im Test von 5 auf 30 Sekunden begrenzt erweitert: volle Status-
Snapshots unter paralleler PDF-/Testlast brauchen mehr Schedulingzeit. Kein
Drucker-/MCU-Timeout veraendert und keine Hardware-Stoppzeit daraus abgeleitet.

28 PDF-Bauer und 28 .76-PDF-Stempel geprueft. Vor Versionswechsel 23/23 alte
Generator-Goldens bytegleich, danach bewusster Versionsstempel-Neufreeze und
23/23 erneut erfolgreich. Exakte LCD-Bestaetigungsinventare: 64 Aktionen,
Temp-Erstellen explizit verlangt; genau zwei neue Start-/Statuspfade, keiner entfernt.

Final: alle 8 Vollworkflow-Schritte exit 0, 2078/2078 Makrochecks,
23/23 Generator-Goldens, 82 Auditdateien und 224 Megatestlaeufe/237 Dateien
jeweils ohne Fehler. GitHub-CI 47334852690 completed/success auf d21cc79;
PR-64-Mergebaum identisch zum Quellbaum. Alle 3093 ZIP-Dateien und Modi exakt
aus diesem Commit, CRC/Sidecar korrekt, zwei Vollbauten bytegleich. Alte ZIPs
.69 bis .75 unveraendert. Ein weiterer vollstaendiger Retract-Default mit
korrektem Statusschema: 150 Layer/2463 Moves, complete, Ergebnis gespeichert.
Flow-SD-Suite zusaetzlich 20/20 erfolgreich. Paket-/Belegcommit folgt erst nach
dem Quellcommit; CI-Erfolg bezieht sich ausdruecklich auf d21cc79, nicht auf
einen spaeteren selbstreferentiellen ZIP-/Belegstand.
32607/93061 BLOCKED, MASTER/A38/C39/Botanicals global weiter offen.

Erster Vollworkflow: Schritte 1..5 erfolgreich, Schritt 6 mit 2076/2078
Makrochecks: R135 erwartete noch den Legacy-Printaufruf statt des neuen
bestaetigten Temp-SD-Producers; gezielt auf den neuen Aufruf plus eigenen
SD-Startpfad migriert. R185 entdeckte die unerlaubte Versions-Era-Klammer
(.76) im aktuellen MANUAL; Klammer entfernt und MANUAL-PDF erneut gebaut.
R185 bleibt unveraendert streng. Unveroeffentlichtes ac0f1ad-ZIP bleibt
in releases/temp76/rejected-ac0f1ad erhalten, nicht ausgeliefert.
