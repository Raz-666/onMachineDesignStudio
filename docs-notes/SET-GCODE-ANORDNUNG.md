# Set -> Platten -> G-Code (tools/r2_set_gcode.py)

Eingang: `lego/stl/<set>/` aus `tools/lego.py` (Teile bereits passend skaliert).
Ausgang: je Platte eine Datei `Set-<set>_Platte<n>of<m>.gcode` im gcodes-Ordner.
Nichts wird gestartet, nichts wird geheizt (Start-Makro des Druckers).

## Vorgehen je Teileart
1. Originalnetz, strenger Schnitt (vorhandener Bricks-Schnitt).
2. Originalnetz, Schnitt nach Parität (orientierungsunabhängig).
3. Reparatur mit pymeshfix, dann 1. und 2.
Ein Teil gilt nur als druckbar, wenn **jede** Lage zwischen Unter- und Oberkante
einen geschlossenen Schnitt hat. Lücken oder leere Ergebnisse werden abgelehnt.

## Anordnung
- Packen auf die Platte (r2_plate_layout), Drehung 0/90 Grad, lange dünne Teile
  diagonal ±45 Grad. Parallele diagonale Teile werden als Band gepackt.
- Leerfahrten laufen sicher oberhalb des höchsten Teils der Platte.

## Nachweis (Sandbox, Set 10280-1 Blumenstrauß, 756 Teile)
- 534 Teile auf 11 Platten gedruckt, alle Bewegungen innerhalb 6..214 mm (220-mm-Bett).
- 9 Teilearten (222 Stück) NICHT gedruckt, namentlich in der Konsolenausgabe:
  24855, 30367c, 32062, 32607, 3941, 42195, 59443, 96874, 98100.
  Grund: offene oder zerstückelte LDraw-Netze. Reparatur liefert dafür keine
  geschlossenen Konturen (teils kollabiert das Teil zu einem Sliver).
- Korrektur zu einer früheren Angabe: Die frühere Zahl "16 Teilearten / 133 Stück"
  war zu günstig. Einige Teile liefen ohne Fehler durch, erzeugten aber keine Lage
  und wären still weggefallen. Das prüft die Vorprüfung jetzt.
- Selbsttest: tools/test_r2_set_gcode.py (Würfel, Bettgrenzen, Leerfahrten, Filament).

## Offen
- Die 9 Teilearten brauchen eine volumetrische Rekonstruktion (z. B. Winding-Zahl
  auf einem Raster), die noch nicht gebaut ist.
- Platten sind noch nicht optimal belegt (mehrere Platten mit wenigen Teilen).
- Anbindung an Menü, Warteschlange und Dienst fehlt.
- pymeshfix muss auf dem Drucker installiert sein; ohne es fällt das Werkzeug auf
  Schritt 1 und 2 zurück und meldet den Rest.
- Lauf auf einem echten Drucker ist nicht erfolgt.

## Stand Winding-Zahl (letzter Lauf)
- Neue Stufe 3 (`section_winding`): volumetrische Lagen aus der generalisierten
  Winding-Zahl auf einem 0,2-mm-Raster. Bei 24855 stimmt die Flaeche mit dem exakten
  Schnitt ueberein (8,80 gegen 8,87 mm2). Damit werden die bisher offenen Teile
  (z. B. 32062, 32607, 42195, 15362) grundsaetzlich schliessbar.
- **Nicht produktionsreif:** Ein vollstaendiger Lauf fuer Set 10280-1 brauchte
  ueber eine Stunde, ohne fertige Platte. Auf dem Raspberry Pi Zero 2 W waere das
  unbrauchbar. Vor dem Einsatz am Drucker muss die Rechnung entweder vorab auf einem
  PC erfolgen (G-Code wird dann auf den Drucker kopiert) oder deutlich schneller werden.
- Ergebnis des vollstaendigen Laufs ist deshalb noch nicht bestaetigt.
