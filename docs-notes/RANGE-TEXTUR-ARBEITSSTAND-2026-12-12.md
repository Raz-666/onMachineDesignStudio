# Arbeitsstand: Range-Öffnungen und Textur

Noch nicht in Druckpfad oder Display integriert: `tools/r2_range_openings.py`
enthält nur erste geometrische Funktionen und Offline-Tests. Der letzte
installierbare Stand bleibt .95. Neue Dateien sind kein fertig benutzbares
Range-Werkzeug; kein installierbares .96 erzeugen, bevor Integration, Tests und
Handbücher vollständig sind.

## Range

Gewünscht: separat für Boden und Deckel AUS/RUND/NECK/COIN, Durchmesser als
freie Öffnung und für N-Eck Durchmesser des einbeschriebenen Kreises, wählbare
Eckzahl. COIN nicht in der Größe verstellbar. Zwei-Euro-Nennmaß laut EZB:
25,75 mm Durchmesser und 2,20 mm Dicke; mit 1 mm je Seite ergibt das die
nominal rechteckige Öffnung 27,75 × 4,20 mm. Quelle:
https://www.ecb.europa.eu/euro/coins/common/html/index.en.html
Hinweis für die Weiterarbeit: Einige kleinere Euro-Münzen sind dicker (z. B.
50 Cent 2,38 mm), deshalb deckt die exakt auf 2 Euro ausgelegte Schlitzbreite
nicht automatisch die gleiche 1-mm-Randzugabe für alle anderen Münzen ab.

Im bestehenden Pfad setzt `_spiral_ring` bereits eine halbe Linienbreite auf
seinen inneren Radius. Aber polygonale Sehnen liegen innen gegenüber dem
Radius, und die erste Deckelschicht nutzt eine nicht kompensierte Ringbahn und
Brückenspitzen innerhalb des Radius. Dazu kommen bestehendes Clamping und
mögliche Begrenzungen durch den darunterliegenden Körper. Umsetzung muss
Bead-Halbreite und Kontur bei jedem Layer und jeder Fülllinie beachten; eine
unpassende Form darf nicht unbemerkt verkleinert werden. Messbare geplante
Öffnung ist keine Garantie für reale gedruckte Toleranz. Boden-/Deckellöcher
allein erzeugen keinen Durchgang durch beliebiges dazwischenliegendes Modell.

Offen: echte Integration in Range-Generator, geometrische Prüfung der Umgebung
und überdeckender Körper, Durchgängigkeit und Warnungen, Kreis-/Polygon-/Coin-
Ring und Hatch/Brücken, Persistenz, direkter und Queuepfad, Makro, Display,
Toolchain, Menüexport, Nutzerhandbuch mit Bildern und Regressionen.

## CNC Kitchen und Textur

BumpMesh-Repository https://github.com/CNCKitchen/stlTexturizer, geprüfter
Stand `fd50bdc466fddccbd2f64f92783e5634a6d0c990`, ist ein Mesh-basiertes
Werkzeug mit Triplanar-, Box-, Zylinder- und Planarprojektion; dessen Top-/
Seitenübergänge lassen sich nicht unbesehen auf bereits geslicten G-Code
übertragen. README nennt AGPLv3 sowie gesonderte Quellenangaben für einzelne
Textures (Hero Patterns CC BY 4.0, ambientCG/Poly Haven CC0, Filter Forge).
Keine Bilder oder Code wurden bisher übernommen. Für Übernahme muss jede
konkrete Textur samt Lizenz/Attribution einzeln geklärt und technisch in die
Drucker-Bibliothek eingebunden werden.

Offen: opt-in echte Deckelflächen-Texturierung, durchgängige Mappingstrategie
mit Randkontinuität und sicherer G-Code-Geometrie, Ressourcen, Queue/Toolchain/
Display; sorgfältige sichtbare Deduplizierung ungeeigneter oder repetitiver
Presets inklusive Kompatibilität gespeicherter Favoriten, sinnvolle zusätzliche
organisch-plastische Muster, neu gerenderte Anleitung. Kein Anspruch auf
nahtlose Allflächenlösung allein aus den vorhandenen Seitenwandkoordinaten.

## Neue Anforderung: Scale X/Y

Zusätzlich zum bisherigen Middle-Punkt sind Punkt 2, 3 und 4 gewünscht, jeder
mit Höhe, X/Y und individueller linearer bzw. weicher Kurve. Bearbeitung im
laufenden Arbeitsstand: Profilinterpolation, optionaler Queue-/Display- und
Toolchain-Pfad sind implementiert und erste Queue-/Kettentests bestanden;
vollständige Abnahme, weitere Regressionen und Release stehen noch aus. Das erledigt weder Range-Löcher noch Deckentextur oder Presetauswahl.

Die neue Bezier-Option ist ein kubischer Smoothstep ohne frei einstellbare
Tangenten; jeder Punkt bestimmt den eingehenden Abschnitt, „Oben“ den letzten.
Die gezielten Geometrie-/Integrationsproben und die separaten
Toolchain- und Handbuchtests sind kein Nachweis aller möglichen Dateien oder
Maschinenzustände. Die 2-Euro-Auslegung sagt keine Passung für dickere
kleinere Münzen mit je 1 mm Spiel zu.

## Ergänzung: lokaler Integrationsstand

