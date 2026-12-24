# Range: Spardose mit Boden- oder Oberseitenschlitz – offen

## Aktuell: Testzugang wieder geöffnet

**Offline-Versuch, Commit `916a53b`:** `r2_coin_top_slot.py --auto`
probiert beide Schlitzrichtungen auf einem begrenzten Raster anhand markierter
Top- und Solid-Infill-Bahnen. Ein vollständig abgetasteter Rand und eine obere
Höhendifferenz begrenzen die Kandidaten; kleine höchste Inseln werden übergangen.
Geschützte/unbekannte Bahnen im Schnitt und Bahnen über der Kandidatenöffnung
verwerfen den jeweiligen Kandidaten. Die Ausgangsdatei wird nach der Suche per
SHA-256 gegen die Schnittdatei geprüft; erst danach wird ohne Überschreiben
publiziert. Die Breite, Schnitttiefe und das tatsächliche Z-Hop-Modell muss der
Nutzer angeben. Der Schnitt geht gegebenenfalls über mehrere Z-Schichten und
ändert nur Top-/Infill-Rollen. Er startet keinen Druck. Optional liefert
`--passage-layer-height MM` nach dem Schnitt eine nicht sperrende Schätzung
für den geraden aufrechten Korridor an der gewählten Orientierung und
abgetasteten Eintrittshöhe, nicht an der höchsten Höhe des gesamten Objekts.
Im aktuellen Arbeitsstand wird der Münzquader nun bis eine angenommene
Schichthöhe über die unterste markierte Objektbahn nach unten verschoben;
so können Hindernisse unterhalb des ursprünglichen Eintrittsbereichs erkannt
werden. Diese Zielhöhe ist kein Nachweis, dass sich dort ein Innenraum befindet.
Die 3D-Schätzung verwendet dasselbe explizite Z-Hop-Modell und dieselbe
Bogenauflösung wie Suche und Schnitt sowie zusätzlich ein vertikales
Unsicherheitsband von 6,2 mm. Maschinenzustand und diese Angaben bleiben Annahmen.
Unbekannte Analyse oder eine Kollision verhindert die Ausgabe nicht; ein
freier Schätzwert beweist weder Zugang noch Passung oder Hohlraum. Alte
Passagevermerke werden bei einem erneuten Schnitt entfernt. Neue Range-Dateien
speichern die angenommene Bodenmitte und Ausrichtung als Diagnosemarker. Falls
dieser eindeutig gültig ist und Annahmen für die Deckelschätzung vorliegen,
wird auch der Bodendurchgang am geänderten Körper neu geschätzt. Fehlen diese
Angaben, insbesondere bei älteren Dateien, bleibt eine Invalidierungswarnung;
ohne neue Deckelschätzung gilt dies auch für den Deckel. Marker und Schätzung
sind Annahmen, kein Nachweis einer physischen Öffnung oder Passage.

**Grenzen:** Solid-Infill kann innen liegen, Rasterpunkte beweisen keine
zusammenhängende Oberfläche; Bahnbreite, Maschinenzustand und vorhandene Tags
sind Annahmen. Nur bis zu 16 hohe Kandidaten je Ausrichtung werden geprüft.
Kein Nachweis für Außenfläche, verbundenen Hohlraum, Münzpassage, Tragfähigkeit,
Kollisionen oder physische Passung. Bei unbekannten/zu umfangreichen Daten kann
der Versuch ohne Ausgabe scheitern. Im aktuellen Arbeitsstand ist die Suche optional in die normale Range-Menü-/
Queuefunktion integriert. Die Queue friert Eingaben und eine verfügbare
Bogenauflösung ein; bei Suchfehler oder Abbruch wird keine Datei veröffentlicht.
Eine automatische Druckfreigabe ist das nicht. Der bisherige planare COIN-Pfad
bleibt unverändert und nutzbar.

