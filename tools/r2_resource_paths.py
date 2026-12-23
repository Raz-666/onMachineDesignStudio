#!/usr/bin/env python3
"""Read-only, lexical leads from delayed_gcode to persistent writes.

This is not a Klipper interpreter, reachability proof or runtime measurement.
Only literal commands at the beginning of a line (also immediately following a
Jinja statement) are resolved. Conditions, aliases, dynamic commands, includes,
callbacks and Klipper/native behaviour are not evaluated. A path is a candidate,
not evidence that a write occurred or that its conditions can all be satisfied.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re

import r2_resource_inventory as inventory

SECTION = re.compile(r'^(gcode_macro|delayed_gcode)\s+(\S+)\s*$', re.I)
# Inline Jinja statements may precede a command; do not expand expressions.
LEADING_TEMPLATE = re.compile(r'^\s*(?:\{%[^%]*%\}\s*)*')
COMMAND = re.compile(r'^([A-Za-z_][A-Za-z_0-9]*)(?=\s|$)')


def analyze(root=inventory.ROOT):
    root = Path(root)
    source_inventory = inventory.inventory(root)
    nodes, macros = [], {}
    for source in source_inventory['sources']:
        path = source['path']
        raw = (root / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != source['sha256']:
            raise RuntimeError('source changed during inventory: ' + path)
        current = None
        for lineno, line in enumerate(raw.decode('utf-8').splitlines(), 1):
            header = inventory.HEADER.match(line)
            if header:
                match = SECTION.fullmatch(header.group(1))
                current = None
                if match:
                    kind, name = match.groups()
                    current = {'path': path, 'line': lineno, 'kind': kind.lower(),
                               'name': name, 'calls': [], 'writes': [],
                               'dynamic_lines': []}
                    nodes.append(current)
                    if kind.lower() == 'gcode_macro':
                        macros.setdefault(name.upper(), []).append(len(nodes)-1)
                continue
            if current is None:
                continue
            code = line.split('#', 1)[0].strip()
            if not code:
                continue
            remainder = LEADING_TEMPLATE.sub('', code)
            match = COMMAND.match(remainder)
            if not match:
                if '{' in code:
                    current['dynamic_lines'].append(lineno)
                continue
            command = match.group(1).upper()
            if command == 'SAVE_VARIABLE':
                variable = inventory.LITERAL_VARIABLE.search(remainder)
                current['writes'].append({'line': lineno,
                                          'variable': variable.group(1) if variable else None})
            else:
                current['calls'].append({'line': lineno, 'command': command})
            # Dynamic arguments and leading template conditions are noteworthy;
            # recorded paths do not establish whether these conditions hold.
            if '{' in code:
                current['dynamic_lines'].append(lineno)

    reports = []
    for start, timer in enumerate(nodes):
        if timer['kind'] != 'delayed_gcode':
            continue
        queue = deque([(start, [])])
        seen = {start}
        writes, unresolved = [], []
        while queue:
            index, chain = queue.popleft()
            node = nodes[index]
            location = {'path': node['path'], 'line': node['line'], 'name': node['name']}
            for write in node['writes']:
                writes.append({'path': node['path'], 'line': write['line'],
                               'variable': write['variable'], 'via': chain + [location]})
            for call in node['calls']:
                destinations = macros.get(call['command'], [])
                if not destinations and call['command'].startswith('_'):
                    unresolved.append({'path': node['path'], 'line': call['line'],
                                       'command': call['command']})
                for destination in destinations:
                    if destination not in seen:
                        seen.add(destination)
                        step = dict(location, call_line=call['line'], command=call['command'])
                        queue.append((destination, chain + [step]))
        reports.append({'timer': {'path': timer['path'], 'line': timer['line'],
                                  'name': timer['name']},
                        'reachable_sections': len(seen), 'candidate_writes': writes,
                        'unresolved_underscore_commands': unresolved,
                        'dynamic_line_count': sum(len(nodes[i]['dynamic_lines']) for i in seen)})
    return {'schema': 1, 'sources': source_inventory['sources'],
            'scope': 'lexical candidates in macros/*.cfg and menus/*.cfg',
            'limitations': ['Not runtime counts, write frequency, SD wear or hardware measurements',
                            'Only literal line-leading macro calls; no Jinja evaluation or include resolution',
                            'Timer scheduling is not traversed; each timer is a separate entry point',
                            'Conditional and duplicate definitions can introduce false paths; dynamic or native calls can hide paths',
                            'Each reported write has one shortest discovered candidate path, not all paths'],
            'timers': reports}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(analyze(), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
