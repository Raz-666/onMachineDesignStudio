# A38-11: Ground-Truth-Prüfung auf echten Slicer-Dateien

Wahrheit: die `;TYPE:`-Tags des Slicers in `testfixtures/*.gcode.gz`.
Werkzeug: `tools/r2_real_ground_truth.py`. Ergebnisse: `REALE-GROUND-TRUTH-A38-11.json`.

Grenzen: ein Slicer-Stil, wenige Dateien, keine Aussage über Druckqualität
oder Sicherheit. Nur was der Slicer taggt, ist Wahrheit.

## AcubeSAT_imaging-system__gcodes_CameraBase.gcode

- Schichten 106, Typ-Tags 383, Tags pro Schicht 3.61
- Extrusionszüge 5907 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 704 von 5431

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.281 | 0.107 | 254 | 650 | 2127 |
| WALL-INNER | 0.407 | 0.11 | 294 | 429 | 2368 |
| INFILL-SPARSE | 0.093 | 0.487 | 156 | 1513 | 164 |
| INFILL-SOLID | 0.0 | None | 0 | 1980 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 155 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.281 | 0.108 |
| WALL-INNER | 0.407 | 0.117 |
| INFILL-SPARSE | 0.093 | 0.487 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SPARSE -> WALL-INNER`: 908
- `INFILL-SOLID -> WALL-OUTER`: 871
- `INFILL-SOLID -> WALL-INNER`: 758
- `INFILL-SPARSE -> WALL-OUTER`: 592
- `WALL-OUTER -> WALL-INNER`: 499
- `WALL-INNER -> WALL-INNER`: 294
- `WALL-INNER -> WALL-OUTER`: 284
- `WALL-OUTER -> WALL-OUTER`: 254
- `INFILL-SOLID -> OVERHANG-PERIM`: 191
- `INFILL-SOLID -> INFILL-SPARSE`: 160
- `INFILL-SPARSE -> INFILL-SPARSE`: 156
- `SURFACE-TOP -> WALL-OUTER`: 155

## AddiPii_CAD__STAND_gcode_plate_walls_0.6n_0.4mm_PLA_MK3S_15m.gcode

- Schichten 44, Typ-Tags 186, Tags pro Schicht 4.23
- Extrusionszüge 5085 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 2179 von 3573

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.634 | 0.84 | 849 | 490 | 162 |
| WALL-INNER | 0.954 | 0.505 | 1015 | 49 | 993 |
| INFILL-SPARSE | 0.684 | 0.223 | 312 | 144 | 1087 |
| INFILL-SOLID | 0.0 | 0.0 | 0 | 601 | 86 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.027 | 1.0 | 3 | 110 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.634 | 0.883 |
| WALL-INNER | 0.954 | 0.612 |
| INFILL-SPARSE | 0.684 | 0.51 |
| INFILL-SOLID | 0.0 | 0.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.027 | 1.0 |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-INNER -> WALL-INNER`: 1015
- `WALL-OUTER -> WALL-OUTER`: 849
- `SUPPORT -> INFILL-SPARSE`: 787
- `SUPPORT -> WALL-INNER`: 349
- `INFILL-SPARSE -> INFILL-SPARSE`: 312
- `INFILL-SOLID -> WALL-INNER`: 306
- `WALL-OUTER -> OVERHANG-PERIM`: 300
- `INFILL-SOLID -> INFILL-SPARSE`: 266
- `WALL-OUTER -> WALL-INNER`: 182
- `BRIDGE -> OVERHANG-PERIM`: 117
- `INFILL-SPARSE -> WALL-INNER`: 102
- `SURFACE-TOP -> INFILL-SOLID`: 84

## Ben-F111_Ben-F18-Sim-Pit__x-PRINTED_.55_SQ_Indicator_Actuator-0.5mm_0.25n_0.15mm_PETG_MK3S_17m.gcode

