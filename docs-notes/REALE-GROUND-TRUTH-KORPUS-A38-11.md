# A38-11: Ground-Truth-Prüfung auf echten Slicer-Dateien

Wahrheit: die `;TYPE:`-Tags des Slicers in `testfixtures/*.gcode.gz`.
Werkzeug: `tools/r2_real_ground_truth.py`. Ergebnisse: `REALE-GROUND-TRUTH-A38-11.json`.

Grenzen: ein Slicer-Stil, wenige Dateien, keine Aussage über Druckqualität
oder Sicherheit. Nur was der Slicer taggt, ist Wahrheit.

## AcubeSAT_imaging-system__gcodes_CameraBase.gcode

- Schichten 106, Typ-Tags 383, Tags pro Schicht 3.61
- Extrusionszüge 5907 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 713 von 5431

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.288 | 0.421 | 260 | 644 | 357 |
| WALL-INNER | 0.405 | 0.172 | 293 | 430 | 1411 |
| INFILL-SPARSE | 0.096 | 1.0 | 160 | 1509 | 0 |
| INFILL-SOLID | 0.0 | None | 0 | 1980 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 155 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.288 | 0.421 |
| WALL-INNER | 0.405 | 0.172 |
| INFILL-SPARSE | 0.096 | 1.0 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SOLID -> CUSTOM`: 1980
- `INFILL-SPARSE -> WALL-INNER`: 931
- `INFILL-SPARSE -> CUSTOM`: 578
- `WALL-OUTER -> WALL-INNER`: 480
- `WALL-INNER -> WALL-INNER`: 293
- `WALL-INNER -> WALL-OUTER`: 290
- `WALL-OUTER -> WALL-OUTER`: 260
- `BRIDGE -> CUSTOM`: 187
- `SUPPORT -> CUSTOM`: 186
- `WALL-OUTER -> OVERHANG-PERIM`: 164
- `INFILL-SPARSE -> INFILL-SPARSE`: 160
- `SURFACE-TOP -> CUSTOM`: 155

## AddiPii_CAD__STAND_gcode_plate_walls_0.6n_0.4mm_PLA_MK3S_15m.gcode

- Schichten 44, Typ-Tags 186, Tags pro Schicht 4.23
- Extrusionszüge 5085 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 2249 von 3573

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.646 | 0.884 | 865 | 474 | 113 |
| WALL-INNER | 0.985 | 0.614 | 1048 | 16 | 660 |
| INFILL-SPARSE | 0.728 | 0.517 | 332 | 124 | 310 |
| INFILL-SOLID | 0.0 | 0.0 | 0 | 601 | 85 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.035 | 1.0 | 4 | 109 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.646 | 0.93 |
| WALL-INNER | 0.985 | 0.652 |
| INFILL-SPARSE | 0.728 | 0.82 |
| INFILL-SOLID | 0.0 | 0.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.035 | 1.0 |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-INNER -> WALL-INNER`: 1048
- `WALL-OUTER -> WALL-OUTER`: 865
- `SUPPORT -> CUSTOM`: 802
- `INFILL-SPARSE -> INFILL-SPARSE`: 332
- `WALL-OUTER -> OVERHANG-PERIM`: 312
- `INFILL-SOLID -> WALL-INNER`: 276
- `INFILL-SOLID -> CUSTOM`: 252
- `SUPPORT -> INFILL-SPARSE`: 237
- `WALL-OUTER -> WALL-INNER`: 122
- `BRIDGE -> CUSTOM`: 117
- `INFILL-SPARSE -> WALL-INNER`: 108
- `SUPPORT -> WALL-INNER`: 100

## Ben-F111_Ben-F18-Sim-Pit__x-PRINTED_.55_SQ_Indicator_Actuator-0.5mm_0.25n_0.15mm_PETG_MK3S_17m.gcode