Auf ausdrückliche Nutzeranweisung ist die COIN-Sperre aufgehoben. Boden- und
Deckelschlitz können als Range-Datei erstellt und praktisch getestet werden.
Der vorhandene Stand bevorzugt einen mittigen Schlitz in der erzeugten Boden-
oder Deckelplatte. Passt die Mitte samt Rand nicht, sucht ein begrenztes Raster
andere passende Positionen in dieser planaren Fläche; falls die bisherige
Ausrichtung nicht passt, prüft der aktuelle Arbeitsstand zusätzlich eine um
90 Grad gedrehte Lage und richtet den planaren Münzkorridor-Schätzer daran aus.
Diese Änderung ist in `6a0669b` enthalten und hat den vollständigen lokalen
Workflow sowie GitHub-CI durchlaufen; sie prüft weder alle möglichen Positionen
noch räumliche Topflächen. Range versucht jetzt zusätzlich, im behaltenen Körper die als
Sparse/Solid-Infill markierten Bahnen innerhalb einer rechteckigen XY-Säule zu
entfernen. Erzeugter Boden/Deckel sowie Wand- und Stützrollen bleiben erhalten. Bei
gleichzeitigem Boden- und Deckelschlitz werden unterschiedliche Ankerbereiche
separat bearbeitet und ihre Ergebnisse einzeln angegeben; gleiche Bereiche
werden nicht doppelt verarbeitet.
Unbekannte Bewegungen, Bögen ohne bekannte Geräteauflösung, Retractzustände
oder Arbeitsgrenzen führen nicht zu einer COIN-Sperre: Die Datei mit Schlitz
bleibt verfügbar und enthält einen Hinweis, dass der Körper unverändert blieb.
Der jeweilige Ergebnisvermerk steht im G-Code. Ein zusätzlicher, nicht
sperrender Schätzer prüft dort einen geraden, aufrechten Münzquader auf
modellierte Extrusionsbahnen. Ein freier Korridor beweist keine reale Passage,
insbesondere nicht bei abweichenden Bahnbreiten, unbekannten Zuständen oder
Bewegungen. Beim 80×80×35-Beispiel liegt eine Solid-Infill-Bahn nur im erweiterten
Z-Hop-Unsicherheitsbereich. Der Hinweis unterscheidet dies jetzt von einer
Kollision im modellierten Korridor; beides ist kein physischer Passungsnachweis.
Unklassifizierte Extrusion außerhalb der anhand bekannter Objektrollen ermittelten
Höhe macht die Schätzung nun unbekannt, statt einen freien Weg oder eine zu geringe
Objekthöhe zu behaupten; eine erkannte Kollision hat Vorrang. Bügelbahnen zählen
zur Objekthöhe, bekannte Stützbahnen nicht, bleiben aber Hindernisse. Die
Klassifikation ersetzt keine räumliche Modellrekonstruktion.
Druckbarkeit und ein hoch gelegener 3D-Schlitz auf gekrümmter Oberfläche sind
noch nicht automatisch nachgewiesen beziehungsweise umgesetzt. Die folgenden Arbeitsnotizen sind
historisch; ältere Sperr- und Nichtintegrationshinweise sind überholt. Druck
und Test entscheidet der Nutzer.

## Neuer Topologie-Baustein: nur zertifiziertes Testmodell

`assess_model_cavity` in `tools/r2_coin_geometry.py` untersucht ein begrenztes,
vom Aufrufer vollständig als Luft/Material/unbekannt zertifiziertes Voxelmodell.
Ein achsenfestes Münzquader-Modell muss vom Gitterrand aus durch einen vom
Aufrufer festgelegten ebenen Schlitz zu einer Zielposition gelangen. Nach dem
virtuellen Verschließen dieses Schlitzes wird geprüft, ob die Ziel-Luftkomponente
noch den Gitterrand oder unbekannte Zellen berührt. Ausgaben unterscheiden
`model_enclosed`, `model_open`, `unknown`, `no_model_path` und `portal_mismatch`;
sechsfach benachbarte Voxel sind eine diskrete Annahme, kein Lecknachweis für
reale diagonale Spalte. Speichermenge und Schlitz-Arbeit sind begrenzt, der
Eingabezustand wird eingefroren. Synthetische Tests behandeln intakte und
undichte Hüllen, unbekannte Wände, Zwischenböden, falsche Schlitzangaben und
veränderliche Eingaben.

