# Feature-Erkennung: zweite Stufe `tools/gcode_features.py` (R282)

## Wo sie im Programm läuft

`tools/r2_postproc.py` (der Dienst, der den Druckerordner überwacht) leitet die
Features für Dateien ohne Slicer-Tags (und für Dateien mit verworfenen Tags) aus
der Geometrie ab. Dieser Schritt ist jetzt zweistufig:

- Die Funktion `_gf_labels()` lässt `gcode_features.analyze(..., use_tags=False)`
  über die Datei laufen und bildet die Klassen auf die R2-Typen ab (`_GF_TO_R2`).
- In `process()` ersetzt dieses Ergebnis die abgeleiteten Labels, bevor die
  APPLY_TYPE-Marker geschrieben werden. Getaggte Dateien laufen nicht durch diesen Pfad.
- Sichtbar wird es in der Datei: `_FILE_INFO` trägt `FEATENGINE=GF`, und das
  Dienst-Log zeigt `[featengine] <Datei>: N Feature-Wechsel aus gcode_features`.
- Fällt das Modul oder die Analyse aus, bleiben die bisherigen Geometrie-Werte
  erhalten, und das Log sagt es.

## Warum

Messung auf dem echten Korpus (14 Dateien, `tools/r2_engine_compare.py`), Zug für
Zug gegen die Slicer-Tags:

| Stufe | Exakt richtig |
|---|---|
| bisheriger Geometrie-Klassifikator | 31,5 % |
| gcode_features (jetzt aktiv) | 64,5 % |

Auf den auswertbaren Testfixtures (MAN_V3): 23,2 % gegen 28,8 %. Die übrigen
Fixtures haben zu wenige Tags für die Wahrheitsregel von R2; dort misst
gcode_features selbst (Länge, gegen die Tags): bigrose 99,5 %, rose 99,1 %,
vwbus 96,3 %, Pumpkin 82,2 %, MAN_V3 54,1 %, stringart3d 33,8 %.

## Namen

| gcode_features | R2-Typ |
|---|---|
| OUTER_WALL / INNER_WALL | WALL-OUTER / WALL-INNER |
| OVERHANG_WALL | OVERHANG-PERIM (R2 hat diesen Typ bereits) |
| THIN_WALL | WALL-INNER (R2-Konvention, `thin wall`) |
| GAP_FILL | GAPS (R2 hat diesen Typ bereits) |
| RAFT | SURFACE-BOTTOM (R2-Konvention, `raft`) |
| CUSTOM_n | CUSTOM |

Die übrigen Klassen haben denselben Namen wie in R2 (INFILL-SPARSE, SURFACE-TOP usw.).

## Golden-Test

Nur die zwei abgeleiteten Testfälle (pr03, pr08) ändern sich. Alle getaggten
Fälle bleiben byte-identisch. Die Referenzen wurden bewusst neu eingefroren
(Historie in `tools/r81_golden_check.py`).

## Tests

- `python3 tools/test_gcode_features.py` (Selbsttest, in der CI eingetragen)
- `python3 tools/r2_engine_compare.py DATEI...` (Vergleich beider Stufen)

## Schalter und Laufzeit

- Standard: `gcode_features`. Mit `R2_FEATURE_ENGINE=geometry` läuft wieder der
  bisherige Geometrie-Klassifikator (die R181-Prüfungen in
  `tools/macro_render_test.py` setzen diesen Schalter selbst).
- Laufzeit: eine 13-MB-Datei ohne Tags braucht im Dienst insgesamt etwa 53 s
  (Pipeline inklusive der zweiten Engine).

## Bekannte Lücken (gemessen, nicht verschwiegen)

- Oberste Schicht: eine dicht gefüllte Deckfläche mit großem Linienabstand wird
  als SPARSE_INFILL gelesen (Synthetik-Test A7, `tools/r225_audit_fixes.py`).
  Eine Regel „oberste Schicht = Deckfläche“ wurde probiert und senkte den
  Korpuswert auf 63,6 %; deshalb nicht übernommen.
- Außenschleife der ersten Schicht ohne Skirt wird als SKIRT gelesen. Die Regel
  auf Schicht 0 zu begrenzen senkte den Korpuswert ebenfalls; deshalb nicht übernommen.
- Kiri:Moto-Dateien mit `; feature …`-Zeilen werden von der R2-Pipeline als
  Tags gelesen (das ist die bestehende Tag-Logik, unverändert).
