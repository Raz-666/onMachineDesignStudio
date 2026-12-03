# Bricks 26.57 – Implementierungsnachweise, kein fertiger Satz

Details: `../BRICKS-ARBEITSSTAND-26.57.md`.

- `test-results.json` und Einzellogs: zwölf gezielte Suiten 40 und 47–57.
- `shapely18-test57.txt`: zwölf neue Tests zusätzlich mit Shapely 1.8.
- Drei `*-1-proof.json`: ganze Originalinventare einschließlich sämtlicher
  gesperrter Positionen; Status weiterhin BLOCKED, keine Teilsatzveröffentlichung.
- `set-summary.json`: Vergleich mit 26.56, neu bahnfähige und neu gesperrte
  Positionen ausdrücklich benannt.
- `original-round-proof.json`: tatsächlicher G-Code für 3941 × 2, Farbe 4,
  aus Rosen 40460-1; kein vollständiges Set.
- `original-cone-proof.json`: tatsächlicher G-Code für 3942c × 4, Farbe 25,
  aus Narzissen 40646-1; kein vollständiges Set.
- `original-*-proof.py.txt`: ausgeführte Zusatzprüfung. Quellsegment-Mittelpunkte
  aus realem G-Code gegen rohe unveränderte Originaldreiecksschnitte mit eigener
  gerichteter Winding-Auswertung oder Originalkantenabstand höchstens 0,002 mm.
  Kein neuer Mesh-/Konturreparaturalgorithmus in dieser Zusatzprüfung.
- `SHA256.json`: Hashes aller hiesigen Dateien außer der Hashliste selbst.

Für die Rückleseskripte aus der Repositorywurzel Python mit Shapely/Pillow
verwenden; vorhandene lokale Quellverzeichnisse und Inventarbelege 26.54 nötig.
Erzeugte Entwicklungsdateien verbleiben im ausgeschlossenen `releases/actual57/`.
Die Rückleseprüfung ist keine vollständige Volumen-/Bead- oder physische Abnahme.

Reproduktion der vollständigen Prüfung mit dem bereits vorhandenen Snapshot:

```sh
python3 tools/verify_bricks_sets.py \
  --inventories .cache/inventory54/inventories.csv \
  --colors .cache/inventory54/colors.csv \
  --inventory-parts .cache/inventory54/parts00{1,2,3,4,5,6}.csv \
  --sets 40646-1 40461-1 40460-1 \
  --library .cache/ldraw-current54 \
  --unofficial-library .cache/ldraw-unofficial55 \
  --library-revision 7445329b39b9f28d23e0b4ee8121e9faddddc8fb \
  --output releases/set-proof57-new
```

Ein neues Ausgabeverzeichnis wählen. Erwarteter Exit 2 steht für BLOCKED,
nicht für bestandene Komplettsätze. Keine physische Druckfreigabe. Keine
Quell-DATs, Rohinventare oder Zugangsdaten ausgeliefert. Unofficial-Spiegel
wie 26.55/26.56 dokumentiert, keine kanonische Bytegleichheit behauptet.