**Nicht in Range/Queue integriert:** Ein vollständiges, verlässlich als
Luft/Material/Unbekannt klassifiziertes Modell und ein als außenliegend
identifizierter Schlitz fehlen weiterhin. G-Code-Bahnmittellinien oder bloßes
Fehlen von Extrusion liefern diese Zertifizierung nicht. `model_enclosed` ist
nur ein Ergebnis relativ zum bereitgestellten Modell, keine Druckfreigabe,
kein physischer Hohlraum- oder Passungsnachweis. Als nächster Schritt ist eine
konservative Herkunft und Klassifizierung des Modells erforderlich, bevor der
Baustein sinnvoll auf erzeugte Dateien angewendet werden kann.

## Nutzerauftrag

COIN ist gegenüber normalen runden und polygonalen Öffnungen eine eigene
Funktion: Die erzeugte Geometrie soll innen so hohl wie druckbar möglich sein,
so dass die Münzen durch einen dauerhaft verbundenen Hohlraum gelangen können.
Für einen **Bodenschlitz** muss eine ausreichend zusammenhängende Auflagefläche
vorhanden sein. Für einen **oberen Schlitz** soll eine geeignete, möglichst
hoch liegende Fläche gesucht und mit einem Quader entsprechend der lichten
Schlitzmaße auch über mehrere unterschiedliche Z-Schichten geschnitten werden;
der höchste Punkt muss nicht geeignet sein. Wände und äußere Stützen sollen
möglichst erhalten bleiben. Die anderen Lochtypen sollen weder ausgehöhlt
noch auf Füllung geprüft werden. Zielmaß des 2-Euro-Schlitzes: nominal
27,75 × 4,20 mm. Druck-, Maß- und Passungsprüfung am realen Objekt bleibt nötig.

## Analyse vor Aufhebung der Sperre (historischer Zwischenstand)

Die bisherige COIN-Implementierung schneidet nur den erzeugten flachen
Boden/Deckel an der Mitte aus. Sie entfernt keine innere Füllung, beweist
keinen zusammenhängenden Geldraum, erkennt keine Münzpassage und findet auch
keinen hoch gelegenen gekrümmten Bereich für einen 3D-Boolean. Ein einzelner
Featuretag beweist die räumliche Position oder die Funktion einer Wand,
Füllung oder Stütze nicht. Entfernt man blind `INFILL-SPARSE` und/oder
`INFILL-SOLID`, können Decken ohne Auflage, abgelöste Teile, versperrte
Zwischenräume oder Kollisionen entstehen; es wäre keine verlässliche Spardose.

**Historisch war COIN vorübergehend für Boden und Deckel gesperrt:** Vor der
Veröffentlichung meldet Range die nicht erfüllten Voraussetzungen und erstellt
keine Druckdatei. Die Nutzerquelle wird nicht verändert. ROUND/POLYGON/OFF
bleiben unabhängig davon funktionsfähig. Auswahl und ursprüngliche nominale
Slotgeometrie bleiben im Code erhalten; die Warnung ist auch im Menü und
RANGE.pdf sichtbar. Die durchlaufende Range-Featureanalyse zählt bei einem
COIN-Versuch die im beibehaltenen Fenster erkannten extrudierenden Feature-
segmente. Das ist nur eine Diagnose, kein Hohlraumnachweis und kein Entfernen
von Füllung.

## Für die tatsächliche Umsetzung noch erforderlich

1. Zustands- und featuretreue Rekonstruktion der ausgewählten Schichten
   einschließlich Bögen, relativer/absoluter Extrusion, Retracts und
   verlässlicher Trennung äußerer Stützen von Objektinnenräumen. Unklare
   Rollen dürfen nicht stillschweigend gelöscht werden.
2. Topologieanalyse der Hohlraumkomponenten und einer für die Münzgeometrie
   zusammenhängenden Passage, einschließlich Wandstärke, Inseln, Böden,
   Innenflächen, Öffnungsrand und Toleranzen; nicht nur ein Mittelpunkt- oder
   Boundingbox-Test. Eine 2-Euro-Münze hat Durchmesser 25,75 mm und Dicke
   2,20 mm, die eingestellte Zugabe allein beweist die Passage nicht.
3. Erzeugung oder gezielte Entfernung von Bahnen ohne E-/Modalfehler, mit
   statisch prüfbaren Stütz-/Überhang- und Brückenbedingungen; bei fehlendem
   Nachweis klare Ablehnung statt manipulierter Datei.
