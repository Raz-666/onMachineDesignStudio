#!/usr/bin/env python3
"""Zeitnahme (Uhren-Sets) im Bricks-Katalog auffindbar.

Checks: the timing theme is found by exact name on the real Rebrickable
themes.csv (not 'Overwatch' / 'Time Cruisers'), its 231 sets are the ones the
catalogue stores as kind 'timing', and the service, CLI, macro and LCD menu
accept the kind. Runs without network.
"""
import csv
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import lego_rebrickable_ldraw_catalog as lego  # noqa: E402

BASE = os.path.join(ROOT, 'reference-models', 'thall72')


def read(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return f.read()


def main():
    themes = list(csv.DictReader(open(os.path.join(BASE, 'themes.csv'), encoding='utf-8')))
    rows = [{'id': t['id'], 'name': t['name'],
             'parent_id': int(t['parent_id']) if t['parent_id'] else None} for t in themes]
    ids = lego.timing_theme_ids(rows)
    assert ids == {732}, 'timing themes %r' % ids
    names = {t['name'] for t in themes if int(t['id']) in ids}
    assert names == {'Clocks and Watches'}, names
    assert 'Overwatch' not in names and 'Time Cruisers' not in names

    sets = list(csv.DictReader(open(os.path.join(BASE, 'sets.csv'), encoding='utf-8')))
    timing_sets = [s for s in sets if int(s['theme_id']) in ids]
    assert len(timing_sets) == 231, len(timing_sets)

    # Refresh stores exactly these as kind 'timing'.
    src = read('tools/lego_rebrickable_ldraw_catalog.py')
    assert "store.put('bricks','timing'" in src and 'timing_theme_ids(themes)' in src

    svc = read('tools/r2_catalog_service.py')
    assert "'sets','botanicals','timing','colors','basket'" in svc
    assert "view['kind'] in ('sets','botanicals','timing')" in svc
    assert "choices=['parts','sets','botanicals','timing','colors']" in read('tools/r2_catalog_cli.py')

    mac = read('macros/19_bricks.cfg')
    assert "kind not in ('parts','sets','botanicals','timing','colors','basket')" in mac
    assert "ui.kind in ('sets','botanicals','timing')" in mac

    menu = read('menus/lcd_menues.cfg')
    assert '[menu __main __gen __bricks __online __timing]' in menu
    assert re.search(r'KIND=timing', menu)
    assert 'M117 Liste leer: Quelle laden' in svc, 'leere Liste ohne Grund'
    print('test_timing_sets: OK (%d Sets)' % len(timing_sets))


if __name__ == '__main__':
    main()