- Schichten 65, Typ-Tags 262, Tags pro Schicht 4.03
- Extrusionszüge 4282 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1118 von 2910

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.188 | 0.278 | 164 | 707 | 425 |
| WALL-INNER | 0.782 | 0.515 | 954 | 266 | 899 |
| INFILL-SPARSE | 0.0 | 0.0 | 0 | 4 | 923 |
| INFILL-SOLID | 0.0 | None | 0 | 704 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 111 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.188 | 0.286 |
| WALL-INNER | 0.782 | 0.623 |
| INFILL-SPARSE | 0.0 | 0.0 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-INNER -> WALL-INNER`: 954
- `WALL-OUTER -> WALL-INNER`: 488
- `SUPPORT -> INFILL-SPARSE`: 416
- `INFILL-SOLID -> INFILL-SPARSE`: 404
- `SUPPORT -> WALL-INNER`: 322
- `INFILL-SOLID -> CUSTOM`: 211
- `WALL-OUTER -> OVERHANG-PERIM`: 206
- `SKIRT -> OVERHANG-PERIM`: 174
- `GAPS -> WALL-OUTER`: 168
- `WALL-OUTER -> WALL-OUTER`: 164
- `WALL-INNER -> WALL-OUTER`: 154
- `WALL-INNER -> OVERHANG-PERIM`: 92

## DorvanFavre_dorvan__Babydoll_Produits_Babybot-01_Mechanical-01_Design_hexapod_FreeCAD_FreeCAD_ScrewTest.gcode

- Schichten 33, Typ-Tags 193, Tags pro Schicht 5.85
- Extrusionszüge 3970 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1546 von 3198

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.494 | 0.704 | 262 | 268 | 110 |
| WALL-INNER | 0.856 | 0.47 | 1182 | 199 | 1331 |
| INFILL-SPARSE | 0.397 | 0.797 | 102 | 155 | 26 |
| INFILL-SOLID | 0.0 | None | 0 | 846 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 184 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.494 | 0.913 |
| WALL-INNER | 0.856 | 0.567 |
| INFILL-SPARSE | 0.397 | 0.797 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-INNER -> WALL-INNER`: 1182
- `INFILL-SOLID -> WALL-INNER`: 491
- `SUPPORT -> WALL-INNER`: 428
- `INFILL-SOLID -> CUSTOM`: 329
- `WALL-OUTER -> WALL-OUTER`: 262
- `WALL-OUTER -> WALL-INNER`: 256
- `SURFACE-TOP -> CUSTOM`: 184
- `WALL-INNER -> CUSTOM`: 175
- `BRIDGE -> CUSTOM`: 174
- `INFILL-SPARSE -> WALL-INNER`: 152
- `INFILL-SPARSE -> INFILL-SPARSE`: 102
- `SUPPORT -> WALL-OUTER`: 85

## EliasGajo_Machine_sauce_tomate__gcode_machinePince-pinceBarre_0.2mm_PLA_MK3S_14m.gcode

