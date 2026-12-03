# Verifikation 26.60 – zusätzliche echte Originalposition, keine Komplettfreigabe

## Tatsächlicher G-Code, kein Ersatzkörper

`original-49668-proof.py.txt` erzeugt die Original-Inventarposition **49668,
Farbe 4 (rot), Anzahl 8** aus dem eingefrorenen Rosen-Inventar 40460-1 mit
unveränderter gepinnter Originalquelle. Der Rückprüfer liest die tatsächlichen
G-Code-Extrusionen, wendet die Manifest-Transformation rückwärts an und schneidet
**rohe ursprüngliche Dreiecke**, ohne Nahtreparatur und ohne den Produktions-
Schnittflächenplaner. Jeder Quellsegment-Mittelpunkt braucht positiven gerichteten
Winding oder höchstens 0,002 mm Abstand zu einer rohen Quellkante.

Ergebnis: 8 echte Objekte, 10.440 Quell- und 16.864 Stützsegmente, **null getestete
Quellmittelpunkte außerhalb** der Toleranz. Das ist KEIN durchgehender Volumen-/
Festigkeits-/Hardwarebeweis; Stützsegmente werden gezählt, nicht als Original-
Quellmaterial missverstanden. G-Code-/Instanzhashes sind im Beleg gebunden.
Druckdateien liegen nur im ignorierten `releases/actual60/`, nicht im ZIP und
nicht als vollständiger Rosenauftrag veröffentlicht. Kein automatischer Druckstart.

Die tatsächliche Korrektur betrifft Layer 10 in Z_NEG: 30°-Füllung statt der
unverankerten alten 16 Füllpfade, nun 26 vollständig ankergeprüfte Füllpfade.
Konturen, Quellflächen, Nozzle, Schichthöhe und Abstände bleiben unverändert.

## Tests und vollständige Aufträge

- `run-tests.py.txt`, `test-results.json`, `test_release*.txt`: vollständige
  lokale Suiten 40 und 47–60, Exitcodes je Suite; 12 neue Regressionen.
- `shapely18-test*.txt`: zusätzliche Shapely-1.8.5.post1-Gegenproben 53/58/59/60.
- `complete-set-replay.py.txt`: alle ursprünglichen Positionen/Mengen/Farben
  erneut als atomarer direkter G-Code-Auftrag, keine neue Live-Inventarabfrage.
- `*-proof.json`, `set-summary.json`: endgültige Gesamtauftragsergebnisse,
  nicht erfolgreiche Komplettdrucke. Bei Fehlern keine Teil-G-Code-Publikation.
- `source-comparison.json`: Hashbindung aller geladenen Originalquellen gegen
  die bisherigen Prüfbelege. Keine Rohbibliotheken im Repository/Paket.
- `environment.json`, `SHA256.json`: Umgebung und Inhaltshashes der Belege.

Die synthetischen Unittest-Fixtures sind explizit KEINE Katalogersatzteile.
Sie prüfen u.a. zwei gescheiterte Achsen bei gültiger 45°-Füllung, unveränderte
Löcher/Konturen, sofortige Ablehnung freier Wände, feste Suchgrenze/Abbruch,
aktualisierte Bahnbudgets, Neubeweis sämtlicher Stützstarts gegen endgültige
Quell-Beads sowie Gesamt-Abzug gegen die endgültigen Quell-Beads.
