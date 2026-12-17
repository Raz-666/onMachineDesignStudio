# 3D-Vorschauen – Bedienung

## Was die Bilder zeigen

Bei den üblichen dauerhaften Generator- und Pre-Print-Aufträgen erzeugt das
System nach Möglichkeit ein perspektivisches PNG neben dem Ergebnis. Für
G-Code zeichnet es die aus der Datei erkennbaren extrudierenden Bahnen. Für
OBJ zeigt es die Kanten des tatsächlich exportierten Netzes. Eigene R2-Stiftplots
zeigen stattdessen die erkennbaren Stiftlinien und Punkte. Die Anzeige ist
keine Simulation von Temperaturen, Beschleunigung, Materialverhalten oder
Firmware. Es werden keine Flächen künstlich aufgefüllt oder geglättet.

## Am Drucker und in Mainsail

1. Quelle am Drucker auswählen, Generator oder Pre-Print-Werkzeug einstellen
   und den Auftrag starten. Das Bild entsteht erst, wenn das Ergebnis fertig ist.
2. In Mainsail den Ausgabeordner öffnen. Zu `Teil.gcode` gehört beispielsweise
   `Teil.gcode.png.gcode`; beim OBJ-Export gehört zu `Teil.obj.gcode` das Bild
   `Teil.obj.gcode.png.gcode`.
3. Die Bilddatei herunterladen und nur das **letzte** `.gcode` entfernen,
   sodass der Name auf `.png` endet. Das OBJ ebenfalls ohne sein letztes
   `.gcode` speichern, damit ein OBJ-Programm es öffnen kann.
4. Das tatsächliche Druckergebnis ist weiterhin die normale G-Code-Datei.
   Die markierte Bilddatei wird vom internen Dateibrowser und Klippers
   LCD-Druckdateiliste ausgeblendet und nicht als Druckdatei verarbeitet.
   Moonraker/Mainsail kann Dateien mit `.gcode` unabhängig davon selbst
   auflisten oder untersuchen.

Eine Kollision mit einer vorhandenen Datei überschreibt diese nicht. Beim
Queue-Ergebnis bekommen Hauptdatei und Bild die gleiche passende B-Variante.
Bei einem Neustart nach begonnener Veröffentlichung kann der gespeicherte
Auftrag die zugehörigen Dateien wiederherstellen. Fremde `.png.gcode`-Uploads
werden nicht allein wegen ihres Namens als R2-Vorschau behandelt.

## Orange Leiste und fehlende Vorschau

Eine orange Leiste am oberen Bildrand bedeutet: Es sind Bahnen oder Zustände
nicht vollständig erkennbar. Makros werden nicht ausgeführt; insbesondere
Druckstart, benutzerdefinierte Befehle und Firmware-Retracts einschließlich
Z-Hop können vom tatsächlichen Maschinenzustand abhängen. Nicht bestimmbare
Bahnen werden ausgelassen. Auch eine Vorschau ohne Leiste ist keine Messung der
realen Maschine. Klipper-Bögen in G17 (XY, I/J), G18 (XZ, I/K) und G19
(YZ, J/K), einschließlich Schraubenbahnen, werden als einzelne gerade
Klipper-Sehnen dargestellt. Bei neuen Queueaufträgen wird die konfigurierte
`[gcode_arcs]`-Auflösung zusammen mit den Maschineneinstellungen eingefroren,
sofern sie verfügbar ist. Fehlt sie (etwa bei älteren Aufträgen oder anderen
Veröffentlichungswegen), wird der Klipper-Standard von 1 mm angenommen und
die orange Leiste angezeigt. Die tatsächliche Firmware-Konfiguration kann sich
zwischen Erstellung und Druck ändern. Klipper unterstützt hier keine R-Bögen
und keine Bögen bei relativen XYZ-Koordinaten; solche Befehle oder unbekannte
Achsen erzeugen keine erfundene Bahn. Stiftbögen werden nur auf Zeichenhöhe
abgebildet.

Wenn das Programm keine darstellbaren Bahnen findet oder ein Bild nicht
erzeugen kann, meldet es dies. Das eigentliche Ergebnis kann trotzdem
veröffentlicht werden. Details stehen im Protokoll. Bahnen und OBJ-Punkte
werden für große Dateien vorübergehend auf Datenträger ausgelagert; die alten
Grenzen von 150.000 Segmenten und 300.000 Punkten gelten dabei nicht mehr.
Speicherplatz und Bearbeitungszeit hängen weiterhin von der Datei ab.

Praktische und strikte Bausteinplatten erhalten ebenfalls eine Vorschau, sofern
aus ihren Druckbahnen eine darstellbare Ansicht entsteht. Strikte Originaldateien
bleiben unverändert; ihr Bild liegt daneben. Stiftplots zeigen die vom Generator gespeicherte Zeichenhöhe, Linien und
Tipp-Punkte; Fahrten mit angehobenem Stift sind nicht eingezeichnet. Start- und
Live-Einstellungen können die tatsächliche Stiftposition verändern, daher trägt
diese Ansicht eine orange Leiste. Filamentplots werden wie Druckbahnen gerendert.
Bei OBJ gilt die Vorschau dem exportierten Netz, das selbst gegenüber dem
ursprünglichen G-Code vereinfacht sein kann.

## Metadaten und ältere Bilder

Wenn die erzeugte Druckdatei einen eigenen R2-Metadatenblock besitzt, wird deren
Mainsail-Thumbnail nach Möglichkeit aus derselben perspektivischen Bahnansicht
aktualisiert. Zeit und Filament sind Schätzwerte und berücksichtigen nicht alle
Firmware- oder Maschinenzustände. Fremde Slicerdateien werden für diese
Vorschau nicht überschrieben.

Die frühere automatische `_PIC.gcode`-Ansicht aus Draufsicht/Seitenansicht und
deren automatische Bereinigung sind abgeschaltet. Bereits vorhandene Dateien
werden dadurch nicht gelöscht. Die PNG-Begleitdateien stehen erst nach der
Veröffentlichung im Ergebnisordner; Queue-Zwischenprodukte bleiben privat.

## Status- und Resonanzdiagramme

Auch BRIDGE_TEST, PLOT_CAL, PLOT_STATUS sowie RESONANCE_DIAGRAM in den Betriebsarten PRINT und PLOT erzeugen neben dem Ergebnis eine herunterladbare Vorschau. Sie zeigt ausschließlich die erkannten Bahnen beziehungsweise Stiftwege. Bei unbekannten Maschinenbefehlen kennzeichnet der orange Rahmen die unvollständige Interpretation; Startposition und Live-Einstellungen können abweichen.

Sind Ergebnisname oder Vorschauname bereits belegt, erhalten beide gemeinsam das nächste B im Ergebnisnamen. Vorhandene Dateien werden nicht überschrieben. Kann keine Vorschau erzeugt werden, steht der Grund im Host-Log; das Ergebnis selbst kann dennoch nutzbar sein. Brückentest, Kalibrierbogen, Statusplot und Resonanzdiagramme sind gespeicherte Queueaufträge und werden nach einem Neustart fortgesetzt. Beim Resonanzdiagramm erhält jede Achse ihren eigenen Auftrag und ihre eigene Datei.

Bei einem erkannten R2-Filamentplot zeigt die Vorschau auch die ausdrücklich erzeugten Extrusionspunkte des Punktgitters. Reine Rückzugs- und Wiederherstellungsbewegungen werden nicht als Punkte hinzugefügt.
