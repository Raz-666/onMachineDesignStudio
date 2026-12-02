# 26.50 – Drucklage für direkten Original-Bricks-G-Code

## Bedienung

**Bricks → Originalkatalog → Teileliste → Lage** einstellen, danach wie bisher
**G-Code erzeugen 2x**. Das Drehen am Lage-Eingabefeld speichert nur den Wert:
Es startet weder eine Generierung noch einen Druck. Die Lage gehört zum
unveränderlichen FIFO-Auftrag und zur Zweifachbestätigung. Änderst du sie nach
dem ersten Klick, musst du erneut bestätigen.

| Auswahl | Verhalten |
|---|---|
| Original | Bisherige Quelllage; Standard und kompatibel zu 26.49 |
| Auto 6 Lagen | Sechs achsenparallele, echte Drehungen prüfen und eine geeignete wählen |
| Umdrehen | 180° um Quell-X, bisherige Oberseite nach unten |
| Auf X+ / X- | Positive/negative Quell-X-Richtung wird Druck-Z nach oben |
| Auf Y+ / Y- | Positive/negative Quell-Y-Richtung wird Druck-Z nach oben |

Die Achsen beziehen sich auf die bereits nach Druck-mm umgerechnete
Originalquelle, nicht auf eine erfundene neue Teileform. Kein Prozentmaßstab,
keine Spiegelung. Jede Matrix hat Determinante +1. Alle Abstände, Löcher und
ursprünglichen Dreiecke bleiben im Quellmodell erhalten.

`CATALOG_GCODE` übernimmt die gespeicherte Lage. Sie ist auch als streng
geprüftes Feld `orientation` im eingefrorenen Druckauftrag enthalten; alte
26.49-Aufträge ohne dieses Feld bedeuten weiterhin `ORIGINAL`.

## Was Auto tatsächlich prüft

- Reales Bett einschließlich Brim-/Linienreserve, Z-Höhe einschließlich Hop,
  verbleibendes Bahnbudget, Material und tatsächliche Schichtplanung.
- Dieselben offenen/verzweigten/mehrdeutigen Schnittkonturen, verlorenen
  Details, fehlenden Quell-Deckflächen und Support-/Brückenregeln wie 26.49.
  Eine bloß passende Bounding Box reicht ausdrücklich nicht.
- Bei Auto und den neuen expliziten Lagen: belegte, horizontale Quellflächen
  als Bettkontakt. Mindestfläche vier Linienbreitenquadrate. Die erste
  Material-Schnittfläche muss innerhalb eines halben 45°-Schichtschritts über
  diesen Flächen liegen. Eine Punktauflage wird nicht durch einen großen
  Brim als vermeintlich druckbar erklärt. Dies ist keine physische
  Haftungs-/Kippsicherheitszertifizierung.
- Auswahl nur unter akzeptierten Bahnplänen: zuerst kleinere maximale Brücke,
  dann weniger Brückenschichten, größere echte Quell-Auflage, geringere Höhe,
  kleinere Grundfläche und zuletzt feste Kandidatenreihenfolge. Nicht primär
  Packdichte oder schnellste geschätzte Druckzeit.
- Maximal sechs Kandidaten und 16 Millionen geschätzte Dreieck/Schnitt-Tests
  pro Teil in der Suche; die alten Einzelplan-Grenzen bleiben zusätzlich
  aktiv. Bei erreichtem Suchbudget darf eine bereits geeignete Lage verwendet
  werden, aber `search_complete=false` benennt die unvollständige Suche.
  Das ist kein globales Optimum und keine kontinuierliche 3D-Orientierung.
- STOP/SKIP bleibt kooperativ über die echte gemeinsame FIFO. Abbruch ist
  kein „ungeeigneter Kandidat“, nach dem einfach weiterprobiert wird.

Eine ausdrücklich gewählte, ungeeignete Lage wird abgelehnt, nicht heimlich
auf Auto oder ein Ersatzteil umgeschaltet. In `Original` bleiben Zulassungs-
und Bahnregeln aus 26.49 erhalten, ohne neue Kontaktflächenregel. Ein eigener
Vorher/Nachher-Nachweis bestätigt identische ursprüngliche G-Code-Bytes
bei gleichem Release-Stempel für Testkörper und echtes Original 3001.

## Ergebnis und Rückverfolgbarkeit

Weiterhin echte G-Code-Dateien mit Mengen/Farbplatten, kontaktierendem Brim,
langsamer Erstlage, EXCLUDE_OBJECT und normalem PRINT_START/PRINT_END. Kein
Modell-Handoff, kein externer Slicer, keine Auswahl und kein Auto-Druckstart.

Im Manifest je Teil: gewünschte/gewählte Lage, reine Drehmatrix,
Originalabmessungen, Kandidatenbefunde, echte Auflagefläche, Brücken und
Suchbudgetstatus. Je Instanz zusätzlich die vollständige starre
`source_to_bed`-Transformation einschließlich XY-Plattendrehung und
Translation. Diese beschreibt den Quellkörper in mm; die Extrusion tastet
Quellschichten mittig ab und fährt deren jeweilige Oberkante an.

Quell-ID, Farben, Mengen, Lizenz- und Hashbelege bleiben erhalten. Kein
Reparieren, Lochfüllen, Skalieren, Spiegeln oder synthetischer Ersatz.

## Konkreter Originalnachweis

`verification-26.50/original-orientation-proof.json` verwendet das tatsächliche
LDraw-Original **3068b.dat (Tile 2 x 2 with Groove)** aus dem historischen,
gepinnten Mirror `1f24cac1821b9a86a5a84cd3a40291aad24679b3`.

Die ursprüngliche Lage wird durch die echte Bahnprüfung abgelehnt. Auto
wählt die umgedrehte Lage und erzeugt für **zwei Instanzen** direkt G-Code
mit **16 Schichten bis 3,2 mm**, ohne Brückenkühlbefehle, hier mit Material
ABS. Ein bekanntes Hohlraumfenster zwischen Außenwand und Unterseitenröhre
bleibt in beiden tatsächlich extrudierten Teilen frei. Es wird nicht etwa
mit einem generischen flachen Quader ersetzt. Alle Quellen/Hashes und
Messwerte stehen im Proof; fremde DAT-Dateien und erzeugter G-Code bleiben
nur unter ignoriertem `releases/`, nicht im Produktpaket.

Dies ist ein Offline-Bahnbeleg, keine physische ABS-/Haftungs-/Klemmabnahme
und keine aktuelle Live-Rebrickable- oder offizielle Bibliotheksabnahme.

## Weiter offen

Allgemeine Supports, Dekor-/TEXMAP-Filamentseparation, beliebige nicht
achsenparallele Winkel, automatische Set-Montage und vollständige Botanicals-
Sätze sind **nicht** implementiert. Auch ein gedrehtes Original kann weiterhin
abgelehnt werden. Die ursprünglichen Düsen-/Geometrie-/Material-/Größenlimits
und die Shapely-Abhängigkeit bleiben bestehen; siehe `BRICKS-GCODE-26.49.md`.

U46-01 und die übrigen Backlogs bleiben entsprechend teilweise/offen.
Kein Drucker wurde angesprochen, keine Konfiguration oder Bewegung geändert.
