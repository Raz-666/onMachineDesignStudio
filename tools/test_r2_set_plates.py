#!/usr/bin/env python3
"""Selbsttest tools/r2_set_plates.py (ohne Netz, ohne Drucker).

Prueft: ungueltige Set-Nummern und Parameter werden abgelehnt, fehlende
Teileliste wird gemeldet, ein gueltiges Set erzeugt Platten im Zielordner.
Braucht shapely und numpy (wie der Set-G-Code).
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_set_plates as sp  # noqa: E402
from test_r2_set_gcode import cube_stl  # noqa: E402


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


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'stl'
        s = root / '99001-1'
        s.mkdir(parents=True)
        cube_stl(s / 'cube_x2.stl')
        (s / 'teileliste.csv').write_text(
            'Teilenummer;Name;Anzahl;LDraw-Nummer;Datei\r\ncube;Test;2;cube;cube_x2.stl\r\n',
            encoding='utf-8-sig')
        (root / '99002-1').mkdir()  # ohne Teileliste

        # Set-Nummer: nur Ziffern, optional '-' plus Variante
        for bad in ('../99001-1', '99001-1;G28', '', 'abc', '1', '99001-1/..'):
            expect_error(sp.set_directory, root, bad)
        assert sp.set_directory(root, '99001-1') == s
        expect_error(sp.set_directory, root, '99002-1')  # Teileliste fehlt

        # Parameter: Bett, Duese, Schicht, Hoehe
        expect_error(sp.validate_request, request(bed=[0, 0, 220]))
        expect_error(sp.validate_request, request(bed=[10, 10, 5, 5]))
        expect_error(sp.validate_request, request(nozzle=0.1))
        expect_error(sp.validate_request, request(nozzle=1.2))
        expect_error(sp.validate_request, request(layer_h=0.35, nozzle=0.4))
        expect_error(sp.validate_request, request(max_z=0))
        ok = sp.validate_request(request(nozzle=0.6, layer_h=0.3))
        assert ok['nozzle'] == 0.6 and ok['bed'] == (0.0, 0.0, 220.0, 220.0)

        # Gueltiges Set: Platten im Zielordner, Teilezahl stimmt
        out = Path(tmp) / 'gcodes'
        files, skipped = sp.build_set_plates(root, out, '99001-1', request())
        assert not skipped, skipped
        assert sum(c for _, c in files) == 2, files
        assert files[0][0].name == 'Set-99001-1_Platte1of1.gcode', files
        text = files[0][0].read_text()
        assert 'Keine Heizung' in text, 'Sicherheitskommentar fehlt'
        assert 'M104' not in text and 'M109' not in text, 'Heizbefehl im Set-G-Code'
    print('test_r2_set_plates: OK')


if __name__ == '__main__':
    main()
