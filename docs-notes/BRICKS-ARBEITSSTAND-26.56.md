# Bricks 26.56 – numerische Nähte und Modellstützen, Auftrag nicht fertig

**Entwicklungsstand, kein installierbares Update.** Produktversion bleibt
26.54. Originalgetreue vollständige Botanicals-G-Codes sind weiterhin nicht
fertig. Vorhandene LDraw-Daten sind kein Nachweis, dass unser Bahnplaner sie
schon vollständig verarbeiten kann. Das ist verbleibende Implementierungsarbeit,
nicht nur eine ausstehende Hardwareabnahme. Keine Ersatzteile, kein Fremdslicer.

## Implementiert

- Die ausdrücklich freigegebenen numerischen Nähte bis **0,01 mm** werden nur
  bei gegenseitig eindeutigem Gegenstück bearbeitet. Abgeleitete 2D-Schnittenden
  mit entgegengesetzter Richtungsbilanz treffen sich im Mittelpunkt, maximal
  0,005 mm je Ende. Ambiguität, Kollaps einer ganzen Kante und neue fremde
  Kantenkreuzungen sperren weiterhin. Arbeits-, Nachweis- und Abbruchbudgets.
- 3D-Korrekturen nur für ganze, gegenläufige, gegenseitig eindeutige offene
  Randkanten. Beide Endpunktpaare und der gesamte Verschiebungscluster müssen
  innerhalb 0,01 mm liegen; keine transitive Fernverschweißung. Keine neuen,
  gelöschten oder umgeordneten Quelldreiecke, keine Umkehr/Kollabierung von
  Flächen. Quell-Dateien unverändert; nur die Arbeitskopie kann korrigiert sein.
  Geschlossene benachbarte Körper werden nicht pauschal zusammengeschweißt.
- `source_mesh_seams` und `source_seams` im Manifest dokumentieren betroffene
  Punkte/Dreiecke bzw. Schnitte, Ausgang/Ziel und tatsächliche Abstände. Enge
  Streifen zwischen belegten 3D-Kanten sind ausdrücklich Korrekturevidenz,
  keine als Original ausgegebenen Flächen. Der LCD-Bestätigungsschritt nennt
  die Grenze und das Manifest. Direkter G-Code, globale FIFO, Mengenprüfung,
  Zweifachbindung und kein automatischer Druckstart bleiben bestehen.
- Kappenprüfung projiziert **tatsächlich auf die schmale Ereignis-Z-Schicht
  beschnittene Dreiecke**, statt nur exakt waagerechte Dreiecke zuzulassen
  oder ganze schräge Flächen als Deckung anzunehmen. Zusätzliche großzügigere
  Flächen-Toleranz verworfen; fehlende Originalflächen werden nicht erfunden.
- Modellstützen entfernen nicht druckbare kleine/schmale Stützkomponenten nur
  aus der Stützmaske, protokolliert je Schicht. Danach werden alle realen
  Stützbahnen und alle Quellbahnen erneut auf Auflage geprüft. Fehlt dadurch
  eine benötigte Stütze, scheitert der gesamte Plan weiterhin.
- Zuerst Stützen innerhalb des ursprünglichen XY-Rechtecks versuchen; nur bei
  geometrischem Scheitern einen zweiten vollständig geprüften Kandidaten mit
  einer Bahnbreite Außenrand versuchen. Keine Wiederholung nach Abbruch oder
  erschöpftem Budget. Beide Kandidaten arbeiten auf getrennten Kopien.
  Tatsächlich extrudierte Stützen erweitern die Packgrenzen; auch die Lagensuche
  prüft den erweiterten Platzbedarf. Seitenzugang, echte Modellbasis, obere und
  untere Luftschicht, Quellenabstand und Brimprüfungen bleiben aktiv.
- GEOS-GeometryCollections werden auf ihre tatsächlichen Flächenanteile
  zerlegt; Kontaktlinien/-punkte werden nicht zu Materialflächen gemacht.

## Tatsächlich erzeugte und rückgelesene Original-G-Codes