4. Geeignete Bodenkontur suchen und für die Oberseite räumlich nach hohen,
   genügend großen Kandidaten suchen; vertikalen oder anderweitig klar
   definierten Schneidkörper auf tatsächliche Extrusionsbahnen anwenden,
   ohne Außenstützen fälschlich zum Objekt zu zählen. Danach Zugänglichkeit
   des Schlitzes zum Speicherraum nachweisen.
5. Große Tests mit Vase, gefüllten Primitiven, Mehrfachobjekten, geschlossenen
   Zwischenböden, Bögen, komplexen konkaven/gekanteten Topflächen, ABS/REL-E,
   unbekannten Featuretags sowie Gegentests ohne COIN. Queue, Toolchain,
   Display, Handbücher, Vorschau und Fehlermeldungen gemeinsam durchprüfen.

Keiner dieser Schritte ist durch die Sicherheitsabschaltung als erledigt
behauptet. Insbesondere ist eine Elefantenrücken-Platzierung derzeit noch
nicht implementiert; verfügbare G-Code-Bahnen sind nicht automatisch ein
vollständiges solides CAD-Modell.

## Fortsetzung: räumlicher Schlitzschnitt

`tools/r2_coin_geometry.py` enthält nun einen unabhängig getesteten
3D-Segment-Quaderschnitt als geometrischen Baustein für den späteren Schlitz
über mehrere Z-Schichten hinweg. Er liefert die außerhalb liegenden
Parameterintervalle und unterstützt einen konservativen zusätzlichen Abstand;
die Wiederausgabe von G-Code oder die Prüfung von Bahnbreiten und
Extruderzustand ist nicht enthalten. Tests umfassen Schräg- und vertikale
Segmente, Berührung, umgekehrte Richtung und 100.000 deterministische
Stichproben gegen einen unabhängigen Punkt-im-Quader-Test.

**Die COIN-Sperre bleibt aktiv.** Der Baustein ist noch nicht an Range
angeschlossen und erbringt weder die gesuchte Schlitzposition noch einen
zusammenhängenden Hohlraum oder sichere, druckbare Bahnen. Als nächstes sind
Modal-/Bogenrekonstruktion und eine topologische Innenraumuntersuchung nötig;
Bestehendes nicht als fertige Spardosenfunktion ausgeben.

Der vorgezogene Arbeitsblock Dateiinformationen wurde inzwischen bearbeitet;
Stand und Grenzen stehen in `DATEIINFO-VOR-START-2026-12-12.md`.


## Fortsetzung: konservativer Hohlraum- und Oberflächencheck

`tools/r2_coin_geometry.py` enthält jetzt zusätzlich unabhängig testbare
Analysebausteine:

- Ein auf 262.144 Zellen begrenztes 3D-Modell behandelt unbekannte Zellen als
  belegt. Extrusionssegmente können mit konservativem, absichtlich zu großem
  rechteckigem Bahnhüllkörper rasterisiert werden; an der Gittergrenze oder
  bei Überschreiten des Arbeitsbudgets wird abgelehnt.
- Ein Münzquader umschließt die aufrechte 2-Euro-Münze samt Spiel (nominal
  27,75 × 4,20 × 27,75 mm). Die Suche prüft für jede Position den gesamten
  Quader, nicht nur seinen Mittelpunkt, und sucht eine durchgehend freie,
  achsenparallele Passage. Ein unbekanntes oder belegtes Voxel blockiert.
- Ein separater Oberflächenfilter nimmt nur zusammenhängende rechteckige
  Flächen samt Rand an, verwirft Löcher und zu große Höhenunterschiede und
  sortiert geeignete Flächen nach ihrer niedrigsten Höhe. Eine kombinierte
  Kandidatensuche bevorzugt den höchsten vorab geprüften Kandidaten mit
  nachgewiesener Quaderpassage. Das ersetzt keine Prüfung, ob diese Fläche
  tatsächlich außen liegt oder der Körper dort druckbar geschnitten wird.
- Tests prüfen u. a. verdeckte Innenböden, schmale Engstellen, unbekanntes
  Material, Höhenprofile, Inseln, Nominalmaß, Umwege sowie 300 Zufallsmodelle
  gegen einen unabhängigen vollständigen Suchalgorithmus.

