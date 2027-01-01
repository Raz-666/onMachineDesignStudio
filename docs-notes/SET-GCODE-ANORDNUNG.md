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
Teile kommen jetzt direkt aus dem Katalog (Set-Inventar ueber `lego.inventory`,
Geometrie ueber `lego.part_mesh`). Es braucht keinen Export-Ordner mehr.

- `tools/r2_set_plates.py`: Eingabe pruefen, Teile holen, Passung 0,2 mm je Achse
  (Mitte bleibt), Platten bauen. Ersatzteile werden ausgelassen. Teile ohne
  Geometrie werden namentlich gemeldet. Selbsttest `test_r2_set_plates.py`.
- `tools/r2_queue_intake.py`: neue Aktion `set` im Auftrag `catalogplan`. Nur die
  Form der Set-Nummer wird in Klippy geprueft (ohne shapely/numpy), Anzahl muss 1 sein.
- `tools/r2_postproc.py`: Worker-Zweig `set` schreibt die Platten in den Bricks-Ordner
  und meldet die nicht gedruckten Teile. Ausgabe wird dauerhaft quittiert wie bei `empty`.
- `macros/19_bricks.cfg`: Makro `SET_GCODE SET=10280-1 CONFIRM=1` (zweimal bestaetigen).
  Validiert die Nummer, stellt den Auftrag in die Queue, startet keinen Druck.
- Selbsttest Eingang: `test_set_queue_intake.py` (in der CI).

Noch offen:
1. Menueeintrag im Display. Dafuer braucht es eine Set-Auswahl am Display (aus dem
   Katalog), das ist Teil der Menue-Neugestaltung.
2. Worker-Zweig ist nur per Code-Pruefung und ueber die Adapter-Tests abgedeckt,
   nicht als ganze Kette im Klipper-Testrig.
3. Online-Lauf: api.rebrickable.com ist in der Sandbox nicht erreichbar. Der
   Inventar-Abruf ist dort nicht pruefbar.
4. Farben: ein Set wird einfarbig gedruckt; Farbwechsel pro Platte ist nicht umgesetzt.
5. Laufzeit auf dem Raspberry Pi Zero 2 W ist nicht gemessen.
6. Echter Druck am Drucker ist nicht erfolgt.
