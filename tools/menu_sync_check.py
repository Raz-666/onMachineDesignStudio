#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""menu_sync_check.py - R268: guard against a STALE web menu export.

The single source of truth for the menu is menus/lcd_menues.cfg. The web
UI's menu_structure.json is a GENERATED EXPORT of that truth (tools/
menu_json_export.py). If the LCD menu is edited and the JSON is NOT re-
exported, the two drift apart: the LCD shows one thing, the web shows
another. That is exactly the class of bug that hides "done" work.

This check regenerates the export into a temp file and compares it to the
committed web/menu_structure.json. Any drift = FAIL.

Usage:
    python3 tools/menu_sync_check.py
Exit: 0 = in sync, 1 = stale export.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LCD_MENU = os.path.join(REPO, 'menus', 'lcd_menues.cfg')
EXPORT_TOOL = os.path.join(HERE, 'menu_json_export.py')
COMMITTED = os.path.join(REPO, 'web', 'menu_structure.json')
EMBEDDED_PAGE = os.path.join(REPO, 'web', 'index.html')


def export_to_temp():
    """Run menu_json_export.py and return the regenerated JSON bytes."""
    with tempfile.TemporaryDirectory(prefix='menu_sync_') as directory:
        tmp = os.path.join(directory, 'menu.json')
        subprocess.run([sys.executable, EXPORT_TOOL, '--cfg', LCD_MENU,
                        '--out', tmp], cwd=REPO, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(tmp, 'rb') as exported:
            return exported.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    if not os.path.isfile(LCD_MENU):
        print('[FAIL] LCD menu missing: %s' % LCD_MENU)
        return 1
    if not os.path.isfile(COMMITTED):
        print('[FAIL] committed export missing: %s' % COMMITTED)
        return 1

    with open(COMMITTED, 'rb') as current:
        committed = current.read()
    regenerated = export_to_temp()

    c_sha, r_sha = sha(committed), sha(regenerated)
    if c_sha == r_sha:
        try:
            with open(EMBEDDED_PAGE, encoding='utf-8') as source:
                match = re.search(r'^const EMBEDDED_MENU_JSON = (.*);$', source.read(), re.M)
            if not match or json.loads(match.group(1)) != json.loads(committed):
                raise ValueError('embedded JSON differs from menu export')
        except (OSError, ValueError) as exc:
            print('[FAIL] web embedded menu is stale: %s' % exc)
            print('Run: python3 tools/menu_json_export.py --embed web/index.html')
            return 1
        print('[ok] menu export and embedded page in sync (sha %s)' % c_sha[:12])
        return 0

    # show the semantic diff to make the drift visible
    try:
        cj = json.loads(committed)
        rj = json.loads(regenerated)
        c_ids = set()
        r_ids = set()
        for node in _walk(cj.get('tree', {})):
            c_ids.add(node.get('id'))
        for node in _walk(rj.get('tree', {})):
            r_ids.add(node.get('id'))
        only_committed = sorted(c_ids - r_ids)
        only_regen = sorted(r_ids - c_ids)
        if only_committed:
            print('[drift] entries only in the COMMITTED export (stale):')
            for i in only_committed:
                print('   -', i)
        if only_regen:
            print('[drift] entries only in the REGENERATED export (new in LCD):')
            for i in only_regen:
                print('   -', i)
        if not only_committed and not only_regen:
            print('[drift] same structure but content differs (re-export needed)')
    except Exception as ex:                        # noqa: BLE001
        print('[drift] (structural diff unavailable: %s)' % ex)
    print('[FAIL] web/menu_structure.json is STALE - run: '
          'python3 tools/menu_json_export.py')
    return 1


def _walk(node, out=None):
    if out is None:
        out = []
    if isinstance(node, dict):
        if 'id' in node:
            out.append(node)
        for k in node.get('children', []):
            _walk(k, out)
    elif isinstance(node, list):
        for k in node:
            _walk(k, out)
    return out


if __name__ == '__main__':
    sys.exit(main())
