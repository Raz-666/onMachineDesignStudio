# 26.46 – Schablonen, Tools und gemeinsame Frame-Platten

Dies ist ein **geprüfter Teilstand**, keine Erledigung des Gesamtauftrags.
Nutzerprioritäten und offene Grenzen: `NUTZERAUFTRAEGE-26.46.md`. Alle älteren
REGISTER-/A38-/C39-/MASTER-/Analyse-Aufträge bleiben aktiv.

## Bedienung

- **Bricks > Online-Katalog > Teileliste > Mengen auf Platten 2x**:
  instanziiert jede Menge aus dem unveränderlichen Teilelisten-Snapshot,
  verwendet die originalen Quellflächen im Originalmaßstab und verteilt
  ganze Teile auf mehrere OBJ-Platten. 90°-Rotation ist erlaubt, Skalierung
  nicht. Pro Teil sind 2mm Haftungsreserve je Seite vorgesehen; zusätzlich
  2mm Zwischenraum und 6mm Bettrand. Manifest: Mengen, Farben, Herkunft,
  Quellgrenzen, Instanznummern und Platzierung. Kein Druck wird ausgewählt.
  **Das ist Modell-Export, keine Originalmontage und kein geslicter Druckjob.**
  Quellzugang/Keys wie bisher lokal einrichten. Offline-Tests verwenden
  deterministische Quell-Fixtures, nicht erfolgreich geladene Live-Sets.
  Ressourcen: max.512 Instanzen, 50.000 Dreiecke pro Platte/Einzelteil,
  60.000 Quelldreiecke insgesamt und 300.000 instanziierte Dreiecke.
- **Pre-Print > Tools > Blocks**: aktuelle G-Code-Datei, X/Y/Z=1..8mm.
  Ausgabe `STL` bleibt zum eigenständigen Slicen erhalten. Ausgabe `Druck`
  erzeugt gefüllte Voxel-Säulen als G-Code mit Brim und langsamer Erstlage.
  Jede Zelle oberhalb Z=0 braucht eine belegte Zelle direkt darunter;
  freie Überhänge werden abgewiesen, nicht mit erfundenen Supports gefüllt.
  Das ist die belegte Toolpath-Occupancy, keine CAD-Solid-Rekonstruktion.
  Druckausgabe wird in derselben FIFO gebaut, aber nicht automatisch gestartet.
- **Mold** liegt ebenfalls unter **Pre-Print > Tools**. **Offset XYZ** ist
  direkt unter **Pre-Print**; seine bisherigen Live-Makros bleiben erhalten.
- **Add to chain** gibt es nun auch für Blocks, Cut & Split, Plot und Mold
  einschließlich Blank Mold. Cut/Mold benötigen **eine konkrete Hälfte**;
  BOTH und Mold-Sektorsätze werden ausdrücklich abgelehnt, nicht still
  auf eine Datei verkürzt. Plot ist ein terminaler Pen-Startjob: benötigt
  einen echten `_PLOT_START EXTRUDE=0`-Eingang, friert Speed/XYZ ein und
  prüft verschobene XY-Grenzen. Keine Filamentdatei als Pen ausgeben.
  Alle zusätzlichen Add-Knöpfe besitzen echte Adapter. Allgemeine
  Modell-/Mehrfachdatei-Toolchains und vollständige Mold-Settingsvererbung
  sind damit **nicht** erledigt.
- **Schablonen > Settings > Bands=1**: eine Motivschablone (dunkles Motiv
  ausgespart), nicht nur eine einzige Druckschicht. 2–4 erzeugt getrennte
  Tonplatten, gegebenenfalls mit ehrlicher Reduktion bei zu wenigen Tönen.
  Optionales Negativ bleibt zusätzlich. Die tatsächliche Materialmaske wird
  nun zeilenweise extrudiert, ohne extrudierte Verbindungen über Aussparungen.
