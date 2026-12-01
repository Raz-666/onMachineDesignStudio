# Unveränderte Benutzeranhänge (2026-11-30)

Die beiden `*.original.py.txt` sind bytegetreue Sicherungen der Anhänge, keine
aktiv ausgeführten Programme. Aktive Integration:

- `tools/botanicals_modul.py`: Katalog und Planer mit Validierung,
  konservativer Hüllkreisbelegung, echtem PDF-Dateisuffix und Abbruch statt
  stillem Verlust eines nicht platzierbaren Bauteils.
- `tools/r2_botanicals.py`: Bricks-Unterkategorie, **Plan-JSON/PDF**, ausdrücklich
  keine erfundenen Blatt-/Clip-/Kugelgelenkgeometrien.
- `tools/r2_brick_fit.py`: gemeinsame Passungsformeln für den bestehenden
  Bricks-Druckgenerator, nicht nur ein beiliegendes Datendokument.
- `tools/gcode_to_blocks.py`: Integration der Verblockungsidee mit dem echten
  modalen Parser. **STL-Modell statt des unsicheren direkten Druck-G-Codes**.

Im Original-Blocks-Code fehlen bei G91 nicht genannte Achsen in `vals`, werden
aber direkt indiziert. Zudem werden Hilfsstrukturen erst nach allen Z-Schichten
wieder angehängt; das kann quer durch das fertige Modell nach unten fahren.
Die feste Extrusionskonstante und fehlende Start-/End-/Heizlogik wären weitere
Gründe, den Roh-Export nicht als freigegebenen Druckjob anzubieten.

Der Botanicals-Anhang beschreibt 25 Pflanzen über Teilenummern, Hüllmaße,
Farben, Stückzahlen, Montage- und Slicerhinweise. Er enthält **keine Mesh- oder
Pfaderzeugung für die organischen Teile**. Bezeichnungen wie "Ball Socket"
allein definieren weder Hinterschnitt noch Wandquerschnitt oder Gelenkspiel.
Das bleibt echte, zusätzliche CAD-/Generatorarbeit; ein Layoutplan ist keine
fertige Druckgeometrie. Quellen bleiben vollständig erhalten.