**Keine COIN-Freigabe:** Die Analysen arbeiten bislang auf künstlich
bereitgestellten Voxel-/Höhenmodellen. Eine zuverlässige vollständige
Rekonstruktion des tatsächlichen G-Codes mit Bahnbreiten, Bögen, Extruder-
zustand und Rollen sowie deren Verbindung zur bearbeiteten Range-Ausgabe fehlt.
Ebenso fehlen die sichere Füllungsentfernung, der tatsächliche 3D-Schlitzschnitt
und Druck-/Stütznachweise. Die Modelle dürfen keinesfalls als Beweis für einen
realen Druck interpretiert werden. COIN bleibt gesperrt, und es wurde keine
Spardosen-Druckdatei freigegeben.

## Fortsetzung: strikte G-Code-Bahnrekonstruktion

`tools/r2_coin_path.py` verbindet jetzt für einen ausdrücklich gewählten,
in sich geschlossenen G-Code-Block die Rückverfolgung von XYZ, absolutem und
relativem E, explizitem Retract-Rückstand sowie Klipper-Bögen mit der
konservativen Belegung aus `r2_coin_geometry.py`. Teilweise Rücknahme in einem
Druckzug wird erst ab dem nachweislich extrudierenden Anteil als Material
markiert. Die tatsächliche Klipper-Bogenauflösung und der initiale
Retract-Zustand müssen bekannt und angegeben sein. Feature-Marker werden als
Bezeichnungen mitgeführt, sind aber **kein** Beweis für eine entfernbar
innenliegende Bahn. Überschreitung von Arbeits-/Speichergrenzen, unbekannte
Koordinaten, XYZ-G92, unbekannte Makros, M221 und Firmware-Retracts werden
abgelehnt, nicht geschätzt.

Tests verbinden einen real generierten Shape-Bahnabschnitt mit dem
Voxelprüfer und prüfen absolute/relative E-Modi, Rücknahme, Bögen und
Fehlerfälle. **Wichtiger Befund:** Der komplette erzeugte Shape-Druck enthält
G10/G11; sein voller Körper wird daher zurzeit ausdrücklich abgelehnt. Diese
Befehle können Z-Hop und variablen Retract auslösen. Sie dürfen nicht einfach
als bewegungslos eingestuft werden. Der analysierte Teilabschnitt ist kein
vollständiges Modell, kein Nachweis einer realen Spardose und keine Freigabe.

Nächste Schritte im selben Arbeitsblock: die tatsächlich konfigurierten
Firmware-Retract-/Z-Hop-Zustände oder einen anderen beweisbar äquivalenten
sicheren Ansatz behandeln; den vollständigen Range-Ausschnitt samt externen
Stützen, Bögen, Rollen und Bahnbreiten rekonstruieren; erst dann Hohlraum,
Oberseitenkandidaten, Bahnbearbeitung und Druckbarkeit zusammenführen.
Bis dahin bleibt COIN gesperrt; der Nutzer-Quell-G-Code wird nicht verändert.

## Fortsetzung: Firmware-Retract-Vertrag und Schnittplanung

Der strikte Bahnleser kann nun **optional und nur unter ausdrücklich gesetztem
Offline-Vertrag** gepaarte R2-G10/G11-Reisen modellieren: unveränderte
beigelegte Makros, initial nicht retrahiert und nicht geliftet, keine
Extra-Unretract-Extrusion, absoluter XYZ-Modus und keine Extrusion während des
Paares. Ein vom Datei-G-Code geändertes Z muss zum ursprünglichen Z zurück;
die bedingt geänderte Geschwindigkeit wird anschließend als unbekannt
behandelt. Ohne diesen Vertrag bleibt G10/G11 abgelehnt. Tests vergleichen die
Z-Hop-Rückkehr gegen die echten R2-Makrovorlagen mit simulierter Bewegung und
verarbeiten unter dem Offline-Vertrag einen vollständigen Shape-Körper mit
über 4.000 Extrusionszügen. Sie beweisen weder, dass der tatsächliche
Druckerzustand den Vertrag erfüllt, noch dass die gesamte Druckdatei inklusive
Startmakro und externer Geometrie modelliert wurde.

Eine geometrische Schnittplanung teilt einen geraden Extrusionszug nun in
zusammenhängende Extrusions- und reine Reiseabschnitte und verteilt den
Filamentanteil entsprechend den erhaltenen Strecken. Sie erzeugt **keinen**
G-Code und enthält keine Retract-/Kollisions-/Rundungsfreigabe. Ein
Zufallsorakel prüft 1.000 weitere Schnitte unabhängig auf Kontinuität,
E-Anteile und Bewegung außerhalb der Quaderöffnung.

