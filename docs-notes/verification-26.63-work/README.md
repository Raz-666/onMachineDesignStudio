# 26.63 Belege – kein fertiges Originalset

Codecommits e518e8e (Gesamtauswahl) und c43936b (konservativer Nahtindex).
Nicht installierbar, kein Druckstart, null vollständige Set-Freigaben.

- `botanicals-scope.json`: alle 61 Snapshot-/erhaltenen Referenzen und ehrlicher
  Zustand pro Eintrag. 42 Inventare noch NICHT vollständig geprüft; 13 fehlen
  als direkte Inventare. Kein Live-Vollständigkeitsbeleg.
- `all-61-inventory-requests.json`: Original-IDs/Farben/Mengen aller 48 direkten
  Inventare aus demselben gepinnten CSV-Snapshot. Kein Nachweis ihrer Druckbarkeit.
- `6614217-1-proof.json`: neuer vollständiger BLOCKED-Lauf, Code e518e8e.
  Die beiden anderen neuen Läufe endeten mit Signal 9, siehe `process-exits.json`
  und `*-incomplete-run.txt`; KEINE fertigen Komplettberichte und kein PASS.
- `new-sets-replay.py.txt`: die drei exakten Neu-Anforderungen reproduzieren;
  erwartet lokale gepinnte CSV/Bibliothek, Ausführung vom Repositorywurzelverzeichnis.
- `index-equivalence.py.txt` / `.json`: 39 tatsächliche Originalteile, Vergleich
  des neuen breiten Kandidatenfilters gegen die ursprüngliche Alle-Paare-Suche.
  Exakte resultierende Dreiecke/Korrekturen/Nahtstreifen, nicht nur Hash-Summen.
- `60474-after-index*`: vorheriges vorzeitiges Nahtbudget beseitigt, danach
  weiter Detail-/Arbeits-/Suchbudgetfehler. NICHT neu zugelassen.
- `run-tests.py.txt`, `test-results.json`, per-Suite-Logs: 299 Tests / 19 Suiten
  Exit 0. Ältere Shapely 1.8 zusätzlich für 56/57/beide 63-Suiten.
- `restore-csv.py.txt`, `csv-git-blobs.jsonl`, `restore-csv.txt`: vollständige
  CSV-Dateien nach vorhandenen Blob-/SHA256-Belegen rekonstruiert, nicht im ZIP.
  Hilfsskript erwartet die JSONL im ursprünglichen `releases/data63-files.json`.
- `restore-pinned-sources*`, `pinned-source-comparison.json`: alle bisherigen
  256 Originalhashes erneut geprüft. Bibliotheksarchive nur ignorierter Cache.
- `environment.json`, `ci-status.json`: Code/Umgebung und Zeitpunktstatus CI.
  Ein dort laufender CI-Lauf ist nicht als bestanden ausgegeben.
- `github-download-26.62.json`: tatsächlich angelegte GitHub-Prerelease mit
  unveränderlichem Link auf die bereits versionierte ZIP im Arbeitsbranch.

Alte drei Komplettnachweise bleiben unverändert in verification-26.62-work;
keine Wiederholung behauptet. Explorationsskripte/CSV-Großdaten und fremde
Bibliotheken nicht in Produktcode integriert. SHA256.json bindet Belege.
