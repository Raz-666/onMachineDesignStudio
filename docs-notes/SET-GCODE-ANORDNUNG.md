# Set -> Platten -> G-Code (tools/r2_set_gcode.py)

Eingang: `lego/stl/<set>/` aus `tools/lego.py` (Teile bereits passend skaliert).
Ausgang: je Platte eine Datei `Set-<set>_Platte<n>of<m>.gcode` im gcodes-Ordner.
Nichts wird gestartet, nichts wird geheizt (Start-Makro des Druckers).

## Was es macht
- Teile werden auf die Platte gepackt (r2_plate_layout), bei Bedarf gedreht (0/90 Grad,
  lange dünne Teile diagonal ±45 Grad). Parallele diagonale Teile werden als Band gepackt.
- Schnitt pro Lage mit dem vorhandenen Schnitt aus r2_bricks_gcode (exakte Konturen der
  LDraw-Dreiecke). Zwei Randlinien plus volle Füllung.
- Leerfahrten laufen sicher oberhalb des höchsten Teils der Platte.
- Teile, die sich nicht schließen lassen, werden namentlich gemeldet, nicht still ersetzt.

## Nachweis (Sandbox, Set 10280-1 Blumenstrauß)
- 756 Teile, 68 Teilearten, LDraw-Geometrie aus dem GitHub-Spiegel.
- 5 Platten (165 / 54 / 1 / 1 / 38 Teile), alle Bewegungen innerhalb 6..214 mm
  eines 220-mm-Bettes.
- 16 Teilearten (133 Stück) NICHT gedruckt: offene Schnittkonturen, auch nach
  Reparatur. Liste steht in der Konsolenausgabe ("NICHT GEDRUCKT").
- Selbsttest: tools/test_r2_set_gcode.py (Würfel, Bettgrenzen, Leerfahrten, Filament).

## Noch nicht erledigt
- Die 16 offenen Teilearten brauchen eine bessere Netzreparatur.
- Anbindung an das Menü (Auswahl, Doppelklick, Warteschlange) und an den Dienst.
- Der Lauf auf einem echten Drucker ist nicht erfolgt.
