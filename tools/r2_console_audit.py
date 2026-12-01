#!/usr/bin/env python3
"""Offline inventory of R2 macro console source sites, not a measured event rate.

stdout: JSON. RESPOND/M118/action_respond_info are direct console sites;
NOTIFY is a call to the unmuted central console+LCD+optional-sound helper.
M117 alone is LCD-only and not counted. Comments are ignored like Klipper's
config parser. This does not claim a complete dynamic call graph or log audit.
"""
import json
from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HOT = {'M104', 'M109', 'M140', 'M190', 'M106', 'M204', 'M220', 'M221',
       'APPLY_TYPE', 'SET_PRESSURE_ADVANCE', 'SET_RETRACTION'}


def inventory():
    sites = []
    for path in sorted((ROOT / 'macros').glob('*.cfg')):
        section = ''
        for number, raw in enumerate(path.read_text().splitlines(), 1):
            line = raw.split('#', 1)[0].split(';', 1)[0].strip()
            if line.startswith('['):
                section = line.strip('[]')
            match = re.search(r'(?:^|%}\s*)(RESPOND|M118|NOTIFY)\b|\b(action_respond_info)(?=\s*\()', line)
            if not match:
                continue
            name = section.split(' ', 1)[-1]
            if name in HOT:
                policy = 'hot-path: diagnostics opt-in, explicit live/wait/NOTIFY retained'
            elif name == 'NOTIFY':
                policy = 'central notification: always visible, called by other macros'
            elif name == '_STATE_WATCHER':
                policy = 'periodic state watcher: transition/layer/tower/recovery events retained'
            elif name == '_START_CONFIRM_WAITER':
                policy = 'pending start: reminder + micro-move warning every 8 x 2 seconds'
            elif section.startswith('delayed_gcode '):
                policy = 'delayed hook: startup/phase completion or event, review per caller'
            else:
                policy = 'on invocation: manual/lifecycle/indirect, frequency depends on caller'
            sites.append(dict(file=str(path.relative_to(ROOT)), line=number, section=section,
                              kind=match[1] or match[2], policy=policy, source=line))
    groups = Counter((s['section'], s['kind'], s['policy']) for s in sites)
    return dict(scope='R2 macro source sites only, not executions per second',
                exclusions=['LCD-only M117', 'Klipper native command echoes and Stats',
                            'watcher stdout/stderr (systemd journal)',
                            'Moonraker/Mainsail native messages and external macros'],
                dynamic_proof='test_release37_console.py: 1020 fan+PA+retraction cycles, 3060 -> 0 R2 success responses, commands identical',
                total_sites=len(sites), counts_by_kind=dict(Counter(s['kind'] for s in sites)),
                groups=[dict(section=k[0], kind=k[1], policy=k[2], sites=n)
                        for k, n in sorted(groups.items())], sites=sites)


if __name__ == '__main__':
    print(json.dumps(inventory(), indent=2))
