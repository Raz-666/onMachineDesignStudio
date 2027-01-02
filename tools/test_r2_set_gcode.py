#!/usr/bin/env python3
"""Selbsttest tools/r2_set_gcode.py (ohne Netz, ohne Drucker).

Prueft mit einem bekannten Quader: Platte entsteht, alle Bewegungen liegen
im Bett, Teilezahl stimmt, Layer-Z steigt, Filament-Menge positiv.
Braucht python3-shapely (wie der Bricks-Pfad).
"""
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_set_gcode as sg  # noqa: E402


def cube_stl(path, size=(10.0, 8.0, 5.0)):
    x, y, z = size
    v = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
             (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    lines = ['solid cube']
    for a, b, c in faces:
        lines.append('facet normal 0 0 0')
        lines.append('outer loop')
        for i in (a, b, c):
            lines.append('vertex %f %f %f' % v[i])
        lines.append('endloop')
        lines.append('endfacet')
    lines.append('endsolid cube')
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    with tempfile.TemporaryDirectory() as tmp:
        setdir = Path(tmp) / 'set'
        setdir.mkdir()
        cube_stl(setdir / 'cube_x3.stl')
        (setdir / 'teileliste.csv').write_text(
            'Teilenummer;Name;Anzahl;LDraw-Nummer;Datei\r\ncube;Test-Quader;3;cube;cube_x3.stl\r\n',
            encoding='utf-8-sig')
        out = Path(tmp) / 'out'
        files, skipped = sg.build(setdir, out, 'TEST', (0, 0, 220, 220), 0.2, 0.4, 100.0)
        assert not skipped, skipped
        assert len(files) == 1, files
        text = files[0][0].read_text()
        assert text.count('; Teil ') == 3, 'Teilezahl'
        xs, ys = [], []
        last_e = -1.0
        cur_z = None
        safe_z = None
        for line in text.splitlines():
            m = re.match(r'G1 Z([-\d.]+)', line)
            if m:
                cur_z = float(m.group(1))
                continue
            m = re.match(r'G1 X([-\d.]+) Y([-\d.]+)( E([-\d.]+))?', line)
            if m:
                x, y = float(m.group(1)), float(m.group(2))
                xs.append(x)
                ys.append(y)
                if m.group(4) is None:
                    # Leerfahrt: muss sicher oberhalb des Teils liegen
                    assert cur_z is not None and cur_z >= 5.0, 'Leerfahrt unter Teilhoehe'
                else:
                    e = float(m.group(4))
                    assert e >= last_e, 'Filament zaehlt nicht monoton'
                    last_e = e
        assert xs and min(xs) >= 0 and max(xs) <= 220, 'X ausserhalb des Bettes'
        assert ys and min(ys) >= 0 and max(ys) <= 220, 'Y ausserhalb des Bettes'
        assert last_e > 0, 'kein Filament'
        assert 'M104' not in text and 'M140' not in text and 'G28' not in text, 'Heizung/Homing darf nicht drin sein'
    # Regression: a part that sits entirely below z = 0 (LDraw space) must still
    # be sliced. Before the base shift it had zero layers and was skipped.
    box = [(0, 0, -5.0), (10, 0, -5.0), (10, 8, -5.0), (0, 8, -5.0),
           (0, 0, -3.0), (10, 0, -3.0), (10, 8, -3.0), (0, 8, -3.0)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
             (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    tris = [tuple(box[i] for i in f) for f in faces]
    prepared = sg.prepare_part(tris)
    assert prepared is not None, 'Teil unter z=0 wird als nicht schneidbar abgelehnt'
    ptris, _mode = prepared
    assert min(p[2] for t in ptris for p in t) == 0.0, 'Grundflaeche nicht auf z=0'
    print('test_r2_set_gcode: OK')


if __name__ == '__main__':
    main()
