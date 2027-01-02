#!/usr/bin/env python3
"""Selbsttest tools/r2_set_plates.py (ohne Netz, ohne Drucker).

Teileliste und LDraw-Geometrie werden nachgebildet. Geprueft: ungueltige Set-Nummern
und Parameter werden abgelehnt, Ersatzteile zaehlen nicht, ein Teil ohne Geometrie
wird namentlich gemeldet, die Passung schrumpft jede Achse um 0,2 mm, und ein
gueltiges Set erzeugt Platten mit richtiger Teilezahl.
"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_set_plates as sp  # noqa: E402
import lego_rebrickable_ldraw_catalog as lego  # noqa: E402
from r2_catalog import CatalogError  # noqa: E402
from test_r2_set_gcode import cube_stl  # noqa: E402,F401


def cube_tris(x=10.0, y=8.0, z=5.0):
    v = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
             (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    return [tuple(v[i] for i in f) for f in faces]


def expect_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('erwartet ValueError fuer %r' % (args,))


def request(**over):
    base = dict(bed=[0, 0, 220, 220], nozzle=0.4, layer_h=0.2, max_z=100.0)
    base.update(over)
    return base


def rec(number, qty, spare=False):
    return {'part': {'part_num': number}, 'quantity': qty, 'is_spare': spare}


def main():
    # Eingabe pruefen
    for bad in ('../99001-1', '99001-1;G28', '', 'abc', '1', '99001-1/..'):
        expect_error(sp.validate_set_number, bad)
    assert sp.validate_set_number(' 99001-1 ') == '99001-1'
    expect_error(sp.validate_request, request(bed=[0, 0, 220]))
    expect_error(sp.validate_request, request(bed=[10, 10, 5, 5]))
    expect_error(sp.validate_request, request(nozzle=0.1))
    expect_error(sp.validate_request, request(nozzle=1.2))
    expect_error(sp.validate_request, request(layer_h=0.35, nozzle=0.4))
    expect_error(sp.validate_request, request(max_z=0))
    ok = sp.validate_request(request(nozzle=0.6, layer_h=0.3))
    assert ok['nozzle'] == 0.6 and ok['bed'] == (0.0, 0.0, 220.0, 220.0)

    # Passung: Breite 10 -> 9.8, Mitte bleibt
    shrunk = sp.fit_tris(cube_tris())
    xs = [p[0] for t in shrunk for p in t]
    assert abs((max(xs) - min(xs)) - 9.8) < 1e-9, (max(xs) - min(xs))
    assert abs((max(xs) + min(xs)) / 2 - 5.0) < 1e-9
    expect_error(sp.fit_tris, cube_tris(0.1, 8, 5))

    inventory = [rec('3001', 2), rec('3001', 1), rec('3002', 2), rec('STICKER', 4, spare=True),
                 rec('NOGEO', 3)]

    def fake_mesh(http, row, tick=lambda: None):
        if row['part_num'] == 'NOGEO':
            raise CatalogError('LDraw file has no surface geometry')
        return cube_tris(), {'part_num': row['part_num']}

    with tempfile.TemporaryDirectory() as tmp, \
            patch.object(lego, 'inventory', lambda store, http, n, force=False: inventory), \
            patch.object(lego, 'part_mesh', fake_mesh):
        out = Path(tmp) / 'gcodes'
        files, skipped = sp.build_set_plates(None, None, out, '99001-1', request())
        assert skipped == [('NOGEO', 3)], skipped
        placed = sum(c for _, c in files)
        assert placed == 3 + 2, placed  # 3001 x3 + 3002 x2; sticker excluded
        names = sorted(p.name for p, _ in files)
        assert all(n.startswith('Set-99001-1_Platte') for n in names), names
        text = files[0][0].read_text()
        assert 'Keine Heizung' in text, 'Sicherheitskommentar fehlt'
        assert 'M104' not in text and 'M109' not in text, 'Heizbefehl im Set-G-Code'
        expect_error(sp.build_set_plates, None, None, out, '99001-1;G28', request())

    # Keine druckbaren Teile -> klarer Fehler, keine leere Datei
    with tempfile.TemporaryDirectory() as tmp, \
            patch.object(lego, 'inventory', lambda store, http, n, force=False: [rec('NOGEO', 1)]), \
            patch.object(lego, 'part_mesh', fake_mesh):
        expect_error(sp.build_set_plates, None, None, Path(tmp) / 'o', '99001-1', request())
    print('test_r2_set_plates: OK')


if __name__ == '__main__':
    main()
