# Bricks 26.53 – geprüfter Implementierungsstand, kein vollständiger Bricks-Abschluss

Bedienung, Grenzen und manuelles Laden: `../BRICKS-STUETZEN-FARBEN-26.53.md`.
U46-01 bleibt **teilweise/offen**. Keine Freigabe vollständiger Botanicals-Sätze,
keine Hardwareabnahme und kein Drucker-Test-Go. Keine externen Slicer oder
Modellexporte als Ersatz für die verlangte G-Code-Erzeugung.

## Umsetzung

- Zuschaltbare senkrechte PLA-Stützen vom Modell, zusätzlich zum bisherigen
  Bettpfad. Echte obere/untere Luftschichten, tatsächlich extrudierter
  Quelluntergrund, XY-Abstand zu aktuellen/benachbarten Quellschichten,
  seitlicher Luftzugang, Abbruch und gemeinsame Arbeits-/Bewegungsbudgets.
  Eingeschlossene Hohlräume bleiben gesperrt. Seitlicher 2-D-Zugang ist kein
  physischer Entnehmbarkeitsnachweis. Kein Repair fehlender Quellflächen.
- Feste Original-Flächenfarben und unterstützte PLANAR-PNGs als echte
  aufgetrennte, farbzugeordnete Wand-/Füllbahnen. Exakte Quell-RGB-Palette,
  begrenzte Oberflächenhaut-Abtastung, **nicht pixelgenau**. Jede dekorierte
  Quellfläche braucht Kontakt zur tatsächlich zugeordneten Farbextrusion.
  Kein Raten ähnlicher Filamente, Werkzeuge oder automatisch geladener Farben.
- Gleichfarbige Abschnitte innerhalb gleicher Schicht/Bahnart gesammelt;
  Wand-vor-Kern und vorhandene vorige Schichtanker bleiben erhalten.
- Neue Makros benutzen normale PAUSE mit bestehendem Park-/Rückkehrweg,
  tatsächlich nachgeschalteter Pausenprüfung und bewusstem manuellem
  Laden/Priming/RESUME. Keine automatischen Entlade-/Purge-Bewegungen, kein
  M600 und kein zusätzliches Bewegungsprofil. Andere Pausengründe dürfen den
  Bricks-Postpause-Helfer nicht zum Zurücksetzen des Park-Retracts benutzen.
- Erst nach unabhängigem Rücklesen der tatsächlichen Farbwechsel mit
  Schicht/Objekt/Farbcode und Folgeextrusion wird der Auftrag freigegeben.
- Alpha-Backing-abhängige PNG-Ableitung von Original-Quellrevision getrennt;
  anderer Grundfarbauftrag ist keine Quellenänderung, andere Original-PNG schon.
- Echter Quellenfehler behoben: LDConfig.ldr benutzt variable Leerzeichen/
  Tabs zwischen CODE/VALUE/ALPHA. Parser akzeptiert diese Trennung, ohne
  unbekannte Farb-IDs zu erfinden oder sie auf eine ähnliche Farbe umzudeuten.
- FIFO, eingefrorener Request, Zweifachbestätigung, Mengen/BOM, STOP und
  atomare Gesamtausgabe erhalten. Standardmodi weiterhin OFF. Kein Druckstart.

## Ausgeführte Offline-Prüfungen

- **25/25 neue Tests**, zusätzlich unter **Shapely 1.8.5.post1** erfolgreich.
  Synthetische Referenzkörper sind ausdrücklich Testkörper, keine Original-
  oder Botanicals-Ersatzteile. Beide Interfaces unabhängig im ausgegebenen
  G-Code geprüft; Modelluntergrund muss aus tatsächlich gedruckten Beads
  bestehen. Echte Farborte aus PNG und festen Flächen, Volumenerhaltung,
  Quellimmutabilität, Alpha über zwei Grundfarben, Paletten-/Swap-/Sample-
  Budgets, STOP mitten in der Abtastung, sichere Makros und Planmanipulation.