Diese Änderungen sind noch nicht an die Range-Ausgabe angeschlossen. Die
verbindende Prüfung, sichere G-Code-Neuausgabe, gezielte Aushöhlung sowie
Druckbarkeits- und Stütznachweise fehlen weiter. COIN bleibt deshalb gesperrt.

## Experimenteller G-Code-Schnittbaustein

`tools/r2_coin_rewrite.py` kann einen **vollständigen, vorab streng geprüften
Offline-Block** für einen gegebenen Quader umschreiben. Er verändert nur
explizit ausgewählte Infill-Rollen und nur gerade G1-Druckzüge mit absolutem
XYZ, relativem E und ohne offenen Retract-Rückstand. Wand- und Stützrollen
sind nicht auswählbar. Schnittstücke werden als Reisen ausgegeben; erhaltene
Abschnitte behalten ihren proportionalen E-Anteil. Unbekannte Befehle,
mehrdeutige Syntax und nicht unterstützte Schnitte brechen ab. Eine kleine
Quadervergrößerung kompensiert die Koordinatenrundung. Tests rekonstruieren
umgeschriebene Bahnen und prüfen 250 zufällige Schnitte sowie Schutz- und
Fehlerfälle.

**Keine Freigabe:** Das ist weder eine Innen-/Außenklassifikation noch eine
Prüfung von Oozing, Tragfähigkeit, Überhängen, Kollisionen oder Münzpassage.
Auch eine Infill-Kennung beweist nicht, dass Material gefahrlos entfernt
werden kann. Firmware-Retracts im vollständigen Body und absolute E-Schnitte
werden von diesem Schreiber nicht unterstützt. Er ist nicht mit Range
verbunden; COIN bleibt gesperrt und es wird keine Druckdatei publiziert.

## Experimenteller 3D-Schnitt für Deckflächen (Arbeitsstand)

`rewrite_top_slot_block` in `tools/r2_coin_rewrite.py` ist ein separat
aufrufbarer Offline-Baustein für einen vom Aufrufer gewählten räumlichen
Quader. Er kann explizit als Topfläche oder Infill markierte Bahnen über
mehrere Höhen schneiden. Außen-/Innenwände, Boden-, Stütz- und unbekannte
Rollen werden nicht umgeschrieben. Bei Firmware-Retract muss die Z-Hop-Annahme
explizit festgelegt werden; die Eingabe ist auf 8 MiB begrenzt, eine
Speichermessung auf dem Raspberry Pi steht aus. Tests prüfen
mehrere Z-Ebenen, einen schrägen XYZ-Zug, absolute Extrusion, Ablehnungsfälle
und einen tatsächlich erzeugten Range-Körper mit zwei Z-Hop-Modellen.

**Manueller Testzugang:** `python3 tools/r2_coin_top_slot.py --help` bietet die
Verwendung auf einer erzeugten Range-Datei mit manuell angegebenem Quader,
Zugabe und explizitem Z-Hop-Modell. Die Ausgabe ist eine neue, vor Veröffentlichung
mit Metadaten versehene Datei; Quelle und bestehende Ausgaben werden nicht
überschrieben. Frühere Münzweg-Schätzungen werden entfernt, weil sie nach dem
Schnitt nicht mehr gültig sind. Der Baustein wählt keinen Ort und kennt die
tatsächliche Oberfläche nicht. Er weist weder Stützung, Tragfähigkeit,
Innenraumverbindung noch physische Passung nach. Ein Schnitt kann von erhaltenen
Wänden oder Stützen versperrt bleiben. Automatische Oberflächensuche und
Ermittlung des Maschinenzustands fehlen; der planare Menüpfad bleibt unverändert.

## Erweiterter Bahn-Schreiber

