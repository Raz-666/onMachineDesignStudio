# 26.49 – Originalteileliste direkt zu G-Code

## Was jetzt tatsächlich läuft

**Bricks → Originalkatalog → Teileliste → G-Code erzeugen 2x** erstellt direkt
G-Code mit Extrusionsbewegungen. Kein externer Slicer, kein Modell-Handoff und
kein Mapping von Originalnummern auf generische B2x4-/Figurenformen.

- Die aktive Liste liefert Original-ID, Farb-ID und Anzahl. Die Quellzuordnung
  und sämtliche LDraw-Abhängigkeiten werden mit Hash/Urheberhinweisen im
  Manifest dokumentiert. Quellen werden beim Ausführen geladen; die
  Listeneinträge und Druck-/Hardwareparameter sind bereits eingefroren.
- Horizontale Dreiecksschnitte ergeben Materialflächen mit echten Innenlöchern.
  Daraus entstehen versetzte Außen-/Innenkonturen und solide Kernfüllung,
  nicht die konvexe Hülle oder ein Quader um das Teil. Keine 3D-Reparatur,
  keine Skalierung, kein stilles Lochfüllen. Sprunghafte Flächenänderungen an
  Quell-Z-Ereignissen brauchen belegte horizontale Quellflächen; fehlende
  Boden-/Deckflächen werden nicht erfunden. Die Schnittpunkt-Toleranz beträgt
  **0,0001 mm**; das ist keine Behauptung einer geschlossenen 3D-Mesh-Reparatur.
- Bei Bedarf mehrere Platten; jede Instanz hat ein eigenes EXCLUDE_OBJECT.
  **Je gewünschter Quell-Farb-ID separate G-Code-Platten.** Die Farbe steht im
  Dateinamen `Vnnnn_Bricks_C<Farb-ID>_Pnnn.gcode` und im Manifest. Vor jedem
  einzelnen Plattenstart lädst du bewusst das dort angegebene Filament.
  Keine automatische RGB→Extruder-Zuordnung, kein erfundener Farbwechsler.
- Kontaktierender äußerer Brim mit ungefähr 1,5 mm Breite (auf ganze
  Linienbreiten gerundet), inklusive realer Bettreserve. Die Erstlage jedes
  Objekts läuft höchstens mit halber Normalgeschwindigkeit, regulär **20 mm/s**;
  weitere Lagen maximal 40 mm/s. Reale Maschinenlimits begrenzen zusätzlich.
- LCD-Schicht/Material und reale Bett-, Z-, Düsen-, Filament-, Geschwindigkeits-
  und Beschleunigungsgrenzen werden beim Bestätigen erfasst. Geänderte Liste
  oder Druckwerte erfordern eine neue LCD-Zweifachbestätigung. Im Terminal ist
  `CATALOG_GCODE` verfügbar (`CONFIRM=1` für denselben Zweifachdialog).
- Unveränderte globale FIFO mit Idle-Gate, **180 MB RAM-Mindestreserve**,
  STOP/SKIP über die bestehenden Jobkontrollen und ohne Neustart-Wiederholung.
  Alle Platten und das Manifest bleiben bis zum einzigen Verzeichnis-Rename
  verborgen. Fehler/Cancel vor diesem Commitpunkt publiziert keine Teilplatte.
  Bestehende Versionen werden nicht überschrieben. Ein Prozessabsturz kann
  einen verborgenen Stagingordner zurücklassen; er wird nicht gedruckt/replayed.
- Ausgabe unter `Bricks/OriginalGcode-Vnnnn/`, normale G-Code-Dateien mit
  PRINT_START, M83, LAYER_MARK, APPLY_TYPE und PRINT_END. Danach Datei selbst
  auswählen und über den normalen Startdialog starten. **Erzeugen wählt keine
  Datei aus und startet/heizt/bewegt nichts.** Normale Virtual-SD-/Mesh-/Pause-/
  Z-/Fan-/Cancel-/Cleanup-Routen bleiben erhalten, keine fingierte printing-Flag.

OBJ/3MF bleiben nur zusätzliche Modell-Exporte, nicht das Ausgabeziel dieses
Generators. Die Liste bleibt auch nach erfolgreicher Erstellung erhalten.

## Abhängigkeit / Einrichtung

Nur dieser neue Druckpfad benötigt **Shapely/GEOS** für belastbare 2D-Offsets,
Schnittmengen und Löcher, unterstützt Shapely 1.8 bis 2.x. Auf Debian/Raspberry Pi:

```sh
sudo apt install python3-shapely
sudo systemctl restart r2-postproc
```

