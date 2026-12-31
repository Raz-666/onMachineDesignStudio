# Set -> Platten -> G-Code (tools/r2_set_gcode.py)

Eingang: Ordner `lego/stl/<set>/` mit `teileliste.csv` und den STL-Teilen (erzeugt von `lego.py`).
Ausgang: je Platte eine Datei `Set-<set>_Platte<n>of<m>.gcode`.
Kein Heizen, kein Homing, kein Start: das Start-Makro des Druckers übernimmt das.

## Teile vorbereiten (je Teileart, in dieser Reihenfolge)
1. Originalnetz, strenger Schnitt.
2. Originalnetz, Schnitt nach Parität.
3. Originalnetz, volumetrischer Schnitt über die Winding-Zahl (`section_winding`).
4. Reparatur mit pymeshfix, dann 1.–3.
Eine Teileart gilt nur als druckbar, wenn jede Lage einen geschlossenen Schnitt hat.

Die Winding-Stufe ist gegen den exakten Schnitt geprüft: 63 Vergleichslagen, Median-
Verhältnis 1,00, Abweichung 0,95–1,03.

## Anordnung
- Packen auf der Platte, Drehung 0/90 Grad, lange dünne Teile diagonal ±45 Grad.
- Leerfahrten laufen sicher oberhalb des höchsten Teils.

## Sicherheitsprüfung im Code
- Jedes angeforderte Teil muss platziert oder als "NICHT GEDRUCKT" gemeldet sein.
  Sonst bricht der Lauf mit Fehler ab (keine stille Lücke).
- Behoben: Beim Verteilen auf Platten galten nicht platzierte Teile als erledigt.

## Nachweis (Set 10280-1, Blumenstrauß, 756 Teile, 68 Teilearten)
- Düse 0,4 mm: 756 Teile auf 14 Platten, 0 nicht gedruckt, 0 Heizbefehle.
  Bewegungen X 6,2–213,8 / Y 6,2–213,0 / Z 0,2–53,2 mm (220-mm-Bett).
- Düse 0,6 mm: 756 Teile auf 14 Platten, 0 nicht gedruckt.
- Laufzeit auf PC: ca. 4 Minuten. Auf dem Raspberry Pi Zero 2 W ist sie nicht gemessen.
- Selbsttest: tools/test_r2_set_gcode.py grün.

## Noch offen
- Laufzeit auf dem Drucker messen; ggf. Rechnung auf PC auslagern und G-Code kopieren.
- Anbindung an Menü, Warteschlange und Dienst.
- Lauf mit echtem Drucker.
- Datenquellen in der Sandbox: Rebrickable-CSVs aus reference-models/thall72,
  LDraw-Teile aus dem gkjohnson-Spiegel (CC BY 4.0). library.ldraw.org und
  cdn.rebrickable.com sind hier nicht erreichbar.

## Anbindung an das Gesamtsystem (Stand)
- Fertig: `tools/r2_set_plates.py` (Adapter, nur Watcher-Seite). Prueft Set-Nummer
  (nur Ziffern, optional `-n`), Bett, Duese, Schicht und Hoehe; liefert Platten und
  die namentlich genannten uebersprungenen Teile. Selbsttest `tools/test_r2_set_plates.py`
  in der CI.
- Offen, in dieser Reihenfolge:
  1. Neue Auftragsart `setplan` in `tools/r2_queue_intake.py`. Achtung: dieser Code
     laeuft in Klippy und darf weder shapely noch numpy laden. Nur Eingabe pruefen
     und den Auftrag durable speichern.
  2. Worker-Seite: Auftrag ruft `build_set_plates` auf und schreibt in den gcodes-Ordner.
  3. Makro `SET_GCODE SET=<n>` in `macros/19_bricks.cfg`, mit zweifacher Bestaetigung
     wie bei den anderen Bricks-Auftraegen.
  4. Menueeintrag in `menus/lcd_menues.cfg`, Warteschlangenstatus mit Ursache,
     Rueckkehr ins Display-Menue nach dem Start.
  5. Messung der Laufzeit auf dem Raspberry Pi Zero 2 W.
- Die Schritte 1 bis 4 brauchen einen Test mit dem Klipper-Testrig und sollten
  nicht ungetestet in die Live-Konfiguration.
