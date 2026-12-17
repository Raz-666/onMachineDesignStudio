# Ergebnisvorschau: Revision und Oberseitenbahnen

Teilabgleich zum Vorschau-/Metadatenauftrag und Register 21/68/79. Ein
nachträglich erzeugtes `...gcode.png.gcode` für eine bereits veröffentlichte
Datei wird jetzt vor und nach dem Rendern gegen Quellrevision und SHA-256
geprüft. Wird die Quelldatei beim Rendern ersetzt, verändert oder entfernt,
bleibt die neue Bildausgabe aus und die Vorschau meldet den Grund. Eine bereits
vorhandene Datei an diesem Namen bleibt unangetastet; sie wird nicht allein
aufgrund des Suffixes als eigene Vorschau angesehen.

Ein Integrationstest speist die echte experimentelle Oberseitentextur in den
perspektivischen G-Code-Renderer und prüft mehrere unterschiedliche Höhen
in den tatsächlich ausgegebenen Extrusionssegmenten. Die Visualisierung ist
kein Slicer, keine Kollisionssimulation und glättet die Druckbahnen nicht zu
erfundener Geometrie. Bei unbekanntem Zustand bleiben Wege ausgelassen und
Warnungen sichtbar; die Firmware-Retract-/Z-Hop-Simulation ist eingeschränkt.

Die Prüfsumme deckt Änderungen während der Renderprüfung auf; sie ist keine
Sperre gegen unkooperative Änderungen zwischen letzter Prüfung und
Veröffentlichung oder danach. Bereits vorhandene Vorschauen werden aus
Datenschutz-/Originalschutzgründen nicht automatisch überschrieben, auch wenn
sie zu einer älteren Quellrevision gehören könnten. Zielsystem und physische
Druckbarkeit bleiben ungeprüft.

Der kombinierte Vorschau-/Parser-/Metadaten-/Browserlauf bestand 58 Tests; die
Oberseiten- und Mutationsregressionen wurden zusätzlich zusammen geprüft
(20 Tests). Ein erwarteter Klipper-Referenz-Fehlerlog im Negativtest ist keine
fehlgeschlagene Testmethode. Keine Aussage zur Vollständigkeit aller
Aufgabenquellen oder Releasefreigabe.