Der isolierte Schreiber behandelt inzwischen auch absolute E-Ziele: Er schaltet
für einen Schnitt vorübergehend auf relatives E und stellt das ursprüngliche
absolute E-Ziel mit `G92 E` wieder her. Klipper-Bögen werden bei angegebener
Bogenauflösung in dieselben Planner-Sehnen zerlegt und geschnitten. Unter dem
expliziten R2-Vertrag lassen sich außerdem gepaarte G10/G11-Reisen eines ganzen
erzeugten Shape-Körpers verarbeiten. Tests rekonstruieren die Ausgabe erneut,
prüfen Rücknahmen nach absoluten Schnitten und vergleichen Außenwand-,
Innenwand- und Stützextrusion. Der Schreiber ist weiterhin nicht mit Range
verbunden; der normale COIN-Testzugang bleibt unverändert offen.

Die erste reale Range-Ausgabe enthält zwischen G10 und G11 einen Schichtwechsel.
Bei eingeschaltetem Z-Hop kann G11 abhängig von der tatsächlichen Hop-Höhe auf
Basis-Z zurückfahren; eine pauschale Simulation des neuen Z wäre falsch. Unter
expliziter Voraussetzung `r2_zhop_disabled=True` lässt sich jetzt auch ein
vollständiger echter Range-Block mit diesem Schichtwechsel rekonstruieren und
experimentell schneiden. Ohne diese Voraussetzung bleibt die frühere engere
Paarprüfung erhalten. Die Voraussetzung wird nicht automatisch für einen
konkreten Drucker behauptet. Beim Ausgeben eines XY-Schnittes wird kein
zusätzlicher Z-Befehl mehr eingefügt, wenn die Quelle keinen enthält. Die
Funktion ist noch nicht mit der Range-Pipeline verbunden.

## Z-Hop-Modell für Schichtwechsel

Neben dem ausgeschalteten Z-Hop kann der Offline-Bahnleser nun alternativ eine
explizite feste Hop-Höhe und Z-Obergrenze verwenden. Unter dem angegebenen
Vertrag (Druck läuft, Z referenziert, mitgelieferte R2-Makros und unveränderte
Einstellungen) bildet er den bedingten Lift und das bedingte Absenken auch
bei einem Z-Befehl zwischen G10 und G11 nach. Sechs Fälle einschließlich des
Schichtwechsels und der Z-Grenze werden gegen die echten Makrovorlagen im
Dispatcher geprüft. Reale Range-Dateien werden mit zwei Hop-Höhen geschnitten
und rückrekonstruiert; Außen- und Innenwände bleiben dabei unverändert.
Die Berechnung kennt die spätere Druckerkonfiguration nicht automatisch und
ist noch nicht an die Range-Erstellung angeschlossen. Der COIN-Testzugang ist
unverändert offen.


## Versuchsweise Integration der Körperaushöhlung

COIN schneidet jetzt ausschließlich im beibehaltenen Range-Körper eine
rechteckige, vom Ankerrand zurückgesetzte XY-Säule aus deklarierten Sparse-
und Solid-Infill-Bahnen. Die Kopf- und Fußblöcke liegen außerhalb des
Schnittbereichs. Nur planare Bewegungen ohne Z-Wort werden verändert: Damit
ist der XY-Schnitt unabhängig von der tatsächlichen R2-Z-Hop-Höhe. Absolute
und relative E-Ziele werden behandelt. Der Reader und Schreiber arbeiten über
zwei Dateiströme statt über eine komplette Bahnliste; eine temporäre Datei
wird nur bei erfolgreichem Schnitt übernommen. Bei unbekannten Makros, Bögen
ohne bekannte Auflösung, nicht unterstützten Retracts oder Größenlimits bleibt
die ursprüngliche COIN-Datei mit einem erklärenden Ergebnisvermerk erhalten.
Die Quell-Datei wird nicht geändert.

Tests vergleichen echte erzeugte Range-Ausgaben mit und ohne COIN und prüfen
Wand- und Stützrollen, verringerte Infill-Menge, unveränderte Quelle, Abbruch
ohne Teilergebnis und Z-Hop-Varianten. Ein Beispiel mit 150 Schichten und
3,4 MB Ausgabe benötigte in der Sandbox rund 5 Sekunden und 61 MB Prozess-
Peak; diese Messung ist kein Raspberry-Pi-Leistungstest. Der rechteckige
Ausschnitt folgt noch nicht der tatsächlichen 3D-Kontur, ein mehrschichtiger
gekrümmter Oberseitenschlitz fehlt und die zusammenhängende Münzpassage wird
noch nicht automatisch ermittelt.
