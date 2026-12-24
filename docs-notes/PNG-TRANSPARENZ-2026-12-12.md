# Bildquellen: Transparenz und kompakte PNG-Dateien (.58)

Bildgeneratoren interpretieren Transparenz einheitlich auf weißem Hintergrund:
RGBA, Graustufen mit Alpha und tRNS für Palette, Grau und RGB. Teiltransparente
Pixel werden anteilig gemischt; transparente Palettenfarben erscheinen nicht
mehr irrtümlich als schwarze Bildflächen. Dies betrifft Lithophane, ColorPic,
Schablonen/Collage, Stempel, StringArt und Raster-Plot. Auch Texture-MAP mischt
vor der Grauwertverarbeitung auf Weiß.

Zusätzlich sind nicht-interlaced PNG mit 1, 2 oder 4 Bit für Graustufen und
Paletten neben den bisherigen 8-Bit-Dateien lesbar. Filter und gepackte Zeilen
werden vor dem Abtasten vollständig rekonstruiert; die bisherigen Dateigrößen-
und Pixelgrenzen gelten weiter. 16-Bit und interlaced PNG bleiben nicht vom
reinen PNG-Reader unterstützt. Pillow-basierte MAP hat eigene Formatunterstützung.
Der Vergleich mit Pillow und reale Schablonenmasken sind offline geprüft; die
Bildwirkung ist abhängig von Motiv und Einstellungen und nicht physisch geprüft.