Range-Öffnungen für Boden und Deckel sind durch Engine, Queue, Makro, LCD und Toolchain verbunden. ROUND/POLYGON mit Größe 0 sind aus; COIN ist ein fester 27,75 × 4,20-mm-Schlitz und bleibt bei Größe 0 aktiv. Formfolgende kurze gerade Stützbahnen ersetzen kein vollständiges Brückennetz. Gezielte Geometrie- und Übergabetests laufen, jedoch sind vollständige Pfad-/Druckbarkeitsprüfungen und Releaseprüfung noch offen.

Die normale Texturvorlagenliste wurde auf 102 kuratierte Einträge reduziert; Mustercodes und die gesonderte Nahtbibliothek bleiben erhalten. TEXTURING.pdf wurde neu gerendert. Echte optionale Oberflächentexturierung und nahtloses Flächenmapping sind noch nicht implementiert; die Texturvielfalt und der Quellen-Einzelabgleich bleiben offen. Dieser Stand ist ein Arbeitsstand, kein installierbares Update.

## Ergänzung: Range-Nacharbeit und Nahttextur

AUS ist jetzt eine eigene Auswahl, ohne alte gespeicherte Durchmesser löschen zu müssen. Für den ersten Deckel werden Füllungssegmente von äußeren Begrenzungen bis an die kompensierte Öffnung gerade gedruckt, beim Coin senkrecht zur langen Schlitzseite. Eine sichere Verankerung hängt von der tatsächlichen darunterliegenden Geometrie und der Spannweite ab. Verbindungsbahnen berücksichtigen den Öffnungsfreiraum einschließlich halber Strangbreite; interne Fehlstellen in Outline-Masken werden ebenfalls auf Platz geprüft.

Die fünf Nahtmuster verwenden bei erkannten Wand-Loops deren Anfang als Umfangsphase statt eines periodischen Höhenbands; bei nicht erkannten/offenen Loops bleibt die Winkelfallback-Grenze. Die LCD-Musterbeschreibungen wurden ausgerichtet, die gesonderten Nahtvorlagen in TEXTURING.pdf mitgerendert. Oberflächen-Mapping und die übrigen zuvor genannten Gesamtaufgaben sind weiterhin offen.

## Ergänzung: Kontinuität, Range und Scale

Mehrere zuvor an Umfangs- oder Höhenwicklungen springende prozedurale Texturfelder wurden geglättet, darunter Korb, Schuppen, Laminat, Carbon, Mosaik und Naht-Reißverschluss. Für fünf verschiedene Periodenkombinationen wurden einseitige Randwerte geprüft; das ist kein allgemeiner Beweis für alle Parameter oder physische Druckbarkeit. Das PDF wurde mit den aktiven Funktionen neu gerendert.

Range druckt kurze Polygonkanten wieder statt sie wegen einer 0,05-mm-Schwelle zu verlieren; Schlitz-Reisewege verwenden das tatsächliche Polygon statt seines großen Umkreises. Die erzeugten Floor- und Cap-Pfade wurden für drei Öffnungsformen einschließlich Strangbreite geprüft.

Scale reicht die getrennte Schlusskurve nun auch ohne Zusatzpunkte durch Queue und Toolchain an die tatsächlich erzeugte Bahn weiter. Alte Einstellungen ohne diese Auswahl behalten die bisherigen Kurven. Oberseiten-Texturierung und flächenübergreifendes Mapping bleiben offen.

## Experimentelle Oberseitenprägung

BUMPS kann optional erkannte Top-Surface-Bahnen in tatsächliche XYZ/E-Teilstrecken mit maximal 0,12 mm Relief wandeln. Wand und Oberseite teilen ein räumliches Feld; LCD, Queue-Snapshot und Toolchain reichen die Option weiter. FUZZY, DISPLACE, MAP, Nahtmuster, Tilt und Blur sind in Kombination gesperrt. Höhere Folgeextrusion und kombinierte XYZ-Reisen nach Relief werden konservativ abgewiesen. Die Maßnahme ersetzt keine allgemeine Kollisionserkennung, insbesondere nicht gegen Nachbarobjekte oder bei Firmware-Retract; keine Hardwarefreigabe. Fehlende oder nicht unterstützte Top-Tags führen zu einem Fehler ohne Ausgabe. Weitere Tests, Handbuch- und Release-Gesamtabnahme sowie der Quellen-Einzelabgleich sind offen. Dieser Stand ist kein installierbares Release.

Die Z-Position nach explizitem Quellen-Z-Hop bleibt nun für die nächste Reise als tatsächliche Düsenposition verfolgt: ein zu kleiner Hop wird vor XY-Reisen angehoben. Das ist keine vollständige Kollisionsprüfung. Ein Oberseitenauftrag ohne erkannte Extrusion veröffentlicht keine irreführende Ergebnisdatei. Automatisches oder gekreuztes Ironing wird nicht hinzugefügt.

## Korrektur: COIN ist keine fertige Spardosenfunktion

Die ältere Aussage zur unabhängigen COIN-Öffnung beschrieb lediglich einen
Schlitz in generiertem Boden/Deckel, nicht den nun ausdrücklich geforderten
hohlen, verbundenen Münzraum oder eine 3D-Platzierung. Um keine falsch
funktionsfähige Spardose auszugeben, wird COIN bis zur Implementierung dieser
Nachweise abgelehnt. ROUND/POLYGON bleiben verfügbar. Einzelheiten:
[RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md](RANGE-SPARDOSE-ANFORDERUNG-2026-12-12.md).
