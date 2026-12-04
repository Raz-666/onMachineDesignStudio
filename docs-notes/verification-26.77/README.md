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

Vollworkflow, genaue CI-Revision, Default-Reader-Belege und komplettes ZIP
werden nach Abschluss separat angehaengt. Keine vorweggenommene Gesamtfreigabe.
Keine physische Druck-/Haftungs-/Montageabnahme. MASTER/A38/C39/Botanicals und
32607/93061 bleiben offen, ohne Quellersatz oder neue Toleranzen.
