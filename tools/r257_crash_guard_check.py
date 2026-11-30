#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline crash guard regression after the deliberate LED removal.

R257 originally muted LEDs around probes. The LED subsystem was later removed
entirely: requiring _LED_QUIET while forbidding its definition is contradictory.
Pin the stronger invariant (no live LED commands/sections/variables), keep the
homing/probing mode guards, and prove each exclusion with injected mutations.
No printer commands are executed. Historical evidence: docs/LED_LEGACY_INVENTORY.txt.
"""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def load():
    return {str(p.relative_to(ROOT)): p.read_text(encoding='utf-8')
            for folder in ('macros', 'menus') for p in (ROOT / folder).glob('*.cfg')}


def run_checks(src):
    clean = '\n'.join(line for text in src.values() for line in text.splitlines()
                      if not line.lstrip().startswith(('#', ';')))
    checks = {
        'state flag removed': not re.search(r'\b(?:variable_)?led_quiet\b', clean, re.I),
        '_LED_QUIET removed': '_LED_QUIET' not in clean,
        'no LED command calls': not re.search(
            r'\b(?:SET_LED_STATE|SET_LED|SET_LED_EFFECT|STOP_LED_EFFECTS|TOGGLE_LEDS)\b', clean),
        'no LED effect sections': not re.search(r'^\s*\[led_effect\b', clean, re.M),
        'no neopixel sections': not re.search(r'^\s*\[neopixel\b', clean, re.M),
        'no LED includes': not re.search(r'^\s*\[include[^\]]*03_leds', clean, re.M),
    }
    start = src['macros/08_print_start_stop.cfg']
    checks['homing mode guard retained'] = all(x in start for x in
        ('[gcode_macro G28]', 'M99110', '_HOMING_GUARD_OFF', 'VARIABLE=mode'))
    checks['mesh and gantry retained'] = all(x in clean for x in
        ('BED_MESH_CALIBRATE', 'Z_TILT_ADJUST', 'SCREWS_TILT_CALCULATE', 'PROBE_CALIBRATE'))
    return [name for name, passed in checks.items() if not passed]


def main():
    src = load()
    failures = run_checks(src)
    for name in failures:
        print('FAIL', name)
    if failures:
        return 1
    mutants = {
        'flag': 'variable_led_quiet: False',
        'macro': '[gcode_macro _LED_QUIET]',
        'command': '    SET_LED_STATE STATE=idle',
        'effect': '[led_effect r2_test]',
        'neopixel': '[neopixel test_led]',
        'include': '[include macros/03_leds.cfg]',
    }
    for name, injection in mutants.items():
        mutated = dict(src)
        mutated['macros/01_state.cfg'] += '\n' + injection + '\n'
        if not run_checks(mutated):
            print('FAIL undetected mutation:', name)
            return 1
        print('PASS caught mutation:', name)
    print('R257: 8 checks, 0 FAIL, 6/6 mutations caught (LED removal)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
