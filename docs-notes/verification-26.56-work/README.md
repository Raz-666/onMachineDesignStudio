# Bricks-Prüfnachweise 26.56 – kein Komplettsatz

Details und Grenzen: `../BRICKS-ARBEITSSTAND-26.56.md`.

- `test-results.json`: elf gezielte Suiten (40, 47–56), jeweils Exit 0.
- `shapely18-test56.txt`, `shapely18-test53.txt`: zusätzlich ältere GEOS-Anbindung.
- Drei `*-1-proof.json`: vollständige Inventarprüfung, alle weiterhin BLOCKED,
  keine Teilsatzveröffentlichung. `set-summary.json` enthält die Kurzfassung.
- `original-selected-proof.json`: nur 4032a aus 40461-1, 9 Exemplare.
- `original-rose-selected-proof.json`: nur 13564/4032a/85861 aus 40460-1,
  6 Exemplare. Jeweils tatsächlicher G-Code und rückgelesene Originalkontur-
  Mittelpunkte, keine physische Abnahme und keine vollständigen Sets.
- Entsprechende `*.py.txt`: ausgeführte Rückleseskripte, Repositorywurzel als
  Arbeitsverzeichnis, Python mit Shapely/Pillow. Lokale Quellverzeichnisse und
  vorliegende Inventarbelege 26.54 erforderlich. Keine Downloads oder API-Keys.
- `SHA256.json`: Hashes der hiesigen Belege, ausgenommen die Hashliste selbst.

Reproduktion der vollständigen Satzprüfung mit dem vorhandenen lokalen Snapshot:

```sh
python3 tools/verify_bricks_sets.py \
  --inventories .cache/inventory54/inventories.csv \
  --colors .cache/inventory54/colors.csv \
  --inventory-parts .cache/inventory54/parts00{1,2,3,4,5,6}.csv \
  --sets 40646-1 40461-1 40460-1 \
  --library .cache/ldraw-current54 \
  --unofficial-library .cache/ldraw-unofficial55 \
  --library-revision 7445329b39b9f28d23e0b4ee8121e9faddddc8fb \
  --output releases/set-proof56-new
```

Ausgabeverzeichnis muss neu sein. Erwarteter Exit 2 bedeutet in diesem Stand
BLOCKED, nicht bestandener Komplettsatz. Dateihashes aller tatsächlich geladenen
Quellen und CSV-Eingaben stehen in den Belegen. Unofficial-Quelle unverändert
wie im 26.55-Receipt dokumentiert. Keine fremden Original-DATs, Rohinventare oder
Zugangsdaten im Paket. Keine Hardwaretests durchgeführt.
