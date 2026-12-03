# Verifikation 26.59 – keine vollständigen Sätze freigegeben

- `run-tests.py.txt`, `test-results.json`, `test_release*.txt`: tatsächlich
  ausgeführte 14 Suiten (40, 47–59), alle Exit 0, inklusive 14 neuer Gegenproben.
- `shapely18-test{53,58,59}.txt`: zusätzliche Durchläufe mit Shapely 1.8.5.post1.
- `complete-set-replay.py.txt`: vollständiger direkter G-Code-Auftrag mit allen
  Positionen/Mengen/Farben der bereits eingefrorenen 26.58-Inventare; keine neue
  Live-Inventarabfrage. Gepinnte Originalbibliotheken unverändert. Jeder geladene
  Quellhash muss exakt dem bisherigen Prüfbeleg entsprechen.
- `*-proof.json`: Ergebnisse dieses erneuten Durchlaufs, nicht erfolgreiche
  Komplettdrucke. Atomare Aufträge veröffentlichen bei einem Fehler keine
  Teil-G-Codes. Keine Druckerkommunikation/kein Autostart.
- `test_release{38,41,42,43}*.txt`: 75 zusätzliche Quell-/FIFO-/Lifecycle-Tests
  mit vollständigem OK-Abschluss. Die erste Shellhülle erreichte ihr 30-s-Limit;
  Suite 43 lief weiter und schloss nach 20 Tests mit OK ab. Kein Wiederholungsstart.
- `shell-syntax.txt`: Setup-/Update-Shellsyntax separat erfolgreich geprüft.
- `remaining-originals.json`: 26 verbleibende Original-IDs mit ihren Set-/Farb-/
  Mengenbezügen und endgültigen Lagenursachen, keine Ersatzteile.
- `source-comparison.json`, `set-summary.json`: 256 Originalhashes ohne Abweichung,
  keine neuen Sperren oder Zulassungen; 21 numerische Fehlerstellen.
- `ci59-code.json`: Status-Snapshot der neuen Quell-CI, bei Ablage noch laufend;
  nicht als bestandene CI ausgegeben.
- `build-checkpoint.py.txt`: ZIP-Bau aus dem committed kumulativen Quellstand
  samt eigenständiger CRC-/Inhaltshash-Prüfung, keine Versionsanhebung.
- `environment.json`, `SHA256.json`: Umgebung und Hashbindung der Belegdateien.

Neue `geometry_evidence`-Felder in abgelehnten Drucklagen enthalten ausschließlich
numerische Geometriezusammenfassungen (maximal 8 Komponenten, vollständige
Komponentenanzahl/Gesamtfläche). Koordinaten sind nach der jeweiligen starren
Ausrichtung, vor Bettplatzierung, in mm. `source_cap` bezeichnet den wirklich
nicht von Quellflächen abgedeckten Rest; `line_width` die vollständig im Offset
verschwindenden Komponenten; `offset_topology` die betroffene gesamte Schnittfläche.
Die Werte erklären die Ablehnung, beweisen keine Material-/Volumen- oder
Hardwareabnahme und erlauben keine Flächenkorrektur.

`exploratory/` dokumentiert verworfene Versuche dieses Schritts. Sie wurden NICHT
als Produktänderungen übernommen; insbesondere keine beliebige Kantenprojektion,
Nahtflächen-Verdopplung, dünnere Bahnbreite oder größere Stützköpfe.
