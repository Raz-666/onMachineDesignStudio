# Gesicherter alter Workspace vor 26.47

Beim Fortsetzen lag ein alter 26.30-Worktree vor. Vor dem sicheren
Fast-Forward auf den gemergten 26.46-Stand wurden alle 71 abweichenden Dateien
unverändert archiviert und zusätzlich gestasht. **Stash nicht blind anwenden.**

`unique-workspace-before.tar.gz` enthält die 56 noch abweichenden Originaldateien;
15 weitere waren im wiederhergestellten Repo bereits bytegleich erhalten.
`manifest.json` enthält alle SHA256, Pfade, Basis-/Merge-/Stash-Hashes. Die
ursprüngliche vollständige 137-MB-Sicherung liegt zusätzlich im ignorierten
`releases/recovery-26.47/`; das kompakte Archiv hier ist dauerhaft versioniert.

Nur bei konkretem Bedarf einzeln in ein separates Prüfverzeichnis entpacken,
Hashes mit Manifest vergleichen und fachlich gegen den aktuellen Code prüfen.
Nicht über aktuelle Dateien entpacken. Kein Reset/Force-Push und keine
Rückstufung des Produktstands auf die archivierte Version.