Installation bewusst selbst freigeben, nicht während eines Drucks. Verwendet
der Dienst einen eigenen Python-Venv, muss Shapely dort durch dessen reguläre
Paketverwaltung bereitgestellt werden. Setup/Update melden das Fehlen, ändern
aber weder Python-Umgebung noch Druckerkonfiguration automatisch. Ohne diese
Abhängigkeit wird die G-Code-Erstellung klar abgelehnt; die bisherigen
Generatoren und Modell-Exporte bleiben unabhängig davon nutzbar. CI installiert
Shapely explizit. Es wird kein externer Slicer benötigt oder aufgerufen.

## Bewusst begrenzt – Gesamtauftrag NICHT abgehakt

- Maximal 32 Instanzen/Auftrag, 20.000 Dreiecke/Teil, 800 Schichten,
  8 Millionen Dreieck/Schicht-Schnitttests je Teil und 350.000 geplante
  Extrusionssegmente/Auftrag. Große Sets sind noch kein freigegebener Komplettsatz.
- Düsen 0,25–1 mm, nominale Schicht 0,08–0,32 mm und höchstens 80 % der Düse;
  Filament 1,75 mm. Die reale Teilhöhe wird durch gleichmäßig leicht reduzierte
  Schichten getroffen, niemals durch Skalierung des Originalteils. Verschiedene
  reale Schichtraster werden auf getrennte Platten gelegt.
- Nur geschlossene, nicht mehrdeutige **Schichtkonturen**. Offene/verzweigte,
  doppelte oder sich schneidende Schnittkanten, verschwundene Komponenten/Löcher
  oder zu schmale Linien blockieren. Dies ist keine allgemeine 3D-Solidprüfung;
  Defekte zwischen den Abtastebenen werden nicht vollständig zertifiziert.
- Keine erzeugten Supports. Neue freie Konturen brauchen vorheriges Material
  innerhalb eines konservativen 45°-Schritts oder eine beidseitig verankerte
  Brücke von maximal 15 mm. Brücken werden mit maximal 20 mm/s und expliziter
  Kühlung ausgegeben, aktuell **nur PLA**. Andere Materialien sind für solche
  Brückenteile gesperrt, statt ein Kühlprofil zu raten.
- Keine Filamentseparation von TEXMAP/Dekor oder festen Flächenfarben. Solche
  Teile werden abgelehnt, nicht still einfarbig ersetzt. Keine adaptive
  Linienbreite: feine Kernspalten unter Düsenauflösung können unbedruckt bleiben.
- Keine automatische Druckorientierung, keine Passungs-/Haftungs-/Festigkeits-
  oder physische Druckfreigabe. Historische LDraw-Maße sind nicht automatisch
  druckoptimierte Klemmmaße. Kein kompletter Botanicals-Nachbau behauptet.

Diese Grenzen sind noch Implementierungsarbeit und nicht bloß Feldtests.
U46-01 bleibt teilweise/offen; Blocks/Mold/Offset/Toolchain/Stencil/
Kalibrierungen/Frame-Backlog bleiben unverändert aktiv.

## Konkrete Offline-Nachweise

`tools/test_release49_bricks_gcode.py` prüft echte G0/G1/E-Bytes aus dem
LDraw-Parser, Innenlöcher, Brimkontakt/-breite, Mengen, Farbplatten, E-Volumen,
Erstlage, Maschinenlimits, Brücken, Ablehnung/Cancel/atomare Veröffentlichung,
unveränderliche Queue-Aufträge, Neustartschutz und LCD-Zweifachbestätigung.
Die generierten Testgeometrien werden ausdrücklich nicht als Originalteile
bezeichnet.

Zusätzlich `verification-26.49/original-gcode-proof.json`: tatsächlich aus dem
gepinnten historischen LDraw-Original **3001.dat**, nicht `make_bricks`:
2 Instanzen, 56 Schichten bis 11,2 mm, 30.730 Extrusionssegmente; unabhängiges
bekanntes Hohlraum-Prüffenster in beiden Unterseiten ohne eine Extrusionsquerung.
Der Dachübergang wählt die kürzere verankerte Brückenrichtung (12,3998 mm statt
28,3998 mm). Erstlage maximal 20 mm/s. Exakte Quellen/Hashes dort dokumentiert;
keine fremden Original-Meshes oder erzeugten Druckjobs im Produktpaket.

Das belegt weder eine aktuelle Live-Rebrickable-Zuordnung noch physische
Druckpassung. **Kein Drucker wurde angesteuert oder getestet.**
