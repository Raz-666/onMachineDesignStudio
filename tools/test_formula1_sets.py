#!/usr/bin/env python3
"""Formel 1 (Sets) im Bricks-Katalog auffindbar.

Prueft gegen die echten Rebrickable-CSV im Repo (kein Netz): Die Themen
"Formula 1 Series 1/2" (plus Unterthemen) und alle Sets mit "Formula 1" im
Namen ergeben 44 Sets; "Fire Formula" gehoert nicht dazu. Dienst, CLI, Makro
und LCD-Menue nehmen die Art "formula1" an.
"""
import csv
import os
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
    ids = lego.formula1_theme_ids(rows)
    names = {t['name'] for t in themes if int(t['id']) in ids}
    assert names == {'Formula 1 Series 1', 'Formula 1 Series 2'}, names

    sets = list(csv.DictReader(open(os.path.join(BASE, 'sets.csv'), encoding='utf-8')))
    f1 = [s for s in sets if lego.formula1_set(
        {'theme_id': s['theme_id'], 'name': s['name']}, ids)]
    assert len(f1) == 44, len(f1)
    by_theme = [s for s in f1 if int(s['theme_id']) in ids]
    assert len(by_theme) == 19, len(by_theme)
    assert not any(s['name'].startswith('Fire Formula') for s in f1)
    assert any(s['set_num'] == '42141-1' for s in f1)  # McLaren Formula 1 Team 2022

    # Dienst, CLI, Makro und Menue kennen die Art.
    svc = read('tools/r2_catalog_service.py')
    assert "'timing','formula1'" in svc and "view['kind'] in ('sets','botanicals','timing','formula1')" in svc
    cli = read('tools/r2_catalog_cli.py')
    assert "'timing','formula1'" in cli
    mac = read('macros/19_bricks.cfg')
    assert "'timing','formula1','colors','basket'" in mac
    assert "ui.kind in ('sets','botanicals','timing','formula1')" in mac
    menu = read('menus/lcd_menues.cfg')
    assert '[menu __main __gen __bricks __online __formula1]' in menu
    assert 'KIND=formula1' in menu
    print('test_formula1_sets OK (%d Sets)' % len(f1))


if __name__ == '__main__':
    main()
