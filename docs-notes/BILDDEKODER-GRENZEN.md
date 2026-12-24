> Ergänzung .88: Der produktive Bildpfad unterstützt zusätzlich progressive
> 8-Bit-JPEGs mit einer oder drei Komponenten über Pillow. Es gelten dieselben
> Datei-, Seiten- und Pixelgrenzen. Der Update-Setup-Schritt versucht
> `python3-pil` für die System-Python des Watchers zu installieren. Bei
> fehlender Abhängigkeit oder ungültigem Bild wird der Auftrag konkret gemeldet.
> Pillow/libjpeg kann bei manipulierten Dateien auch einen Teil der progressiven
> Scans als Bild akzeptieren, insbesondere wenn künstlich ein Endmarker angehängt
> wird. Eine erfolgreiche Dekodierung beweist deshalb keine Vollständigkeit.
> Die nachfolgenden .107f-Angaben sind historisch.

# Bildverarbeitung: Grenzen und Fehlerpfade (.107f)

Abgedeckt: Lithophane (beide Modi), Stencil, ColorPic, StringArt PHOTO,
Raster-Plotter, Root-Bildkopie und die Pillow-Texture-MAP. Reguläre Datei
(maximal 16 MiB, nicht Final-Symlink), begrenztes Lesen und Erkennen
gewöhnlicher Änderungen währenddessen; Root-Copy schreibt nur temporär,
begrenzt auch das Wachstum und veröffentlicht ohne Ersetzen. Dimensionen:
1..8192 je Seite, maximal 2 Mio. Quellpixel, maximal 1 Mio. dekodierte
Ausgabepixel; Plotter und MAP dekodieren ohne Subsampling. JPEG beschränkt
zusätzlich Koeffizientenblöcke auf 50.000. Das ist eine absichtlich strengere
Kompatibilitätsgrenze: große Fotos ggf. vorher verkleinern.

PNG: 8-Bit, nicht interlaced; Chunk-Längen, CRC, Reihenfolge, Palette,
Filter sowie exakte begrenzte Entpacklänge geprüft. JPEG: 8-Bit
Baseline/sequentiell, 1 oder 3 Komponenten, begrenzte Samplingfaktoren und
Koeffizienten, Längen und Coding-Tabellen; fehlende Bytes/Endmarken werden
nicht mehr mit Nullbits aufgefüllt. Progressive JPEGs bleiben nicht unterstützt.
MAP verwendet Pillow separat, nicht den eigenen PNG-/JPEG-Parser. Headeranzeige
liest höchstens 64 KiB ohne Final-Symlink und ist **keine** Bildvalidierung.
Fehler werden in den Generator-/Workerpfaden gemeldet; eine allgemeine
Rollback-Garantie für früher geschriebene Ausgaben besteht nicht.

Grenzen: Andere Dateiformate, PDF/SVG, Bricks-Bildimporte und sonstige
Pillow-Pfade sind nicht Teil dieses Blocks. Die Limits garantieren weder
Laufzeit noch verfügbaren RAM auf einem realen Pi. Die Codecs sind keine
vollständigen Formatvalidatoren oder Sicherheits-Sandboxen; konkurrierende
Writer, veränderte Parent-Pfade, Hardlinks und Austausch nach Auswahl sind
nicht generell ausgeschlossen. Kein Drucker oder reale Hardware getestet.

Offline-Tests: `tools/test_image_decode_safety.py` deckt synthetische gültige,
defekte, übergroße und komprimierte Eingaben, alle vier Generatoren, Worker,
Root-Copy und MAP ab; zusätzliche existierende Bild-/Queue-Tests weiterverwenden.