- **Frames > Platte**: `Dazu 2x`, `Letzten weg`, `Leeren 2x`,
  `Erzeugen 2x`, `Liste/Status` und acht kurze Listeneinträge. Jeder Add friert
  die Einstellungen ein und erzeugt zur Vorprüfung die echten Frame-Pfade
  inklusive Rückplatte/Ständer/Brims. Nur vollständige Single-Plate-Frames;
  Split-Kits weiterhin separat erzeugen. Die Gruppenrechtecke werden ohne
  Skalierung gepackt; bei Überfüllung bleibt die Liste bytegleich erhalten.
  Max.8 Jobs ist eine Ressourcengrenze, **kein** Ersatz für die Platzprüfung.
  Gleiche Material-/Düsen-/Layer-/Erstlagenwerte auf einer Platte erforderlich.
  Ausgabe schichtweise, eindeutige Objekt-IDs, angehobene Zwischenfahrten,
  einmal PRINT_START/PRINT_END, additive Dateinamen, kein Autostart.
  Nach einem abgebrochenen/verworfenen wartenden Listenauftrag kann
  `Liste/Status` die Pending-Anzeige wieder freigeben. Liste bleibt gespeichert.

## Erstlage / Brim: umgesetzt, aber globale Abnahme noch offen

Der gemeinsame Geschwindigkeitsnormalisierer begrenzt jetzt das erste
extrudierte Z **je Objekt** auf 50% Normaltempo, höchstens30mm/s; auch reine
Y-Extrusionen und sequentielle Objektstarts werden berücksichtigt.
Modales E und Klippers G91/M82-Verhalten werden unterschieden; wiederholte
Normalisierung verdoppelt ihre M204-Marker nicht mehr. Metadaten SPEED_FIRST
folgen der Begrenzung. Live-Overrides sind weiterhin stärker als Dateivorgaben.

Mehrere bisherige Zweischleifen-Brims haben nun mehrere kontaktierende
Linien; die historische .35mm-Luftlücke wurde entfernt. Auch die Frame-
Rückplatte erhält einen Brim. Für rechteckige/kreisförmige Standardkonturen
reserviert die Linienzahl mindestens1mm (normalisierte Eckhalbierende des
bestehenden Polygonoffsets berücksichtigt). **Nicht jeder Generator ist
auf verpflichtende Brims umgebaut:** alte abschaltbare Brim-Optionen, spezielle
akute Konturen, alle Layout-/Düsenkombinationen und ältere Kalibriermakros
brauchen noch eigene Geometrieprüfungen. Deshalb bleibt U46-07 offen.

## Nachweise und Grenzen

`verification-26.46/` enthält die ausgeführten Tests und Migrationsergebnisse.
Die neue Suite prüft jede tatsächlich gefüllte Erstlagenzelle aller vier
Tonmasken gegen die erzeugte Extrusion, keine Füllpfade durch Aussparungen,
separate Tonflächen, Ein-Ton-Option, Mengen/Originalmaßstab/Provenienz,
Cancel/No-Clobber und zufällige kollisionsfreie Layouts.

Frame-Orakel: vier echte kleine Frames mit ihren Rückteilen auf180x130mm,
fünfter Add verweigert und gespeicherte Liste unverändert. Der erzeugte
Druckjob hat monotone Schichten, acht eindeutige Objekte und Brims sowie
langsame Erstlagen für jedes Objekt. Das ist **keine** Aussage, dass vier
beliebige Frames auf jedes Bett passen.

Das eingefrorene Labels-Referenzmuster hat trotz neuer Brims und Erstlagen-
Geschwindigkeiten identische1913 Nicht-Brim-Segmente inklusive E-Mengen;
der neue Bytehash wird nach diesem unabhängigen Vergleich eingefroren.

**Nicht umgesetzt in26.46:** weitere echte SD-Kalibriermuster, originalgetreue
Komplettmontagen aller Botanical-/RC-Sets, physische Passungs-/Haftungsabnahme,
vollständige Modell-/Mehrfachausgabe-Toolchains und sämtliche Alt-Backlogs.
Audio nicht verändert. Kein automatischer Testdruck, keine reale Bewegung
oder Hardwareänderung durch diese Offline-Prüfung.