- Schichten 65, Typ-Tags 262, Tags pro Schicht 4.03
- Extrusionszüge 4282 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1113 von 2910

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.188 | 0.22 | 164 | 707 | 581 |
| WALL-INNER | 0.777 | 0.503 | 948 | 272 | 938 |
| INFILL-SPARSE | 0.25 | 0.001 | 1 | 3 | 1157 |
| INFILL-SOLID | 0.0 | None | 0 | 704 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 111 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.188 | 0.241 |
| WALL-INNER | 0.777 | 0.605 |
| INFILL-SPARSE | 0.25 | 0.001 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-INNER -> WALL-INNER`: 948
- `INFILL-SOLID -> INFILL-SPARSE`: 589
- `WALL-OUTER -> WALL-INNER`: 506
- `SUPPORT -> INFILL-SPARSE`: 417
- `SUPPORT -> WALL-INNER`: 319
- `WALL-OUTER -> OVERHANG-PERIM`: 188
- `SKIRT -> OVERHANG-PERIM`: 172
- `GAPS -> WALL-OUTER`: 169
- `WALL-OUTER -> WALL-OUTER`: 164
- `WALL-INNER -> WALL-OUTER`: 151
- `WALL-INNER -> OVERHANG-PERIM`: 92
- `SKIRT -> WALL-OUTER`: 86

## DorvanFavre_dorvan__Babydoll_Produits_Babybot-01_Mechanical-01_Design_hexapod_FreeCAD_FreeCAD_ScrewTest.gcode

- Schichten 33, Typ-Tags 193, Tags pro Schicht 5.85
- Extrusionszüge 3970 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1698 von 3198

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.479 | 0.434 | 254 | 276 | 331 |
| WALL-INNER | 0.976 | 0.458 | 1348 | 33 | 1596 |
| INFILL-SPARSE | 0.374 | 0.24 | 96 | 161 | 304 |
| INFILL-SOLID | 0.0 | None | 0 | 846 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 184 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.479 | 0.544 |
| WALL-INNER | 0.976 | 0.534 |
| INFILL-SPARSE | 0.374 | 0.243 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-INNER -> WALL-INNER`: 1348
- `INFILL-SOLID -> WALL-INNER`: 638
- `SUPPORT -> WALL-INNER`: 422
- `WALL-OUTER -> WALL-INNER`: 276
- `WALL-OUTER -> WALL-OUTER`: 254
- `INFILL-SPARSE -> WALL-INNER`: 153
- `INFILL-SOLID -> INFILL-SPARSE`: 139
- `SUPPORT -> WALL-OUTER`: 118
- `INFILL-SPARSE -> INFILL-SPARSE`: 96
- `BRIDGE -> INFILL-SPARSE`: 93
- `INFILL-SOLID -> WALL-OUTER`: 69
- `SURFACE-TOP -> WALL-OUTER`: 69

## EliasGajo_Machine_sauce_tomate__gcode_machinePince-pinceBarre_0.2mm_PLA_MK3S_14m.gcode

- Schichten 40, Typ-Tags 167, Tags pro Schicht 4.17
- Extrusionszüge 5299 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 754 von 4838

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.766 | 0.042 | 151 | 46 | 3424 |
| WALL-INNER | 0.719 | 0.171 | 138 | 54 | 668 |
| INFILL-SPARSE | 0.122 | 0.508 | 465 | 3362 | 450 |
| INFILL-SOLID | 0.0 | None | 0 | 489 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 133 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.766 | 0.042 |
| WALL-INNER | 0.719 | 0.195 |
| INFILL-SPARSE | 0.122 | 0.755 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SPARSE -> WALL-OUTER`: 2990
- `INFILL-SPARSE -> INFILL-SPARSE`: 465
- `INFILL-SPARSE -> WALL-INNER`: 372
- `INFILL-SOLID -> WALL-OUTER`: 330
- `SUPPORT -> INFILL-SPARSE`: 299
- `WALL-OUTER -> WALL-OUTER`: 151
- `INFILL-SOLID -> WALL-INNER`: 145
- `WALL-INNER -> WALL-INNER`: 138
- `SURFACE-TOP -> INFILL-SPARSE`: 132
- `SUPPORT -> WALL-INNER`: 97
- `WALL-INNER -> WALL-OUTER`: 50
- `BRIM -> WALL-OUTER`: 47

## I2oman_Smart_Heating__Smart_Heating_3DModels_G-code_Anycubic_Kobra_2_0.4mm_nozzle_Smart_Heating_Wall_-0.2-17m.gcode

- Schichten 15, Typ-Tags 189, Tags pro Schicht 12.6
- Extrusionszüge 6685 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 617 von 2228

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.713 | 0.494 | 219 | 88 | 224 |
| WALL-INNER | 0.608 | 0.051 | 248 | 160 | 4638 |
| INFILL-SPARSE | 0.974 | 0.114 | 150 | 4 | 1163 |
| INFILL-SOLID | 0.0 | 0.0 | 0 | 894 | 19 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 465 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.713 | 0.532 |
| WALL-INNER | 0.608 | 0.051 |
| INFILL-SPARSE | 0.974 | 0.166 |
| INFILL-SOLID | 0.0 | 0.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `IRONING -> WALL-INNER`: 3136
- `INFILL-SOLID -> WALL-INNER`: 886
- `SUPPORT -> INFILL-SPARSE`: 410
- `IRONING -> INFILL-SPARSE`: 339
- `WALL-INNER -> WALL-INNER`: 248
- `SURFACE-TOP -> WALL-INNER`: 247
- `BRIDGE -> WALL-INNER`: 238
- `WALL-OUTER -> WALL-OUTER`: 219
- `SURFACE-TOP -> INFILL-SPARSE`: 216
- `INFILL-SPARSE -> INFILL-SPARSE`: 150
- `BRIM -> WALL-OUTER`: 88
- `WALL-INNER -> INFILL-SPARSE`: 77

## JPChurchouse_Capstone__4__HelmetLights_SolidWorks_Shell-Lid-REV-P1.6_0.2mm_PLA_MINI_23m.gcode

- Schichten 55, Typ-Tags 130, Tags pro Schicht 2.36
- **Nicht auswertbar:** tags too sparse (2.36 per layer, need >= 3.0): last-tag-wins is not a valid truth here

## JoshTheDerf_cubbyslicer__src_preview___fixtures___prusa-style.gcode

- Schichten 3, Typ-Tags 16, Tags pro Schicht 5.33
- Extrusionszüge 22 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 5 von 13

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.833 | 0.25 | 5 | 1 | 15 |
| WALL-INNER | 0.0 | None | 0 | 4 | 0 |
| INFILL-SPARSE | 0.0 | None | 0 | 1 | 0 |
| INFILL-SOLID | 0.0 | None | 0 | 1 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 1 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.833 | 0.278 |
| WALL-INNER | 0.0 | None |
| INFILL-SPARSE | 0.0 | None |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-OUTER -> WALL-OUTER`: 5
- `WALL-INNER -> WALL-OUTER`: 4
- `SUPPORT -> WALL-OUTER`: 2
- `CUSTOM -> None`: 1
- `WALL-OUTER -> None`: 1
- `INFILL-SPARSE -> WALL-OUTER`: 1
- `BRIM -> WALL-OUTER`: 1
- `INFILL-SOLID -> WALL-OUTER`: 1
- `SURFACE-TOP -> WALL-OUTER`: 1
- `BRIDGE -> WALL-OUTER`: 1
- `GAPS -> WALL-OUTER`: 1
- `OVERHANG-PERIM -> WALL-OUTER`: 1

