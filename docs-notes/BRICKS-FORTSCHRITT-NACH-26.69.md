# Botanicals-Fortschritt nach dem 26.69-Druckpaket

## Original 30093: konkrete Sperre behoben

Micro Orchid **6569161-1** wurde nochmals mit allen **15 Originalpositionen /
39 Exemplaren** geprüft. Die Anzahl gesperrter Positionen ist von **4 auf 3**
gesunken: **24866, 32607 und 93061 bleiben gesperrt**. Es wurde kein Teilsatz
als fertige Orchid veröffentlicht und keine Originalposition ersetzt.

Bei **30093, Originalfarbe 288, Menge 1**, scheiterte die Stützplanung vorher
an der nativen Vereinigung zweier tatsächlich vollständig disjunkter Polygone.
Die erste Fläche hatte 1.098 Koordinaten (darunter ein Loch mit 1.073 Knoten),
die zweite 2.105. Ihre Hüllrechtecke überlappten, aber die vollständigen
Geometrien einschließlich aller Grenzen waren disjunkt. Das bisherige native
Paarprodukt betrug 2.311.290 bei unveränderter Grenze 2.000.000.

Nur bei einem sonst abgewiesenen Polygon-Union-Aufruf darf nun ein exaktes
vorbereitetes Disjunktheitsprädikat beide vollständigen Geometrien prüfen.
Ist es erfolgreich, werden die unveränderten Einzelpolygone direkt als
MultiPolygon zusammengesetzt. Keine Schnittanordnung nötig, kein Ring wird
geteilt, geglättet, gerundet, gefüllt oder entfernt. Randberührungen und
Überlappungen bleiben im normalen nativen Pfad mit dessen bisherigen Grenzen.

Der reale fehlgeschlagene Eingabefall wurde separat nachgespielt: Ergebnis als
abgeschlossene Punktmenge gleich der direkten GEOS-Union und **jede einzelne
Polygon-WKB unverändert**. Der Wiedergabelauf benötigt 6.406 erfasste
Arbeitseinheiten statt einer unnötigen nativen Anordnung. Die Gesamtplanung
für 30093 nutzt 5 solche getrennten Vereinigungen, 25.951.193 erfasste
Arbeitseinheiten und 65.379 gespeicherte Koordinaten. Die bisherigen Grenzen
50.000.000 Gesamtarbeit / 250.000 gespeicherte Koordinaten bleiben bestehen.

## Tatsächlicher G-Code und unabhängige Schlussprüfung

30093 wurde separat als echter G-Code aus dem Originalinventar erzeugt:
**19.384 vollständige Bauteilmittellinien / 224 Referenzfelder / 0 außerhalb**,
keine Abstandstoleranz. 20.770 Stützsegmente und 1.810 Brimsegmente wurden
zusätzlich gelesen, nicht als Originalmaterial bezeichnet. Quelldateihashes,
Originalnummer/Farbe/Menge und die tatsächliche G-Code-Prüfsumme sind im
Beleg enthalten. Der Quellreferenzpfad und seine Nahtprüfung wurden nicht
verändert. Kontrollprofil für diesen Nachweis: PLA, 0,3-mm-Düse, angeforderte
0,2-mm-Schichten, Modellstützen; kein Druckerzugriff oder Autostart.

Dieser Einzelnachweis ist ausdrücklich **kein neues fertiges Set und keine
physische Druck-, Passungs-, Stützenentfernungs- oder Montageabnahme**. Der
vollständige neue Orchid-Versuch gibt bei den drei verbleibenden Fehlern
weiterhin keinerlei Teil-G-Code aus. Das bereits gelieferte vollständige
Micro-Peace-Lily-Paket bleibt unverändert und benötigt die physisch montierte,
eingerichtete 0,3-mm-Düse. Die Nutzer-Sonderfreigabe für 53451 wurde auf kein
Orchid-Teil übertragen.

## CI-Fehler des Review-Packers behoben

Die erste CI für PR64 war fehlgeschlagen. Der komplette Host-Vertragsschritt
wurde lokal mit allen 42 Skripten nachgestellt: Nur `test_review_bundle.py`
scheiterte daran, dass der neue Druck-ZIP-Liefergegenstand nochmals in das
Quellcode-Review-Archiv aufgenommen wurde. Der Packer schloss zuvor nur
UPDATE-ZIPs im Wurzelverzeichnis aus. Nun bleiben **alle rootseitigen ZIP-
Lieferarchive** aus diesem Quellarchiv heraus; Quellcode, Prüfsummen und
verschachtelte Testfixtures bleiben enthalten. Die feste Review-Grenze von
128 MiB wurde nicht erhöht. Drei Packer-Tests inklusive Reproduzierbarkeit,
Manipulationsnachweis und neuer Dateiauswahl-Regression sind bestanden.

Das unveränderliche .69-UPDATE-ZIP bleibt auf den ursprünglichen Quell-Freeze
`bce9a47` gebunden. Die nachträgliche Packer-Korrektur `bc98ed2` ist darin nicht
enthalten. Ein späterer main-Neubau mit dieser Korrektur darf deshalb NICHT
als bytegleich zum alten Archiv bezeichnet werden. Kein Überschreiben der
alten ZIPs, kein Arbeitsbereich-Reset und kein neues Checkpoint-ZIP als Ersatz
für die weiter offene Originalarbeit.

## Tests und offene Ursachen

13 neue Disjunktheitsfälle mit aktuellem Shapely und Shapely 1.8 bestanden;
vorhandene Budget-/Komponenten-/Lochtests (9/13/15 Fälle) ebenfalls bestanden.
26 abschließende betroffene Suiten einschließlich Referenz-Audit und
Review-Packer erfolgreich. Neue Tests sind in der CI eingetragen. Ein
laufender CI-Nachlauf ist nicht bereits eine grüne finale CI.

Die verbleibenden Teile haben offene/mehrdeutige Quellschnitt-Enden,
Quellereignis-/Flächendifferenzen beziehungsweise eine verbotene neue
Kantenkreuzung. Zusätzliche explizite Y-Drucklagen von 30093 waren vor der
Union-Korrektur ebenfalls gesperrt; sie wurden nicht als Erfolg umgedeutet.
Eine rein lokale Probe, numerische Nähte mit exakten internen Kontakten zu
kombinieren, lieferte für die anderen Teile noch keinen belastbaren Erfolg
(unter anderem GEOS-Fehler/weiter offene Enden). **Nicht in Produktion übernommen.**
Keine fehlende Fläche ergänzt und kein Kreuzungswächter abgeschaltet.

Nachweise: `docs-notes/verification-26.69-followup/`. Alle übrigen Botanicals
und offenen System-/Kalibrierungsaufgaben bleiben Teil des Gesamtauftrags.
