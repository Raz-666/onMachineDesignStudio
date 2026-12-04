# Pruefbelege 26.77

24 Iron-SD-unittests (inklusive fuenf importierter Kalibrier-Guards) unter
Shapely 2.1.2 und 1.8.5.post1 erfolgreich. Unabhaengiges Legacy-Messstreifen-
Oracle: XY auf der Ausgabe-Praezision von fuenf Nachkommastellen normalisiert,
E und Dezimalfeeds unveraendert, keine Toleranzerweiterung fuer Bauteilgeometrie.
Dichte Basen/Brimkontakt auf vier Duesen, Retractbilanz, Layerreihenfolge,
FIFO/atomare Versionen und echte gepinnte Klipper-Reader-/PauseResume-Tests.
Statuszugriff info.current_layer positiv und negativ mutiert geprueft.
Resultat nur nach vollem Abschluss und erfolgreichem Restore, report-only.

Initialdiagnosen erhalten: Jinja `sx * 60|int` erhaelt Dezimalfeeds (der Filter
wirkt auf 60); korrigierter Produzent folgt dem tatsaechlichen Makro. Legacy-Y
rundet den Offset vor Addition; Floatdarstellungsreste fuer den Vergleich auf
Ausgabepraezision normalisiert. Kein neues vollflaechiges Ironing erfunden.
Ein externer Cancel ohne aktiven simulierten Reactor-Worker wartete in echtem
VirtualSD.do_pause; Tests auf reale Worker-/Pausegrenzen korrigiert. Die neuen
Tests verwenden kompakte Karten fuer Zustandswechsel; getrennte volle
Defaults werden mit demselben echten SD-Reader ausgefuehrt.
Unter paralleler PDF-/Makrolast waren 5s Device-Reach-Budget zu kurz; gemeinsame
Test-Schedulinggrenzen wie bereits Reader-Join auf begrenzte 30s vereinheitlicht.
Kein Drucker-/MCU-Timeout und keine physische Stoppzeit daraus abgeleitet.

28 PDF-Bauer plus nachgezogener Kalibriertext erfolgreich; alle 28 .77-Stempel
und Datei-Hashes geprueft. 23/23 vorherige .76-Generator-Goldens bytegleich
bei ausschliesslich im Speicher zurueckgesetztem Versionsstempel, danach
bewusster Stempel-Neufreeze und 23/23 erneut erfolgreich.

Drei vollstaendige Reader-Laeufe complete: Default 2 Layer/724 Moves,
6 Karten/3 Basen 4 Layer/3007 Moves, Dezimalfall 3 Layer/284 Moves.
Alle Heizer aus, MCR restauriert, Ergebnis report-only; keine Hardwareabnahme.
Initialer Makrovolltest: 2076/2078; zwei Menue-Renderchecks scheiterten an
fehlenden neuen test_line/test_value/test_speed im alten Referenzdrucker.
Fixture um dieselben numerischen Nullwerte wie das reale Makro ergaenzt,
keine Assertions entfernt oder abgeschwaecht. Abschliessender Volltest unten erfolgreich belegt.
Erster Vollworkflow/Quell-CI 47343415835 scheiterte an stale eingebettetem Web-LCD:
JSON war aktualisiert, der Exportaufruf hatte aber --embed web/index.html nicht
angegeben. Explizit neu exportiert/eingebettet, Gleichheit und Flow-SD-Suite
20/20 erneut erfolgreich. Erster .77-ZIP-Entwurf aus 2063616 nicht ausgeliefert;
unter releases/iron77/rejected-2063616 unveraendert zur Diagnose erhalten.
Finales ZIP separat aus dem korrigierten neuen Quellcommit gebaut.
Zweiter Vollworkflow/Quell-CI 47344171285: Hosttests und Legacy-Goldens gruen,
R197-Generator/Web-Sweep 480/481. Derselbe neue Zahlenzustand fehlte auch in
der separaten JavaScript-vs-Jinja-Referenzfixture; dort ebenfalls die echten
Nulldefaults ergaenzt. Kein Labeltest entfernt, kein Renderfehler zugelassen.
Auch der .77-Entwurf aus 0421ff0 wurde nicht ausgeliefert; unveraendert unter
releases/iron77/rejected-0421ff0. Neuer vollstaendiger Nachlauf unten erfolgreich belegt.

Final: alle 8 lokalen Vollworkflow-Schritte exit 0, 2078/2078 Makrochecks,
23/23 Generator-Goldens, R197-Sweep 481/481 ohne Fehler. GitHub-CI 47345197556 completed/success auf 8c93667;
PR-64-Mergebaum identisch zum Quellbaum. Alle 3138 ZIP-Dateien/Modi exakt aus
diesem Commit, CRC/Sidecar korrekt, zwei komplette Bauten bytegleich.
Historische Archive .69 bis .76 unveraendert. Paket-/Belegcommit separat nach
dem Quellcommit; CI-Erfolg bezieht sich ausdruecklich auf 8c93667, nicht auf
einen spaeteren selbstreferentiellen ZIP-/Belegstand. Keine Gesamtfreigabe.
Keine physische Druck-/Haftungs-/Montageabnahme. MASTER/A38/C39/Botanicals und
32607/93061 bleiben offen, ohne Quellersatz oder neue Toleranzen.
