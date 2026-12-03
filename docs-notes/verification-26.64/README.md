# 26.64 Nachweise – vollständiges Paket, keine Set-Fertigmeldung

- 32 serielle Test-/Gate-Logs mit Exit 0 in test-results.json; 330 unittest-Fälle,
  2078 Makrofälle, 23 Goldenfälle, 82 Audit-Dateien. Spelllint zuerst ohne
  Wörterbuch fehlgeschlagen; dann pyspellchecker installiert und deutsche
  LCD-Wörter/Fachbegriffe explizit geprüft. Hier steht der bestandene Nachlauf.
- golden-before-version-bump.txt + golden-intentional-stamp-update.txt:
  reproduzierte alte Werte, dann bewusste Version-Neufrierung.
- pdf-builders.json / pdf-inspection.json: alle 28 neu gebaut und Version
  aus jedem PDF extrahiert, kein alter Hauptstempel.
- Sechs vollständige Inventarberichte BLOCKED, Originalnummern/Farben/Mengen
  beibehalten. Keiner bedeutet Set-PASS. replay-inventories.py.txt beschreibt
  die unveränderten Eingaben; andere Zielordner verwenden, niemals überschreiben.
- botanicals-scope.json aktualisiert alle 61 Zustände auf den letzten
  abgeschlossenen Beleg; alte NOT_VERIFIED nicht zu PASS umgedeutet.
- previous-inventory-comparison.json: alte drei Inventare unverändert gesperrt.
- 63965-final-proof.json: starre AUTO-Lagensuche, gebremste komplexe Kandidaten,
  Y_POS-PASS und gemessenes Spitzen-RSS. Keine G-Code-/Montage-/Druckfreigabe.
- pinned-source-comparison.json: alle 256 bisherigen Quellen identisch.
- shapely18/: vier zusätzliche unveränderte Suiten unter Shapely 1.8.5.
- Umgebung und Belegprüfsummen separat. Kein laufendes CI als grün behauptet.