- Frühere direkte Bricks-Suiten **21/21 (.49), 14/14 (.50), 13/13 (.51),
  21/21 (.52)** weiterhin erfolgreich. .51/.52 zusätzlich mit Shapely 1.8.
- **32 finale serielle Prüfläufe**, alle Returncodes 0 (`test-results.json`).
  Vollständige Review-Batterie PASS. Makros **2078/2078**, Generator-/Host-/Web-
  Sweep **481/481**. Keine Produktquelländerung parallel zum finalen Review.
- **28/28 PDF-Builder**, alle 28 PDFs mit aktuellem Versionsstempel lesbar.
  BRICKS.pdf enthält neue Bedienung und ausdrücklich offene Gesamtarbeit.
- Beide Legacy-Engines bytegleich und gegenüber .52 nur Release-Stempel
  geändert. R81 **23/23** vor und nach absichtlichem Stamp-Re-Freeze.
- LCD/Web/embedded: **2618 Sektionen**, SHA-Präfix `160a2da42a9fa3f0`.
  Makroindex **448** Einträge: 287 öffentliche + 130 interne Makros, 31 Hooks.
- **52 ältere ZIPs und 11 WAVs unverändert**, siehe Erhaltungsnachweis.

## Echte dekorierte Originalquellen → echte Farbextrusion

`original-color-proof.json`: zwei Exemplare von **3068bp04** und zwei von
**3068bp05**, insgesamt **4/4** Kopien auf einer Platte. Ausdrücklich kein
Originalsatz-Inventar und keine Behauptung, dass die gewählte Grundfarbe 4
für diese Dekorteile eine offiziell angebotene Satzkombination darstellt.

Historischer LDraw-Mirror `gkjohnson/ldraw-parts-library`, Revision
`1f24cac1821b9a86a5a84cd3a40291aad24679b3`; Quellen-URLs, rekursive Hashes,
Palettenhash und vollständige Plan-/Mengenprovenienz im Proof. Explizite starre
Lage Z_NEG, PLA, Düse 0,4 mm, Schicht 0,2 mm, MODEL/MANUAL. Keine Live-
Rebrickable-Zuordnungsabnahme, keine Original-DAT oder G-Code-Dateien im Paket.

Unabhängig aus den ausgegebenen G-Code-Bytes gelesene und in Quellkoordinaten
zurücktransformierte farbige Extrusionen:

- **244** Segmente mit LDConfig-Gelb `RGB_FAC80A`;
- **114** Segmente mit LDConfig-Blau `RGB_1E5AA8`;
- **358** geprüfte Segmentmittelpunkte, **null** außerhalb der passenden
  originalen festen Farbflächen. Dies ist kein pixelgenauer Bead-Farbflächen-
  oder vollständiger Dekorbeweis; Abtastgrenzen bleiben sichtbar dokumentiert.

## Tatsächliche Originalblocker, nicht als Hardwarefrage abgetan

`original-blocked-proofs.json` und `original-geometry-diagnosis.txt` zeigen
weiter abgelehnte Originale: 3039, 3040b, 2450, 3665 sowie 3068bp01. Offene/
orientierungswidrige Schnittkanten oder fehlende horizontale Flächen werden
nicht künstlich geschlossen. 3068bp0a wird wegen nicht vollständig erreichter
Dekorflächen abgelehnt, statt nur die bereits erreichte Farbe als Erfolg zu
werten. Keine stillen monochromen oder unvollständigen Teilsätze veröffentlicht.

Allgemeine Originalgeometrie, weitergehende Support-/Dekorfälle und der
vollständige originalgetreue End-to-End-Nachweis aller geforderten Botanicals-
Sätze bleiben **offene Implementierungs-/Verifikationsarbeit**. Physische
Passung, Entfernbarkeit und Filament-Farbqualität kommen separat hinzu.
