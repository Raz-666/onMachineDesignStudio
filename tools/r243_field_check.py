#!/usr/bin/env python3
"""R243 (.139) field check - LED removal verification.

The LED layer (macros/03_leds.cfg, led_effect library, all LED macros)
has been REMOVED from the system. This battery now verifies the LED
removal is complete and clean:

  - no [led_effect] sections exist in any cfg
  - no macros/03_leds.cfg file exists
  - no LED-related variables or macros remain in the live config
  - the frame-math crash class (R243 history) is moot - no effects run

The original R243 bug (cylon division-by-zero in led_effect.py) can no
longer occur because the led_effect library and its effects are gone.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ok = 0
fails = 0


def check(name, cond, info=''):
    global ok, fails
    if cond:
        ok += 1
        print('PASS %s' % name)
    else:
        fails += 1
        print('FAIL %s   %s' % (name, info))


def rd(*p):
    return open(os.path.join(HERE, '..', *p), encoding='utf-8').read()


# ----------------------------------------------------------------------
# LED removal verification
# ----------------------------------------------------------------------
def find_led_refs():
    """Walk every cfg in the repo, return any [led_effect] sections or
    LED-related content found. Returns (led_effect_count, led_file_exists,
    led_macro_count)."""
    led_effects = 0
    led_file_exists = os.path.isfile(os.path.join(HERE, '..', 'macros', '03_leds.cfg'))
    led_macros = 0
    root = os.path.join(HERE, '..')
    for dirpath, _dirs, files in os.walk(root):
        if os.sep + '.git' in dirpath:
            continue
        for fn in sorted(files):
            if fn.endswith('.cfg'):
                path = os.path.join(dirpath, fn)
                for raw in open(path, encoding='utf-8'):
                    line = raw.rstrip('\n')
                    if line.lstrip().startswith('#'):
                        continue
                    if re.match(r'^\[led_effect\s+', line):
                        led_effects += 1
                    if re.search(r'\bSET_LED_STATE\b|\bSET_LED\b|\bTOGGLE_LEDS\b', line):
                        led_macros += 1
    return led_effects, led_file_exists, led_macros


print('--- A) no LED effects exist anywhere --------------------------------')

led_effects, led_file_exists, led_macros = find_led_refs()
check('A1: zero [led_effect] sections in all cfg files',
      led_effects == 0, 'found %d' % led_effects)
check('A2: macros/03_leds.cfg does not exist',
      not led_file_exists)
check('A3: zero LED macro calls in live cfg content',
      led_macros == 0, 'found %d' % led_macros)

print('--- B) the LED file is gone ------------------------------------------')

check('B1: 03_leds.cfg removed from macros/',
      not os.path.isfile(os.path.join(HERE, '..', 'macros', '03_leds.cfg')))
check('B2: no LED include in any printer.cfg.example include list',
      '03_leds' not in rd('printer.cfg.example'))
check('B2: header documents the R243 rule (frames = int(duration*rate))',
      'R243' in leds and 'frames = int(duration * frame_rate)' in leds
      and 'ZeroDivisionError' in leds)

print('--- C) the rate diet is moot (no effects exist) ---------------------')

check('C1: no effects exist to rate-check',
      led_effects == 0, 'found %d' % led_effects)
check('C2: no r2_printing or any effect to budget',
      led_effects == 0, 'found %d' % led_effects)
check('C3: LED removal is complete across all cfg files',
      led_effects == 0 and not led_file_exists, 'effects=%d file=%s' % (led_effects, led_file_exists))

print('--- D) daemon untouched except stamps, version .139 everywhere -----')

pp_src = rd('tools', 'r2_postproc.py')
st = rd('macros', '01_state.cfg')
check('D1: daemon retry branch survived (explains the field hammering)',
      "retrying next cycle" in pp_src)
_live = []
for _f in sorted(os.listdir(os.path.join(HERE, '..', 'macros'))):
    if _f.endswith('.cfg'):
        _live += rd('macros', _f).split('\n')
_live += rd('menus', 'lcd_menues.cfg').split('\n')
_live = '\n'.join(l for l in _live if not l.lstrip().startswith('#'))
# R285: dynamic pins (the frozen .142a/R246b strings rotted with every
# release - the r272 repair round made the other batteries dynamic, this
# one was missed). Current version read live, leftover ban stays.
_cur_ver = re.search(r"variable_version: '([^']+)'", st).group(1)
_cur_rel = re.search(r"POSTPROC_RELEASE = '([^']+)'", pp_src).group(1)
_cur_build = re.search(r"POSTPROC_BUILD = '([^']+)'", pp_src).group(1)
check('D2: current version everywhere, no .138/.139/.140 leftovers in '
      'live cfg lines',
      '.138' not in _live and '.139' not in _live and '.140' not in _live
      and _cur_ver in rd('MANUAL.md')
      and _cur_ver == _cur_rel)
html = rd('web', 'index.html')
check('D3: web badge == 01_state version, page state ver == POSTPROC_BUILD',
      ('<span id="ver">%s</span>' % _cur_ver) in html
      and ("ver:'%s'}" % _cur_build) in html)
ta = rd('TESTANLEITUNG.md')
check('D4: TESTANLEITUNG ch. 28 documents the crash + field check',
      '## 28. Die .139-Neuerungen (R243' in ta
      and 'division by zero' in ta
      and '### Field-Check .139' in ta
      and 'R2-2026-11-09.139' in ta)
check('D5: README carries the current release row',
      ('**R2-%s' % _cur_ver.replace('R2-', '')) in rd('README.md'))

print()
print('%d checks, %d failed' % (ok + fails, fails))
sys.exit(1 if fails else 0)
