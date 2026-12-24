# Vom Nutzer gelieferte STL-Varianten – thall72

- `32607_fixed.stl`: SHA256 `578ded85a15f3794543099ab6e98fa0308d5b7ef283b75fcb4be429581a6b0ef`
- `93061_fixed.stl`: SHA256 `b6f409c1d10d6f01a4b5211d567b0dbb1ae3bd8d365a6a5b560b8b20d409abd1`; Topologie in `docs-notes/verification-26.105/upload-audit.json`.

Die hochgeladenen `.stl.png` enthalten binaeres STL, keine PNG-Bilddaten.
Hier stehen dieselben Bytes mit korrekter Endung; keine Geometrieaenderung.
Dateien sind alternative, vom Nutzer gelieferte Quellen. Sie ersetzen NICHT
heimlich die LDraw-Originale im Katalog und sind keine freigegebenen Druckjobs.
Die Identitaet der Uploadbytes mit einem unabhaengigen Webdownload wird nicht behauptet.

Zuordnung laut Nutzer und passenden Modellseiten von **thall72**:
- https://www.printables.com/model/452260-lego-compatible-32607dat-plate-1-x-1-round-with-3-
- https://www.printables.com/model/982872-lego-compatible-93061dat-arm-skeleton-with-vertica

Beide Modellseiten zeigen **CC0 1.0 / Public Domain**:
https://creativecommons.org/publicdomain/zero/1.0/
Die Lizenzangabe ist fuer diese zwei Modelle geprueft, NICHT pauschal fuer alle
Modelle des Autors. Keine LEGO-Zugehoerigkeit/Passungsgarantie behauptet.

Das ebenfalls gelieferte Minifigur-Archiv liegt nur lokal unter
`uploads_ref/nozzle105/minifig.zip`, NICHT im GPL-Softwarepaket. Dessen Webseite
UND enthaltenes PDF nennen **CC BY-NC-SA 4.0**, Attribution thall72:
https://www.printables.com/model/457913-lego-compatible-classic-minifig-complete
https://creativecommons.org/licenses/by-nc-sa/4.0/
15 STL-Dateien enthalten alternative Varianten (hp/lp, v2), nicht 15 eindeutig
verschiedene Figurteile. Einzeldateihashes/Diagnosen sind im Upload-Audit erhalten.

Diagnose ohne Aenderung/Extraktion/Druck:
`python3 tools/r2_part_uploads.py reference-models/thall72/32607_fixed.stl reference-models/thall72/93061_fixed.stl`
ASCII-STL wird ohne Float32-Konvertierung ausgewertet. Topologie ist KEIN
Selbstschnitt-, Passungs-, Material-, Support- oder Montagebeleg.