## KravitzLabDevices_FED3__3Ddesigns_Older_designs_GCODE_Prusa_i3_MK3_August2020_.gcode_FED3angled_June2020_Nose.gcode

- Schichten 90, Typ-Tags 616, Tags pro Schicht 6.84
- Extrusionszüge 4091 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1501 von 3092

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.648 | 0.61 | 885 | 480 | 567 |
| WALL-INNER | 0.599 | 0.539 | 562 | 377 | 481 |
| INFILL-SPARSE | 0.9 | 0.036 | 54 | 6 | 1435 |
| INFILL-SOLID | 0.0 | None | 0 | 651 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 77 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.648 | 0.617 |
| WALL-INNER | 0.599 | 0.539 |
| INFILL-SPARSE | 0.9 | 0.06 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-OUTER -> WALL-OUTER`: 885
- `INFILL-SOLID -> INFILL-SPARSE`: 594
- `SUPPORT -> INFILL-SPARSE`: 584
- `WALL-INNER -> WALL-INNER`: 562
- `WALL-OUTER -> WALL-INNER`: 415
- `WALL-INNER -> WALL-OUTER`: 319
- `SKIRT -> WALL-OUTER`: 110
- `SURFACE-TOP -> INFILL-SPARSE`: 74
- `GAPS -> WALL-OUTER`: 73
- `WALL-INNER -> INFILL-SPARSE`: 56
- `SKIRT -> OVERHANG-PERIM`: 55
- `INFILL-SPARSE -> INFILL-SPARSE`: 54

## LeaGuyon_M1__Conception_circuit_ATCE_case_Couvercle_PCB-Body.gcode

- Schichten 23, Typ-Tags 155, Tags pro Schicht 6.74
- Extrusionszüge 5184 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1526 von 4353

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.579 | 0.14 | 310 | 225 | 1898 |
| WALL-INNER | 0.873 | 0.315 | 618 | 90 | 1346 |
| INFILL-SPARSE | 0.72 | 0.921 | 598 | 233 | 51 |
| INFILL-SOLID | 0.0 | 0.0 | 0 | 1924 | 8 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 355 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.579 | 0.141 |
| WALL-INNER | 0.873 | 0.32 |
| INFILL-SPARSE | 0.72 | 0.923 |
| INFILL-SOLID | 0.0 | 0.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SOLID -> WALL-OUTER`: 1110
- `WALL-INNER -> WALL-INNER`: 618
- `INFILL-SPARSE -> INFILL-SPARSE`: 598
- `BRIM -> WALL-INNER`: 532
- `INFILL-SOLID -> WALL-INNER`: 493
- `SURFACE-TOP -> WALL-OUTER`: 341
- `INFILL-SOLID -> OVERHANG-PERIM`: 316
- `WALL-OUTER -> WALL-OUTER`: 310
- `BRIDGE -> WALL-OUTER`: 189
- `WALL-OUTER -> WALL-INNER`: 175
- `INFILL-SPARSE -> WALL-OUTER`: 123
- `INFILL-SPARSE -> WALL-INNER`: 110

