# Bricks 26.60 – acht weitere Originale 49668 als G-Code rückgeprüft

**Entwicklungsstand, kein installierbares Update. Produktversion bleibt 26.54.
Kein vollständiger Originalsatz fertig.** Der Auftrag bleibt der vollständige
originalgetreue direkte G-Code für Narzissen, Tulpen und Rosen – keine
Ersatzgeometrie und keine pauschale Freigabe bisheriger Problemteile.

## Tatsächliche zusätzliche Originalposition

**40460-1 Rosen: 49668 „Plate 1 x 1 with Tooth In-line“, Farbe 4 (rot), Menge 8.**

Alle acht Exemplare dieser Inventarposition wurden wirklich als G-Code erzeugt,
mit Original-ID, Farbe, Menge und gepinnter Originalquelle. Anschließend wurden
die tatsächlichen G-Code-Quellsegmente gegen die **rohen ursprünglichen
Dreiecke** zurückgeprüft, unabhängig vom Produktions-Schnittflächenplaner und
seinen Nahtreparaturen:

- 8 tatsächliche Originalobjekte;
- 10.440 geprüfte Quellsegmente, 16.864 gezählte Stützsegmente;
- **null geprüfte Quellmittelpunkte außerhalb** von positivem Quell-Winding
  beziehungsweise 0,002 mm Abstand zur ursprünglichen Quellkante;
- alle zehn geladenen Quelldatei-Hashes exakt wie im vorherigen Originalbeleg;
- tatsächlicher G-Code-Hash und vollständiger Mengenabgleich im Beleg gebunden.

Das ist eine geometrische Mittelpunkt-Rückprüfung, **kein vollständiger
Volumen-/Festigkeitsnachweis und keine physische Druckabnahme**. Stützsegmente
werden nicht als Originalmaterial gezählt. Der geprüfte Teilauftrag liegt nur
im ignorierten Entwicklungsordner; kein unvollständiges Set wird als fertiger
Rosenauftrag ausgeliefert. Keine Druckdateien im Entwicklungs-ZIP.

## Korrigierte Ursache: ankerlose Füllung trotz tragfähiger Kontur

Der MODEL-Planer prüfte nach dem Aufbau realer Stützen die bereits vorher
gewählte Füllrichtung nur noch einmal. In der vorherigen Quellplanung gab es
zwei Achsrichtungen; wenn beide ohne Stützen scheiterten, blieb eine feste
Füllung für den späteren Stützversuch. Dadurch konnte der fertige Plan
scheitern, obwohl seine Außenwände schon alle Ankerprüfungen bestanden und
innerhalb derselben Fläche eine andere Füllrichtung tragfähig wäre.

Jetzt gilt begrenzt und ausschließlich im MODEL-Stützpfad:

1. Bestehende Füllung zuerst unverändert prüfen und bei Erfolg beibehalten.
2. Scheitert sie, müssen zunächst alle unveränderten Quellwände die reale
   Ankerprüfung bestehen. Eine andere Füllrichtung kann freie Wände nicht heilen.
3. Höchstens acht feste Richtungen (0/90/45/135/30/60/120/150°) im **gleichen
   unveränderten Füllkern** versuchen. Keine Quellrotation, keine Skalierung,
   keine dünnere Düse/Bahn, kein Wegschneiden untragfähiger Einzelbahnen.
4. Alle Füllbahnen erneut zusammen mit den unveränderten Wänden gegen die
   vorherige Quellschicht und den tatsächlich extrudierten Stützkopf prüfen.
   Zwei reale Anker, 45°-Schritt und 15-mm-Brückengrenze bleiben unverändert.
5. Jede Übernahme mit Layer, Winkel und alter/neuer Pfadanzahl unter
   `support.source_hatch_changes` protokollieren; Bahnbudget aktualisieren.

Bei 49668 betrifft dies in Drucklage **Z_NEG genau Layer 10**: Die alte
Füllung mit 16 Pfaden war unverankert. Eine **30°-Füllung mit 26 Pfaden** besteht
die vollständige Ankerprüfung. Die Kontur und der Füllkern bleiben gleich.

## Keine veralteten Auflagen- oder Entnahmenachweise

