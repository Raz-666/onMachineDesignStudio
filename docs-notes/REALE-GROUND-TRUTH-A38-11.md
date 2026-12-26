# A38-11: Ground-Truth-Prüfung auf echten Slicer-Dateien

Wahrheit: die `;TYPE:`-Tags des Slicers in `testfixtures/*.gcode.gz`.
Werkzeug: `tools/r2_real_ground_truth.py`. Ergebnisse: `REALE-GROUND-TRUTH-A38-11.json`.

Grenzen: ein Slicer-Stil, wenige Dateien, keine Aussage über Druckqualität
oder Sicherheit. Nur was der Slicer taggt, ist Wahrheit.

## MAN_V3.gcode.gz

- Schichten 323, Typ-Tags 1914, Tags pro Schicht 5.93
- Extrusionszüge 228780 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 50407 von 70810

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.721 | 0.259 | 35631 | 13816 | 101926 |
| WALL-INNER | 0.869 | 0.184 | 14564 | 2194 | 64432 |
| INFILL-SPARSE | 1.0 | 0.02 | 143 | 0 | 7166 |
| INFILL-SOLID | 0.016 | 0.46 | 69 | 4257 | 81 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 136 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.721 | 0.984 |
| WALL-INNER | 0.869 | 0.428 |
| INFILL-SPARSE | 1.0 | 0.02 |
| INFILL-SOLID | 0.016 | 0.46 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `SUPPORT -> WALL-OUTER`: 101352
- `SUPPORT -> WALL-INNER`: 44977
- `WALL-OUTER -> WALL-OUTER`: 35631
- `WALL-INNER -> WALL-INNER`: 14564
- `WALL-OUTER -> WALL-INNER`: 12037
- `IRONING -> INFILL-SPARSE`: 5436
- `BRIM -> WALL-INNER`: 4043
- `INFILL-SOLID -> WALL-INNER`: 3075
- `WALL-INNER -> CUSTOM`: 1236
- `IRONING -> CUSTOM`: 1022
- `INFILL-SOLID -> CUSTOM`: 984
- `WALL-OUTER -> CUSTOM`: 960

## bigrose_020mm.gcode.gz

- Schichten 251, Typ-Tags 36, Tags pro Schicht 0.14
- **Nicht auswertbar:** tags too sparse (0.14 per layer, need >= 3.0): last-tag-wins is not a valid truth here

## rose_215c_pla.gcode.gz

- Schichten 242, Typ-Tags 36, Tags pro Schicht 0.15
- **Nicht auswertbar:** tags too sparse (0.15 per layer, need >= 3.0): last-tag-wins is not a valid truth here
## Gepoolt über alle auswertbaren Dateien

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.721 | 0.259 | 35631 | 13816 | 101926 |
| WALL-INNER | 0.869 | 0.184 | 14564 | 2194 | 64432 |
| INFILL-SPARSE | 1.0 | 0.02 | 143 | 0 | 7166 |
| INFILL-SOLID | 0.016 | 0.46 | 69 | 4257 | 81 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 136 | 0 |