- Schichten 40, Typ-Tags 167, Tags pro Schicht 4.17
- Extrusionszüge 5299 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 804 von 4838

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.914 | 0.679 | 180 | 17 | 85 |
| WALL-INNER | 0.807 | 0.399 | 155 | 37 | 233 |
| INFILL-SPARSE | 0.123 | 0.525 | 469 | 3358 | 425 |
| INFILL-SOLID | 0.0 | None | 0 | 489 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 133 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.914 | 0.679 |
| WALL-INNER | 0.807 | 0.459 |
| INFILL-SPARSE | 0.123 | 0.765 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SPARSE -> CUSTOM`: 3358
- `INFILL-SPARSE -> INFILL-SPARSE`: 469
- `INFILL-SOLID -> CUSTOM`: 319
- `SUPPORT -> INFILL-SPARSE`: 281
- `WALL-OUTER -> WALL-OUTER`: 180
- `INFILL-SOLID -> WALL-INNER`: 159
- `WALL-INNER -> WALL-INNER`: 155
- `SURFACE-TOP -> INFILL-SPARSE`: 133
- `SUPPORT -> CUSTOM`: 71
- `BRIM -> WALL-OUTER`: 50
- `SUPPORT -> WALL-INNER`: 50
- `WALL-INNER -> WALL-OUTER`: 35

## I2oman_Smart_Heating__Smart_Heating_3DModels_G-code_Anycubic_Kobra_2_0.4mm_nozzle_Smart_Heating_Wall_-0.2-17m.gcode

- Schichten 15, Typ-Tags 189, Tags pro Schicht 12.6
- Extrusionszüge 6685 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 638 von 2228

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.733 | 0.574 | 225 | 82 | 167 |
| WALL-INNER | 0.635 | 0.704 | 259 | 149 | 109 |
| INFILL-SPARSE | 1.0 | 0.187 | 154 | 0 | 668 |
| INFILL-SOLID | 0.0 | 0.0 | 0 | 894 | 11 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 465 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.733 | 0.574 |
| WALL-INNER | 0.635 | 0.78 |
| INFILL-SPARSE | 1.0 | 0.352 |
| INFILL-SOLID | 0.0 | 0.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `IRONING -> CUSTOM`: 3475
- `INFILL-SOLID -> CUSTOM`: 868
- `SUPPORT -> INFILL-SPARSE`: 385
- `WALL-INNER -> WALL-INNER`: 259
- `SURFACE-TOP -> CUSTOM`: 247
- `BRIDGE -> CUSTOM`: 238
- `WALL-OUTER -> WALL-OUTER`: 225
- `SURFACE-TOP -> INFILL-SPARSE`: 218
- `INFILL-SPARSE -> INFILL-SPARSE`: 154
- `BRIM -> WALL-OUTER`: 90
- `WALL-INNER -> WALL-OUTER`: 77
- `WALL-OUTER -> CUSTOM`: 64

## JPChurchouse_Capstone__4__HelmetLights_SolidWorks_Shell-Lid-REV-P1.6_0.2mm_PLA_MINI_23m.gcode

- Schichten 55, Typ-Tags 130, Tags pro Schicht 2.36
- **Nicht auswertbar:** tags too sparse (2.36 per layer, need >= 3.0): last-tag-wins is not a valid truth here

## JoshTheDerf_cubbyslicer__src_preview___fixtures___prusa-style.gcode

- Schichten 3, Typ-Tags 16, Tags pro Schicht 5.33
- Extrusionszüge 22 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 4 von 13

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.667 | 0.211 | 4 | 2 | 15 |
| WALL-INNER | 0.0 | None | 0 | 4 | 0 |
| INFILL-SPARSE | 0.0 | None | 0 | 1 | 0 |
| INFILL-SOLID | 0.0 | None | 0 | 1 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 1 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.667 | 0.235 |
| WALL-INNER | 0.0 | None |
| INFILL-SPARSE | 0.0 | None |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-OUTER -> WALL-OUTER`: 4
- `WALL-INNER -> WALL-OUTER`: 4
- `SUPPORT -> WALL-OUTER`: 2
- `WALL-OUTER -> CUSTOM`: 2
- `CUSTOM -> CUSTOM`: 1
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
- Derivierte Feature-Züge richtig: 1698 von 3092

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.711 | 0.776 | 971 | 394 | 280 |
| WALL-INNER | 0.71 | 0.659 | 667 | 272 | 345 |
| INFILL-SPARSE | 1.0 | 0.047 | 60 | 0 | 1227 |
| INFILL-SOLID | 0.0 | None | 0 | 651 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 77 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.711 | 0.776 |
| WALL-INNER | 0.71 | 0.659 |
| INFILL-SPARSE | 1.0 | 0.071 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `WALL-OUTER -> WALL-OUTER`: 971
- `WALL-INNER -> WALL-INNER`: 667
- `INFILL-SOLID -> INFILL-SPARSE`: 620
- `SUPPORT -> INFILL-SPARSE`: 442
- `WALL-OUTER -> WALL-INNER`: 310
- `WALL-INNER -> WALL-OUTER`: 168
- `SUPPORT -> CUSTOM`: 161
- `GAPS -> CUSTOM`: 127
- `SKIRT -> WALL-OUTER`: 112
- `WALL-INNER -> CUSTOM`: 88
- `SURFACE-TOP -> INFILL-SPARSE`: 77
- `INFILL-SPARSE -> INFILL-SPARSE`: 60

## LeaGuyon_M1__Conception_circuit_ATCE_case_Couvercle_PCB-Body.gcode

