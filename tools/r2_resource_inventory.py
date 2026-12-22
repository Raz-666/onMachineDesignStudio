#!/usr/bin/env python3
"""Read-only inventory of static Klipper timer and persistent-write sites.

Source locations are not runtime execution counts. Jinja conditions, recursive
schedules, Klipper internals, installed includes and hardware are not evaluated.
The output must not be used as an SD-wear or resource-budget measurement.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
HEADER = re.compile(r'^\s*\[([^\]]+)\]\s*(?:#.*)?$')
WRITE = re.compile(r'\bSAVE_VARIABLE\b', re.I)
SCHEDULE = re.compile(r'\bUPDATE_DELAYED_GCODE\b', re.I)
LITERAL_VARIABLE = re.compile(r'\bVARIABLE\s*=\s*([A-Za-z_][A-Za-z_0-9]*)(?=\s|$)', re.I)
LITERAL_ID = re.compile(r'\bID\s*=\s*([A-Za-z_][A-Za-z_0-9]*)(?=\s|$)', re.I)
INITIAL = re.compile(r'^\s*initial_duration\s*:\s*([^#]*?)\s*(?:#.*)?$', re.I)


def inventory(root=ROOT):
    """Return deterministic observations of checked-in macro/menu files only."""
    root = Path(root)
    sources, timers, writes, schedules = [], [], [], []
    files = sorted([*(root / 'macros').glob('*.cfg'), *(root / 'menus').glob('*.cfg')])
    for path in files:
        raw = path.read_bytes()
        text = raw.decode('utf-8')
        name = path.relative_to(root).as_posix()
        sources.append({'path': name, 'sha256': hashlib.sha256(raw).hexdigest()})
        section = None
        current_timer = None
        for lineno, line in enumerate(text.splitlines(), 1):
            header = HEADER.match(line)
            if header:
                section = header.group(1)
                current_timer = None
                if section.lower().startswith('delayed_gcode '):
                    current_timer = {'path': name, 'line': lineno, 'section': section,
                                     'initial_duration': None}
                    timers.append(current_timer)
                continue
            # Inline comments are omitted, but template comments or multiline
            # expressions are not interpreted. Record them as static leads only.
            code = line.split('#', 1)[0]
            if current_timer:
                initial = INITIAL.match(line)
                if initial:
                    current_timer['initial_duration'] = initial.group(1).strip()
            for regex, target, key, field in ((WRITE, writes, LITERAL_VARIABLE, 'variable'),
                                               (SCHEDULE, schedules, LITERAL_ID, 'id')):
                if regex.search(code):
                    match = key.search(code)
                    target.append({'path': name, 'line': lineno, 'section': section,
                                   field: match.group(1) if match else None})
    return {'schema': 1,
            'scope': 'checked-in macros/*.cfg and menus/*.cfg; static sites only',
            'limitations': ['No Jinja execution or installed-configuration analysis',
                            'No runtime frequency, CPU, memory, SD wear or hardware measurement',
                            'Comments or dynamic expressions may require manual review'],
            'sources': sources, 'delayed_gcode': timers,
            'save_variable_sites': writes, 'update_delayed_gcode_sites': schedules}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(inventory(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
