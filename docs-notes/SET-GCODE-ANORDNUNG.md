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
Gemessen am 2026-12-31 im Repo-Stand mit dem Fix unten, Datenquelle lokal
nachgebaut (Rebrickable-CSVs aus reference-models/thall72, LDraw-Spiegel):
- Inventar: 765 Stueck in der Liste, davon 9 Ersatzteile. 756 = Teile ohne
  Ersatzteile (Inventar-Version 2). Die Zahl 756 ist damit belegt.
- Duese 0,4 mm, Layer 0,2 mm: 756 von 756 Teilen auf 14 Platten, 0 ausgelassen,
  0 Heizbefehle (M104/M140/G28/M109/M190).
- Duese 0,6 mm, Layer 0,3 mm: 756 von 756 Teilen auf 14 Platten, 0 ausgelassen,
  0 Heizbefehle. Bewegungen X 6,3-213,6 mm, Z max 53,0 mm.
- Laufzeit auf PC: ca. 4-6 Minuten (Rechnung mit Winding-Pruefung). Auf dem
  Raspberry Pi Zero 2 W ist sie nicht gemessen.
- Selbsttests: test_r2_set_gcode.py (inkl. Regressionstest Teil unter z=0),
  test_r2_set_plates.py, test_set_queue_intake.py: gruen.

Behobene Ursachen der frueheren Verluste:
- Beim Verteilen auf Platten galten nicht platzierte Teile als erledigt.
- Teile, deren Geometrie unter z=0 lag, hatten keine Schichten und wurden als
  nicht schneidbar abgelehnt (6 Arten, 51 Stueck). Jetzt wird vor dem Schneiden
  auf z=0 verschoben, wie es place() ohnehin tut.
- Die frueher gemeldeten 130 fehlenden Teile waren Folge des ersten Fehlers,
  nicht der Ersatzteile (diese sind nur 9 Stueck).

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
1. Display-Ablauf (umgesetzt): Punkt "Set-Platten (Katalog)" im Bricks-Katalog.
   Erster Druck auf ein Set zeigt "> NOCHMAL = Start" und eine Statuszeile.
   Zweiter Druck innerhalb 10 s startet die Erstellung, das Menue wird verlassen
   (menu.exit), die Statuszeile zeigt "Platten werden erstellt". Jinja-Bedingungen
   geprueft, Renderer 2090/2090. Noch nicht auf dem Drucker-Display gesehen.
2. Worker-Zweig ist nur per Code-Pruefung und ueber die Adapter-Tests abgedeckt,
   nicht als ganze Kette im Klipper-Testrig.
3. Online-Lauf: api.rebrickable.com ist in der Sandbox nicht erreichbar. Der
   Inventar-Abruf ist dort nicht pruefbar.
4. Farben: ein Set wird einfarbig gedruckt; Farbwechsel pro Platte ist nicht umgesetzt.
5. Laufzeit auf dem Raspberry Pi Zero 2 W ist nicht gemessen.
6. Echter Druck am Drucker ist nicht erfolgt.