- Schichten 23, Typ-Tags 155, Tags pro Schicht 6.74
- Extrusionszüge 5184 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 1182 von 4353

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.628 | 0.718 | 336 | 199 | 132 |
| WALL-INNER | 0.866 | 0.373 | 613 | 95 | 1029 |
| INFILL-SPARSE | 0.28 | 0.886 | 233 | 598 | 30 |
| INFILL-SOLID | 0.0 | 0.0 | 0 | 1924 | 8 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 355 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.628 | 0.743 |
| WALL-INNER | 0.866 | 0.381 |
| INFILL-SPARSE | 0.28 | 0.886 |
| INFILL-SOLID | 0.0 | 0.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SOLID -> CUSTOM`: 1654
- `WALL-INNER -> WALL-INNER`: 613
- `INFILL-SPARSE -> CUSTOM`: 538
- `BRIM -> WALL-INNER`: 533
- `SURFACE-TOP -> CUSTOM`: 340
- `WALL-OUTER -> WALL-OUTER`: 336
- `INFILL-SOLID -> WALL-INNER`: 264
- `INFILL-SPARSE -> INFILL-SPARSE`: 233
- `BRIDGE -> CUSTOM`: 188
- `WALL-OUTER -> WALL-INNER`: 138
- `WALL-INNER -> WALL-OUTER`: 70
- `INFILL-SPARSE -> WALL-INNER`: 60

## LucaTomei_FlyingBear-Gost-5__Projects_Copertura_plexiglass_Files_Struttura_gcode_ld_holder_50.gcode

- Schichten 53, Typ-Tags 169, Tags pro Schicht 3.19
- Extrusionszüge 9875 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 2996 von 6020

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.711 | 0.649 | 172 | 70 | 93 |
| WALL-INNER | 0.951 | 0.229 | 426 | 22 | 1432 |
| INFILL-SPARSE | 1.0 | 0.51 | 2398 | 0 | 2304 |
| INFILL-SOLID | 0.0 | None | 0 | 2932 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | None | None | 0 | 0 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.711 | 0.649 |
| WALL-INNER | 0.951 | 0.962 |
| INFILL-SPARSE | 1.0 | 0.607 |
| INFILL-SOLID | 0.0 | None |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | None | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SPARSE -> INFILL-SPARSE`: 2398
- `INFILL-SOLID -> INFILL-SPARSE`: 1555
- `SUPPORT -> WALL-INNER`: 1415
- `INFILL-SOLID -> CUSTOM`: 1377
- `SUPPORT -> CUSTOM`: 1362
- `SUPPORT -> INFILL-SPARSE`: 749
- `WALL-INNER -> WALL-INNER`: 426
- `BRIDGE -> CUSTOM`: 217
- `WALL-OUTER -> WALL-OUTER`: 172
- `SKIRT -> WALL-OUTER`: 81
- `WALL-OUTER -> OVERHANG-PERIM`: 56
- `GAPS -> CUSTOM`: 17

## MikeRatcliffe_3D-Printing__Pegboard_Hook_Hook_Small_PETG.gcode

- Schichten 20, Typ-Tags 100, Tags pro Schicht 5.0
- Extrusionszüge 7933 (Wahrheit = Ausgabe, Sequenz identisch)
- Derivierte Feature-Züge richtig: 2890 von 6385

| Feature | Recall | Precision | tp | fn | fp |
|---|---|---|---|---|---|
| WALL-OUTER | 0.832 | 0.767 | 1289 | 260 | 392 |
| WALL-INNER | 0.791 | 0.299 | 1296 | 343 | 3041 |
| INFILL-SPARSE | 0.359 | 0.323 | 229 | 409 | 480 |
| INFILL-SOLID | 0.032 | 1.0 | 76 | 2287 | 0 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.0 | None | 0 | 196 | 0 |

Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):

| Feature | Recall | Precision |
|---|---|---|
| WALL-OUTER | 0.832 | 0.777 |
| WALL-INNER | 0.791 | 0.322 |
| INFILL-SPARSE | 0.359 | 0.346 |
| INFILL-SOLID | 0.032 | 1.0 |
| SURFACE-BOTTOM | None | None |
| SURFACE-TOP | 0.0 | None |

Häufigste Verwechslungen (Wahrheit -> Ableitung):

- `INFILL-SOLID -> WALL-INNER`: 1441
- `WALL-INNER -> WALL-INNER`: 1296
- `WALL-OUTER -> WALL-OUTER`: 1289
- `BRIM -> WALL-INNER`: 763
- `INFILL-SOLID -> CUSTOM`: 552
- `SUPPORT -> WALL-INNER`: 318
- `INFILL-SPARSE -> WALL-INNER`: 309
- `INFILL-SOLID -> INFILL-SPARSE`: 294
- `WALL-INNER -> WALL-OUTER`: 270
- `INFILL-SPARSE -> INFILL-SPARSE`: 229
- `WALL-OUTER -> WALL-INNER`: 191
- `SURFACE-TOP -> CUSTOM`: 188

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
| WALL-OUTER | 0.603 | 0.686 | 4728 | 3117 | 2169 |
| WALL-INNER | 0.79 | 0.397 | 6893 | 1833 | 10490 |
| INFILL-SPARSE | 0.402 | 0.393 | 4137 | 6158 | 6393 |
| INFILL-SOLID | 0.006 | 0.422 | 76 | 13309 | 104 |
| SURFACE-BOTTOM | None | None | 0 | 0 | 0 |
| SURFACE-TOP | 0.002 | 1.0 | 4 | 1786 | 0 |
