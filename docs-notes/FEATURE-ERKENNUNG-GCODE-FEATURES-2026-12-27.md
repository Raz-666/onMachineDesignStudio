# Feature-Erkennung: `tools/gcode_features.py` (eingebaut 2026-12-27)

Neue, zusätzliche Erkennung neben `tools/r2_postproc.py`. Reine Standardbibliothek,
verändert die G-Code-Datei nie. Selbsttest: `python3 tools/test_gcode_features.py`
(5 synthetische Varianten, alle 99,8–100 %; in CI eingetragen).

## Nutzung

    from gcode_features import analyze
    res = analyze(zeilen, use_tags=False)
    for index, feature, seg in res.changes("slot"):
        dein_tagging(index, feature)   # Tag VOR diese Zeile (0-basiert)

    python3 tools/gcode_features.py eval DATEI_MIT_TAGS...
    python3 tools/gcode_features.py train modell.json DATEI_MIT_TAGS...

`use_tags=False` ignoriert vorhandene Slicer-Tags. Mit `names="r2"` kommen R2-Namen
für `APPLY_TYPE` heraus (Überhang und Lückenfüllung als `OVERHANG_WALL`/`GAP_FILL`,
kein R2-Name vorhanden).

## Messung auf unseren Testdateien (`testfixtures/`, blind, Vergleich gegen die Slicer-Tags)

| Datei | Slicer | Treffer (extrudierte Länge) |
|---|---|---|
| bigrose_020mm | OrcaSlicer | 99,5 % |
| rose_215c_pla | OrcaSlicer | 99,1 % |
| vwbus | Kiri:Moto | 96,3 % |
| Pumpkin_Scream_MULTI-011 | Kiri:Moto | 82,2 % |
| MAN_V3 | Slic3r-artig | 54,1 % |
| stringart3d_generic | unbekannt | 33,8 % |

Schwächen laut Messung (Verwechslungen in mm):
- MAN_V3: Stützen werden als OUTER_WALL gelesen (81 m); TOP_SURFACE nicht erkannt.
- stringart3d: BRIDGE mit SPARSE_INFILL und SUPPORT verwechselt; SOLID_INFILL als INNER_WALL.
- Pumpkin: INNER_WALL als TOP_SURFACE und SOLID_INFILL.
- vwbus: Stützen als SPARSE_INFILL, OUTER_WALL und TOP_SURFACE.

Hinweis: Der Lieferant nennt die Quoten an eigenen Testteilen; die Werte oben sind
die Messung auf unseren echten Testdateien. Die Zahlen sind nicht mit der Messung
von `r2_postproc.py` vergleichbar (anderer Dateisatz, anderes Verfahren).

## Nicht in die Release-Ausgabe verdrahtet

`r2_postproc.py` und das R2-Release bleiben unverändert (Golden-Test 23/23). Die
Erkennung läuft bisher als eigenständiges Werkzeug. Eine Verdrahtung in die
Release-Ausgabe braucht eine eigene Messung und eine Entscheidung.
