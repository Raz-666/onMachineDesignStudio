# A38-11: Ground-Truth-Prüfung auf echten Slicer-Dateien

Wahrheit: die `;TYPE:`-Tags des Slicers in `testfixtures/*.gcode.gz`.
Werkzeug: `tools/r2_real_ground_truth.py`. Ergebnisse: `REALE-GROUND-TRUTH-A38-11.json`.

Grenzen: ein Slicer-Stil, wenige Dateien, keine Aussage über Druckqualität
oder Sicherheit. Nur was der Slicer taggt, ist Wahrheit.

## MAN_V3.gcode.gz

- Schichten 323, Typ-Tags 1914, Tags pro Schicht 5.93
- Extrusionszüge 228780 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 50778 von 70810

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.721 | 0.258 | 35631 | 13816 | 102583 |
| WALL-INNER | 0.892 | 0.183 | 14953 | 1805 | 66629 |
| INFILL-SPARSE | 0.909 | 0.015 | 130 | 13 | 8497 |
| INFILL-SOLID | 0.015 | 0.197 | 64 | 4262 | 261 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 136 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.721 | 0.965 |
| WALL-INNER | 0.892 | 0.411 |
| INFILL-SPARSE | 0.909 | 0.016 |
| INFILL-SOLID | 0.015 | 0.2 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `SUPPORT -> WALL-OUTER`: 101297
- `SUPPORT -> WALL-INNER`: 45242
- `WALL-OUTER -> WALL-OUTER`: 35631
- `WALL-INNER -> WALL-INNER`: 14953
- `WALL-OUTER -> WALL-INNER`: 12420
- `IRONING -> INFILL-SPARSE`: 5690
- `BRIM -> WALL-INNER`: 4042
- `INFILL-SOLID -> WALL-INNER`: 3815
- `WALL-OUTER -> INFILL-SPARSE`: 1291
- `WALL-INNER -> WALL-OUTER`: 1139
- `IRONING -> WALL-INNER`: 708
- `WALL-INNER -> INFILL-SPARSE`: 612

## bigrose_020mm.gcode.gz

- Schichten 251, Typ-Tags 36, Tags pro Schicht 0.14
- **Nicht auswertbar:** tags too sparse (0.14 per layer, need >= 3.0): last-tag-wins is not a valid truth here

## rose_215c_pla.gcode.gz

- Schichten 242, Typ-Tags 36, Tags pro Schicht 0.15
- **Nicht auswertbar:** tags too sparse (0.15 per layer, need >= 3.0): last-tag-wins is not a valid truth here
## Gepoolt über alle auswertbaren Dateien

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.721 | 0.258 | 35631 | 13816 | 102583 |
| WALL-INNER | 0.892 | 0.183 | 14953 | 1805 | 66629 |
| INFILL-SPARSE | 0.909 | 0.015 | 130 | 13 | 8497 |
| INFILL-SOLID | 0.015 | 0.197 | 64 | 4262 | 261 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 136 | 0 |