## LucaTomei_FlyingBear-Gost-5__Projects_Copertura_plexiglass_Files_Struttura_gcode_ld_holder_50.gcode

- Schichten 53, Typ-Tags 169, Tags pro Schicht 3.19
- Extrusionszüge 9875 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 2906 von 6020

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.562 | 0.082 | 136 | 106 | 1515 |
| WALL-INNER | 0.873 | 0.115 | 391 | 57 | 3010 |
| INFILL-SPARSE | 0.992 | 0.501 | 2379 | 19 | 2374 |
| INFILL-SOLID | 0.0 | None | 0 | 2932 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | None | None | 0 | 0 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.562 | 0.083 |
| WALL-INNER | 0.873 | 0.575 |
| INFILL-SPARSE | 0.992 | 0.601 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | None | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `SUPPORT -> WALL-INNER`: 2721
- `INFILL-SPARSE -> INFILL-SPARSE`: 2379
- `INFILL-SOLID -> INFILL-SPARSE`: 1552
- `INFILL-SOLID -> WALL-OUTER`: 1378
- `SUPPORT -> INFILL-SPARSE`: 796
- `WALL-INNER -> WALL-INNER`: 391
- `BRIDGE -> WALL-INNER`: 217
- `WALL-OUTER -> WALL-OUTER`: 136
- `SKIRT -> WALL-OUTER`: 80
- `WALL-OUTER -> WALL-INNER`: 58
- `WALL-OUTER -> OVERHANG-PERIM`: 47
- `WALL-INNER -> INFILL-SPARSE`: 25

## MikeRatcliffe_3D-Printing__Pegboard_Hook_Hook_Small_PETG.gcode

- Schichten 20, Typ-Tags 100, Tags pro Schicht 5.0
- Extrusionszüge 7933 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 3006 von 6385

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.824 | 0.614 | 1276 | 273 | 802 |
| WALL-INNER | 0.796 | 0.269 | 1304 | 335 | 3552 |
| INFILL-SPARSE | 0.447 | 0.334 | 285 | 353 | 569 |
| INFILL-SOLID | 0.06 | 0.993 | 141 | 2222 | 1 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 196 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.824 | 0.626 |
| WALL-INNER | 0.796 | 0.291 |
| INFILL-SPARSE | 0.447 | 0.358 |
| INFILL-SOLID | 0.06 | 0.993 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SOLID -> WALL-INNER`: 1873
- `WALL-INNER -> WALL-INNER`: 1304
- `WALL-OUTER -> WALL-OUTER`: 1276
- `BRIM -> WALL-INNER`: 763
- `SUPPORT -> WALL-INNER`: 382
- `INFILL-SOLID -> INFILL-SPARSE`: 342
- `INFILL-SPARSE -> WALL-INNER`: 311
- `INFILL-SPARSE -> INFILL-SPARSE`: 285
- `WALL-INNER -> WALL-OUTER`: 267
- `WALL-OUTER -> WALL-INNER`: 204
- `SURFACE-TOP -> WALL-OUTER`: 189
- `BRIDGE -> WALL-OUTER`: 159

## PeicuBogdan_rotary-delta-simulator__examples_springycat_motion_test_first_layer_zplus40.gcode

- Schichten 1, Typ-Tags 39, Tags pro Schicht 39.0
- Extrusionszüge 0 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 0 von 0

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | None | None | 0 | 0 | 0 |
| WALL-INNER | None | None | 0 | 0 | 0 |
| INFILL-SPARSE | None | None | 0 | 0 | 0 |
| INFILL-SOLID | None | None | 0 | 0 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | None | None | 0 | 0 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | None | None |
| WALL-INNER | None | None |
| INFILL-SPARSE | None | None |
| INFILL-SOLID | None | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | None | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

## Gepoolt über alle auswertbaren Dateien

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.574 | 0.279 | 4503 | 3342 | 11646 |
| WALL-INNER | 0.787 | 0.26 | 6866 | 1860 | 19590 |
| INFILL-SPARSE | 0.437 | 0.339 | 4496 | 5799 | 8754 |
| INFILL-SOLID | 0.011 | 0.553 | 141 | 13244 | 114 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.002 | 1.0 | 3 | 1787 | 0 |
