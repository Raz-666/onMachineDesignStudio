# Unveröffentlichter Arbeitsnachweis 26.55

Kein Release- oder Hardware-Abschluss. Details im übergeordneten Dokument
`BRICKS-ARBEITSSTAND-26.55.md`. Zehn gezielte Suiten mit Exit 0, zwölf neue
Tests zusätzlich Shapely 1.8. Neue Quellauflösung unterscheidet tatsächlich
offizielle und Unofficial-Quellen. Keine Teile-Aliase geraten.

Drei vollständige Satzprüfungen weiterhin BLOCKED; keine Teil-G-Code-Ausgabe
als ganzer Satz. 60 Originalachsen mit realen Mengen/Farben als ausgewählte
Positionen tatsächlich erzeugt und unabhängig aus G-Code rückgelesen. Das ist
kein Komplettsatz. Keine Hardwarebewegung und kein Druckstart.

Reproduktion der Satzprüfung wie in verification-26.54/RELEASE.md, zusätzlich
`--unofficial-library <lokales unverändertes Unofficial-Verzeichnis>` für die
hier im Source-Receipt aufgeführten drei Dateien. Die offizielle Bibliothek
bleibt Revision 7445329b39b9f28d23e0b4ee8121e9faddddc8fb; der Unofficial-
Spiegel ist 6f7e653882f19734f988c77032491021ed7a4e9a. Dieser hat laut eigener
Dokumentation eine HISTORY-Zeile ergänzt, keine kanonische Bytegleichheit
behauptet. Alle geladenen Dateihashes stehen im Bericht. Keine fremden DAT-
Dateien, Rohinventare oder Zugangsdaten ausgeliefert.
