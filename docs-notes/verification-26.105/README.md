# .105: gezielte Codequalifikation, keine neue Botanicals-Gesamtfreigabe

Implementierung/Abhaengigkeitstabelle: `../PARTS-NOZZLE-DISPLAY-26.105.md`.

- `changed-path-summary.json`, `*-targeted-results.json`: acht betroffene
  Programme/147 Methoden je Shapely-Umgebung, einschliesslich16 neuer Methoden.
  Vollstaendige Logs verlustfrei .xz, Rohlog-Hashes in den Ergebnislisten.
- `upload-audit.json`: alle drei echten Uploads, Einzeldatei-SHA256, STL-
  Topologie und ZIP-CRC. Keine Selbstschnitt-/Passungs-/Montagefreigabe.
- `upload-plan-probe.jsonl`: echte begrenzte AUTO-Planerversuche der zwei
  gelieferten STL bei0.2/0.12/PLA/MODEL, beide noch BLOCKED. Nicht als neuer
  ganzer Orchid-Lauf oder als Beweis fuer unbrauchbare STL ausgeben.
- `botanicals-dependencies.json`:61 Katalogeintraege/48 Inventare;20 enthalten
  einen der beiden exakten IDs. Fuer13 fehlende Inventare unbekannt.
- `printables-provenance.json`: konkrete Seiten/Lizenzen. Einzel-STL CC0,
  Minifig CC-BY-NC-SA separat lokal, keine Bibliotheks-/Lizenzpauschalisierung.
- `golden-stamp-proof.json`:23 alte Fixture-Bytes mit altem Stempel identisch,
  nur Blocks-Host-/Kettenduese und Release-Stempel in den zwei Legacy-Engines neu.
- `pdf-stamps.json`: alle28 neu erzeugten PDFs tatsaechlich gelesen/gehasht.
- `lossless-evidence.json`: historische .45-task-source-index.json verlustfrei
  nach .json.xz, Originalbytes/Gitvergleich/SHA dokumentiert. Zum Lesen
  `json.loads(lzma.decompress(path.read_bytes()))`. Alte Hashledger unveraendert.

Nicht die603x2-Kalibrierungsbatterie und alle acht Workflowbloecke lokal erneut
laufen lassen, wenn nur diese Pfade betroffen sind. Die normale volle GitHub-
CI laeuft unveraendert und muss separat bewertet werden. Gezielte lokale Tests
sind kein Ersatz fuer behauptete CI-/Hardware-/Gesamtabnahme. Keine Budget-,
Toleranz-, Quellen- oder historischen ZIP-Ausschluesse zum Gruenfaerben.
