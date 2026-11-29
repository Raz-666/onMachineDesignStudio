#!/usr/bin/env python3
"""Strip all LED-related content out of the macro system.

Removes standalone LED gcode commands (SET_LED_STATE, STOP_LED_EFFECTS,
SET_LED_EFFECT, LED_INFO, TOGGLE_LEDS, SET_LED_LAYOUT, NOZZLE_LED,
SET_NOZZLE_SPLIT, _LED_QUIET, SET_BED_LIGHT, _COLORPIC_LED_APPLY,
_LED_JOB_*, _NOZZLE_SET, _BEDLIGHT_SET, TEST_LEDS, SET_LED ...) line by
line. Guard-lines ({% if ... %} ... {% endif %}) are NOT handled here -
those get removed block-wise in a second pass.

Safe by default: prints what would be removed, needs --apply to write.
"""
import sys, os, re, glob

RE = re.compile(
    r'^\s*'
    r'(SET_LED_STATE|STOP_LED_EFFECTS|SET_LED_EFFECT|LED_INFO|TOGGLE_LEDS|'
    r'SET_LED_LAYOUT|NOZZLE_LED|SET_NOZZLE_SPLIT|_LED_QUIET|SET_BED_LIGHT|'
    r'_COLORPIC_LED_APPLY|_LED_JOB_DONE|_LED_JOB_PROGRESS|_NOZZLE_SET|'
    r'_BEDLIGHT_SET|TEST_LEDS|SET_LED)\b'
)

def process(path, apply):
    lines = open(path, encoding='utf-8').read().split('\n')
    out, removed = [], 0
    for ln in lines:
        if RE.match(ln):
            removed += 1
            if apply:
                continue
            out.append(ln)
        else:
            out.append(ln)
    if removed and apply:
        open(path, 'w', encoding='utf-8').write('\n'.join(out))
    return removed

def main():
    apply = '--apply' in sys.argv
    targets = []
    for pat in ('macros/*.cfg', 'menus/*.cfg'):
        targets += sorted(glob.glob(pat))
    total = 0
    for t in targets:
        r = process(t, apply)
        if r:
            print(f"{t}: {r} LED-Befehle entfernt" if apply else f"{t}: {r} LED-Befehle (wuerden entfernt)")
            total += r
    print(f"TOTAL: {total}")

if __name__ == '__main__':
    main()