Eine geänderte Quellfüllung kann selbst Basis einer späteren Modellstütze sein.
Deshalb werden nach jeder übernommenen Fülländerung die tatsächlichen
Quell-Beadflächen aktualisiert und anschließend **sämtliche Stützstarts** gegen
diese endgültigen Flächen erneut geprüft. Frühere Basisbehauptungen reichen
nicht. Modellbasis- und Stützbrückenangaben werden aus diesem abschließenden
Lauf neu erstellt; ein dort scheiternder Kandidat bleibt abgelehnt.

Auch der gegebenenfalls benötigte Gesamt-Abzug nach unten wird erst gegen die
**endgültigen** Quell-Beads geprüft. Kein Entnahmebeleg aus einer inzwischen
ersetzten Füllung. Druckabstände, obere/untere Luftschicht, Bauraum, Budgets und
alle bestehenden Zugänglichkeitsregeln bleiben erhalten. Keine stille
Änderung der erlaubten eindeutigen numerischen Quellnähte bis 0,01 mm.

## Tests und Grenzen

- **15 Suiten (40 und 47–60), insgesamt 251 Tests bestanden.**
- 12 neue Regressionen für reale Diagonalanker, unveränderte Löcher/Konturen,
  freie Wände, unveränderten Erstversuch, begrenzte Suche, Abbruch, Arbeits- und
  Bahnbudgets, Neubeweis endgültiger Stützbasis und endgültigen Entnahmekorridor.
- Suiten 53/58/59/60 zusätzlich unter Shapely 1.8.5.post1 bestanden.
- Die synthetischen Fixtures sind ausdrücklich keine Katalogersatzteile.
- Vorherige Quell-CI 26.59 (Run 47042232085) nachgeprüft erfolgreich; kein
  daraus abgeleiteter CI-Erfolg für die neuen 26.60-Commits.

Die untersuchten 1941/27262/4733 sind damit nicht freigegeben. Die zusätzlichen
Füllrichtungen lösen keine offenen Quellflächen, unzulässigen Nahtkreuzungen,
wirklich zu kleinen Details oder traglosen Außenwände. Vollständige Original-
Sätze und die physische Abnahme bleiben offen. FIFO, Bestätigung, Abbruch,
Lifecycle und kein automatischer Druckstart bleiben unverändert.
Kein Drucker kontaktiert; kein privater API-Schlüssel verwendet oder paketiert.

## Endgültiger vollständiger Inventardurchlauf

| Originalset | Positionen | Exemplare | Gesperrt vorher | Gesperrt jetzt |
|---|---:|---:|---:|---:|
| 40646-1 Narzissen | 16 | 216 | 8 | 8 |
| 40461-1 Tulpen | 19 | 111 | 12 | 12 |
| 40460-1 Rosen | 21 | 120 | 13 | **12** |

Alle **56 Positionen / 447 Exemplare** mit den eingefrorenen Original-IDs,
Mengen und Farben erneut angefordert. Eine zusätzliche Position (49668 rot × 8)
besteht nun die vollständige Bahnplanung; **keine neu gesperrten Positionen**.
Alle **256 unterschiedlichen geladenen Quellhashes ohne Abweichung** zu 26.59.
Alle drei Gesamtaufträge bleiben `BLOCKED`; keine Teil-G-Codes veröffentlicht.
Weiterhin auftretende GEOS-Bufferwarnungen betreffen abgelehnte Kandidaten und
wurden nicht als Druckfreigaben interpretiert.

Der Quellcode ist als `9023406` gesichert und gepusht. Seine CI
(Run 47047566627) war beim Belegabschluss noch in Arbeit; die oben angegebenen
251 Tests sind die tatsächlich erfolgreichen lokalen Läufe.

## Belege und Paket

Alle Prüfbelege und die nachfolgend dokumentierten vollständigen Inventarläufe
liegen unter `docs-notes/verification-26.60-work/`.

`Bricks-26.60-ARBEITSSTAND.zip` ist ein kumulativer **Quell-/Prüfstand seit der
26.54-Basis**, kein Installationspaket. Keine Originalbibliotheken, Caches,
privaten Daten oder Druckdateien. Quellcommit, Paketgröße und SHA256 stehen in
`docs-notes/BRICKS-ARBEITSSTAND-26.60-PAKET.json`.