| Auswahl aus Originalinventar | Mengen/Farben | Objekte | Quellsegmente | Stützsegmente |
|---|---|---:|---:|---:|
| 40461-1, nur 4032a | 1×15, 6×27, 2×14 | 9 | 29592 | 25344 |
| 40460-1, nur 13564/4032a/85861 | je 2×, Farben 70/2/288 | 6 | 15870 | 12502 |

Die Zahlen nach × sind Rebrickable-Farbkennungen. Exakte Mengen-/Farbprüfung
und reale Objektmarker; Quellsegment-Mittelpunkte aus G-Code gegen starr
transformierte Originalschnittflächen mit 0,002 mm Ausgabetoleranz geprüft:
**0 außerhalb**. Das ist eine zusätzliche Rückleseprüfung, keine unabhängige
Slicerimplementierung, keine lückenlose Volumen- oder physische Passungsabnahme.
Das sind ausdrücklich **keine vollständigen Sets**. Prüfskripte, Quelldateihashes,
Manifestdaten und Ergebnisse unter `verification-26.56-work/`. Die tatsächlich
erzeugten Entwicklungs-G-Codes liegen nur unter dem ausgeschlossenen
`releases/actual56/`, nicht als vermeintlich vollständiger Satz im Paket.

## Vollständige Listen erneut geprüft

| Satz | Positionen / Teile | gesperrt 26.55 → 26.56 | Ergebnis |
|---|---:|---:|---|
| 40646-1 | 16 / 216 | 10 → 10 | BLOCKED |
| 40461-1 | 19 / 111 | 17 → 14 | BLOCKED |
| 40460-1 | 21 / 120 | 18 → 15 | BLOCKED |

Alle 56 Positionen/447 Exemplare angefordert und jede Position geprüft; keine
neu gesperrte Position. Zusätzlich bestanden: 4032a in Farben 15/27/14 sowie
13564/70, 4032a/2, 85861/288. Kein vollständiger Satz veröffentlicht;
`partial_gcode_published=false` in jedem Satzbericht.

Weiter offen: echte offene/inkonsistente Schnittfälle, Ereignisflächen,
Loch-/Kleindetailerhaltung, weitere sicher zugängliche Stützen und allgemeine
Start-/Überhanggeometrie. Konkrete Teil-/Lagenfehler stehen in den drei
`*-proof.json`. Es wäre falsch, die verbleibenden Fehler pauschal den Quellen
zuzuschreiben oder nur die Schutzprüfungen zu entfernen. Auch Zusammenbau,
physische Passung und die übrigen U46-Aufträge sind damit nicht abgeschlossen.

## Tests und Sicherheit

Elf gezielte Suiten (40, 47–56) mit Exit 0; 14 neue Tests. Neue Tests sowie die
25 Modellstütz-/Farbdrucktests zusätzlich unter Shapely 1.8 bestanden. Synthetische
Negativfälle umfassen fehlende Kappen, zu große/mehrdeutige Nähte, Kantenkreuzung,
geschlossene Nachbarkörper, Arbeitsbudgets und Abbruch. Bestehende Hohlraum-,
Luftschicht-, Extrusionsbasis-, Mengen- und atomare Ausgabetests unverändert grün.
GEOS gibt bei einigen Originalkandidaten weiterhin Buffer-Warnungen aus; diese
werden nicht als Erfolg interpretiert oder durch pauschale Reparatur unterdrückt.

Offline-Originalquellen wie 26.55: Official-Revision
`7445329b39b9f28d23e0b4ee8121e9faddddc8fb`; drei Unofficial-1941-Dateien aus
Spiegel `6f7e653882f19734f988c77032491021ed7a4e9a`, keine kanonische Bytegleichheit
behauptet. Verwendete Inventare sind der bestehende CSV-Snapshot, keine aktuelle
Live-API-Abnahme. Keine Zugangsdaten verwendet, gespeichert oder paketiert.
Keine Druckerkonfiguration geändert, keine Hardwarebewegung, kein Druckstart.
