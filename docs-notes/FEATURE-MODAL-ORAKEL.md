# Feature-/Range-Modalsprache – Orakel gegen gepinnte Klipper-Referenz

**Teilblock A38-09/A38-04, Offline-Nachweis; keine Druckerfreigabe.** Die
Modal-/Wortgrammatik für Feature-Ink, Range-Grenzen und Generatorkopf folgt
jetzt dokumentiert der gepinnten Klipper-Referenz `9ef7a5b`
(`klippy/gcode.py` `_process_commands`, `klippy/gcode_move.py`; Herkunft:
[QUELLE.md](../analyse/klipper-referenz/QUELLE.md)). Der MCU-Shutdown bleibt
ungeklärt und wird hier nicht angesprochen.

## Maschinenkonform bestätigt bzw. korrigiert

* **E-Modus:** E ist nur unter *gleichzeitigem* G90 und M82 absolut; G91 oder
  M83 machen E relativ. Die bisherige Regel `not xyz_absolute or not
  e_absolute` war damit korrekt und ist jetzt durch Zeilenorakel gesichert.
* **G92:** `G92 E50` setzt nur den E-Ursprung; `G92 X5` lässt E unberührt;
  eine Zeile *ohne* X/Y/Z/E-Wörter (nacktes `G92`, auch `G92 A5`) nullt alle
  vier gemeldeten Achsen. Ein vorhandener fehlerhafter Wortwert (`G92 X5 E-`)
  lässt den ganzen Befehl scheitern – **kein** Teilwechsel (auch X nicht).
* **Wortformen:** Kompakte Formen (`G1X10Y10E5`, `G92E0`) und Zeilennummern
  (`N12 G1 X10 E5`) werden wie die gesperrte Form ausgeführt und jetzt auch
  von Trackern/Normalizer erkannt. `G01`/`G02` sind dagegen unbekannte
  Befehle und bewegen auf der Firmware nichts – der Tracker ignoriert sie
  passend. Ein ungültiger Wert (`G1 E-`) verwirft die ganze Zeile.
* **Feature-Ink mit Bewegungsbeweis:** Ein E>0-Kommando zählt nur noch als
  Feature-Ink, wenn physische XY-Bewegung bewiesen ist (nicht-Null-Strecke
  oder G2/G3 mit positivem I/J-Radius inkl. Vollkreis). Redundante XY-Wörter
  ohne Strecke (`G1 X10 Y10 E1` an Ort) zählen nicht mehr; bei unbekannter
  Startposition bleibt die alte Wortpräsenz als Rückfall (verwirft nichts).
* **Normalizer:** erkennt nicht-kanonische Zeilenformen (kompakt, Tab, Blank
  im Wort `X 10`, Ziffer-Buchstaben-Fuge `X10e5`, die die Firmware als X=10
  plus E-Wort liest) und schreibt kanonisch gesperrt; `G92` ohne XYZE-Wörter
  nullt alle Ursprünge. Maschinell abgelehnte Zeilen bleiben unverändert
  (beide Maschinen führen dann nichts aus).
* **Generatorkopf:** Die FS_/FA_-Gewichtung nutzt echte Pfadlängen: Sehne für
  Linear-/R-Bögen, Bogenlänge `r*Sweep` für I/J-Bögen (Vollkreis `2*pi*r`).
  Ein Viertelkreis r=10 (15,71 mm) gewinnt so korrekt gegen 15 mm Gerade –
  mit Sehnenwichtung (14,14) hätte die falsche Geschwindigkeit gewonnen.

## Nachweise

`tools/test_feature_modal_oracles.py`: 15 Testmethoden mit Zeilenorakeln
(Command-Split, G92-Familie, G91+M82, kompakt/nummeriert/abgelehnt, Bogen-
Geometrie, Normalizer-Ausgabe, Range-End-to-End mit kompakten Quellen,
Null-Strecken-Prime, Bogenlängen-Gewichtung). **Gegenmutation:** gegen den
alten Stand von `tools/r2_postproc.py` fallen alle 15 durch (15 Fehlschläge/
Fehler). Läufe: 15 Orakel + 20 Held-Workflow + Range-/Geometrie-Batch
(109 Tests mit 1 Vorbelastung) + 57 Feature-/Transform-/Flow-Tests (mit 1
Vorbelastung) offline bestanden.

## Grenzen und offene Punkte

* `SAVE_GCODE_STATE`/`RESTORE_GCODE_STATE`, Zusatzachsen und Makro-auflösende
  Zeilen bleiben unmodelliert; R-Form-Bögen werden mit der Sehne gewichtet;
  bei unbekannter Startposition ist keine Strecke beweisbar.
* Klipper aktualisiert bei abgelehnten Bewegungszeilen sein internes
  `last_position` teilweise vor dem Fehler – der Tracker bildet die physisch
  ausgeführte Bewegung ab, nicht diesen Sonderfall.
* Feature-Statistiken bleiben Schätzungen aus Markierungen und G-Code, keine
  gemessene Ablage; Kalibrierung, Materialfluss und Makroänderungen fehlen.
* **Vorbelastungen des Ausgangsstands (unverändert rot):**
  `test_release31_regressions.test_pdf_index_has_every_macro` (MANUAL-Index
  unvollständig), `test_cake_layers_h2.test_sequential_objects_and_legacy_
  broken_cut_guard` (erwartet End-Kürzung, der Code verwirft seit `c98bd0d`
  mit „refresh preview"), Auswahltestsuite `test_generator_selection_safety`
  18 Fehlschläge/5 Fehler. Keine dieser roten Aussagen wurde für diesen Block
  umgedeutet oder deaktiviert.
* Kein Hardware-, Druck-, Kalibrierungs- oder Feldnachweis; keine Aussage zur
  Ursache des MCU-Shutdowns.
