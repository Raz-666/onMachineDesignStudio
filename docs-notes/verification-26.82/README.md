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

Abschliessende Testergebnisse, Quell-CI und das reproduzierbare komplette ZIP
werden nach erfolgreichem Abschluss ergaenzt. Keine vorweggenommene Freigabe.
MASTER/A38/C39/Botanicals und 32607/93061 bleiben offen. Keine physische Druck-,
Haftungs-, Passungs-, Montage-, Hardware-Heizschutz- oder MCU-Stoppzeitfreigabe.
