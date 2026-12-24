#!/usr/bin/env python3
"""R286/R287 audit: ScaleXY middle scaling + 113 decorative textures + Z-banding fixes.

Checks:
  1. ScaleXY/Texture: 30 decorative plastische 3D-Druck-Texturen in PATTERN_NAMES
  2. ScaleXY/Texture: >=113 total presets
  3. ScaleXY/Texture: >=2 presets pro Texturtyp (V2-Varianten)
  4. ScaleXY/Texture: nahtlose Muster (wrap-Sprung <= Feld-Sprung)
  5. ScaleXY: apply_scale Mittel-Skalierung (scale_xy_mid_x/_y, pos, bezier/linear)
  6. ScaleXY: Bottom/Top = sx/sxt unverändert, Mitte auf mid_x/mid_y skaliert
  7. ScaleXY: Engine (r2_postproc.apply_scale) + Caller + LCD-Menüs (__scale)
  8. Parität: cfg (tx_names/tx_codes/tx_descs) == Engine (PATTERN_NAMES == 113)
  9. R287 Z-Banding: Spiral-Vase (arc_fallback == 0, keine n^2 Z-Kompression, _MergeWriter Z/E-sicher)

Run: python3 tools/r286_scalexy_texture_check.py
"""
import sys
import os
import re
import ast
import math
import shutil
import tempfile
import inspect as _insp

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)

import r2_texture as T
import r2_postproc as PP

PASS = 0
FAIL = 0
results = []


def check(name, cond, detail=''):
    global PASS, FAIL
    if cond:
        PASS += 1
        results.append('[PASS] %s %s' % (name, detail))
    else:
        FAIL += 1
        results.append('[FAIL] %s %s' % (name, detail))


# ---- 1. 30 decorative plastische Muster ----
decor = ['PETAL', 'PETAL_V2', 'LOTUS', 'PEBBLE', 'PEBBLE_V2', 'GALAXY', 'CRUST',
         'BRAID', 'BRAID_V2', 'QUILT', 'GEMSTONE', 'SHELL', 'CORAL', 'MOSAIC',
         'PEARL', 'VELVET', 'STRATA', 'BASALT', 'MARBL', 'GRANIET', 'TERRA',
         'WALNUT', 'MAPLE', 'ZEBRA', 'LEOPARD', 'PYTHON', 'LAVA', 'ICE', 'MOSS',
         'FEATHER']
pats = T._build_patterns(9, 2, 7, None)
missing = [x for x in decor if x not in T.PATTERN_NAMES]
check('1 decorative Muster in PATTERN_NAMES', not missing,
      '(%d/30)' % (30 - len(missing)) if not missing else 'fehlen: %s' % missing)

# ---- 2. >=113 presets ----
total = len(T.PATTERN_NAMES)
check('2 >=113 Muster', total >= 113, '(%d)' % total)

# ---- 3. >=2 presets pro Texturtyp ----
families = [('RIDGES', 'RIDGES_V2'), ('WAVES', 'WAVES_V2'), ('GRID', 'GRID_V2'),
            ('CHECKER', 'CHECKER_V2'), ('HEX', 'HEX_V2'), ('BARK', 'BARK_V2'),
            ('LEATHER', 'LEATHER_V2'), ('TILES', 'TILES_V2'),
            ('PARQUET', 'PARQUET_V2'), ('FABRIC', 'FABRIC_V2'),
            ('PETAL', 'PETAL_V2'), ('PEBBLE', 'PEBBLE_V2'), ('BRAID', 'BRAID_V2')]
v2_ok = all(a in T.PATTERN_NAMES and b in T.PATTERN_NAMES for a, b in families)
check('3a legacy V2-Patternfamilien bleiben erhalten', v2_ok,
      '(%d/13 Familien)' % sum(1 for a, b in families if a in T.PATTERN_NAMES and b in T.PATTERN_NAMES))

# Count the ACTUAL preset library, not merely differently named pattern codes.
import ast
from collections import Counter
from pathlib import Path
_libtext = (Path(__file__).resolve().parent.parent/'macros/17_generator.cfg').read_text()
_lib = ast.literal_eval(re.search(r'^variable_texture_lib: (.+)$',_libtext,re.M)[1])
_seamlib = ast.literal_eval(re.search(r'^variable_texture_lib_seam: (.+)$',_libtext,re.M)[1])
_counts = Counter(v['texture_pattern'] for v in _lib.values())
_seamcounts = Counter(v['texture_pattern'] for v in _seamlib.values())
check('3b >=2 echte Presets je Muster, Z-Naht getrennt',
      set(_counts).isdisjoint(_seamcounts) and
      set(_counts) | set(_seamcounts) == set(T.PATTERN_NAMES) and
      min(_counts.values()) >= 2 and min(_seamcounts.values()) >= 2 and
      all(k.startswith('SEAM_') for k in _seamcounts),
      '(%d normale / %d Z-Naht-Presets)' % (len(_lib), len(_seamlib)))


# ---- 4. nahtlose Muster ----
def seam_ok(pat):
    fn = pats[pat]
    field = 0.0
    for _i in range(200):
        _s = _i / 200.0
        field = max(field, abs(fn(_s, 0.3) - fn(_s + 0.005, 0.3)))
    for _j in range(200):
        _t = _j / 200.0
        field = max(field, abs(fn(0.3, _t) - fn(0.3, _t + 0.005)))
    seam = abs(fn(0.9975, 0.3) - fn(0.0025, 0.3))
    seam2 = abs(fn(0.3, 0.9975) - fn(0.3, 0.0025))
    return seam <= field * 1.5 + 1e-9 and seam2 <= field * 1.5 + 1e-9


not_seamless = []
for name in T.PATTERN_NAMES:
    if name == 'MAP' or name not in pats:
        continue
    if not seam_ok(name):
        not_seamless.append(name)
check('4 alle Muster nahtlos', not not_seamless,
      '(alle %d ausser MAP)' % (total - 1) if not not_seamless else 'nicht nahtlos: %s' % not_seamless)

# ---- 5-7. ScaleXY Mittel-Skalierung in r2_postproc.apply_scale + LCD ----
_tmp = tempfile.mkdtemp(prefix='r286_sxy_')
try:
    cyl_src, _ = PP.make_shape(shape='CYLINDER', size_x=40.0, size_y=40.0,
                               corners=16, height=40.0, walls=1, top=0,
                               out_dir=_tmp, version=1)
    cyl_bez, _ = PP.apply_scale(cyl_src, sx=1.0, sy=1.0, sxt=1.0, syt=1.0,
                                scale_xy_mid_x=1.5, scale_xy_mid_y=1.5,
                                scale_xy_mid_pos=50.0, scale_xy_curve='bezier',
                                out_dir=_tmp)
    cyl_lin, _ = PP.apply_scale(cyl_src, sx=1.0, sy=1.0, sxt=1.0, syt=1.0,
                                scale_xy_mid_x=0.6, scale_xy_mid_y=0.6,
                                scale_xy_mid_pos=50.0, scale_xy_curve='linear',
                                out_dir=_tmp)

    def _radii_at_z(path):
        by_z = {}
        for ln in open(path):
            if ln.startswith('G1 ') and 'X' in ln and 'Y' in ln and 'Z' in ln:
                mx = re.search(r'X([-\d.]+)', ln)
                my = re.search(r'Y([-\d.]+)', ln)
                mz = re.search(r'Z([-\d.]+)', ln)
                if mx and my and mz:
                    zv = round(float(mz.group(1)), 1)
                    rv = math.hypot(float(mx.group(1)) - 110.0,
                                    float(my.group(1)) - 110.0)
                    by_z.setdefault(zv, []).append(rv)
        return {k: sum(v) / len(v) for k, v in by_z.items()}

    rb = _radii_at_z(cyl_bez)
    rl = _radii_at_z(cyl_lin)
    zs_b = sorted(rb)
    r_bot = rb[zs_b[2]]
    r_mid = rb[min(zs_b, key=lambda z: abs(z - 20.0))]
    r_top = rb[zs_b[-2]]
    rl_mid = rl[min(sorted(rl), key=lambda z: abs(z - 20.0))]

    check('5 ScaleXY aktiv (1.5x Bauch bei pos=50%)',
          abs(r_mid / r_bot - 1.5) < 0.05,
          '(r_mid=%.2f vs r_bot=%.2f -> %.2fx)' % (r_mid, r_bot, r_mid / r_bot))
    check('6 linearer Übergang (0.6x Taille bei pos=50%)',
          abs(rl_mid / r_bot - 0.6) < 0.05,
          '(rl_mid=%.2f vs r_bot=%.2f -> %.2fx)' % (rl_mid, r_bot, rl_mid / r_bot))
    check('7 Bottom==Top unverändert bei sx=sxt=1.0',
          abs(r_top - r_bot) < 0.25,
          '(r_bot=%.2f, r_top=%.2f)' % (r_bot, r_top))

    # ---- 9. R287 Spiral-Vase Z-Banding & _MergeWriter Regression ----
    tx_vase, vinfo = T.apply_texture(cyl_bez, out_dir=_tmp, mode='BUMPS',
                                     bump_pattern='RINGS', bump_scale=6.0,
                                     zsize=10.0, bump_amp=0.5, tilt=0.0,
                                     blur=0.2)
    check('9a Spiral-Vase arc_fallback == 0', vinfo['arc_fallback'] == 0,
          '(arc_loops=%d, fb=%d)' % (vinfo['arc_loops'], vinfo['arc_fallback']))
    # Verify RINGS with zsize=10mm over 40mm height produces n=4 cycles (not n^2=16!)
    check('9b z_repeats == 4 ohne n^2-Aliasing',
          vinfo['z_repeats'] == 4 and vinfo['banding'][0]['level'] == 'ok',
          '(n=%d, banding=%s)' % (vinfo['z_repeats'], vinfo['banding'][0]['cause']))
    # Planar box for _MergeWriter Z0.000 & E conservation
    sq_src, _ = PP.make_shape(shape='SQUARE', size_x=30.0, size_y=30.0,
                              height=10.0, walls=2, out_dir=_tmp, version=1)
    sq_tx, sinfo = T.apply_texture(sq_src, out_dir=_tmp, mode='BUMPS',
                                   bump_pattern='GRID', bump_scale=10.0,
                                   zsize=5.0, bump_amp=0.3)
    sq_lines = open(sq_tx).read().splitlines()
    z0_bad = sum(1 for ln in sq_lines if 'Z0.000' in ln)
    e_in = sum(float(m.group(1)) for ln in open(sq_src) if ln.startswith('G1 ')
               for m in [re.search(r'E([-\d.]+)', ln)] if m and float(m.group(1)) > 0)
    e_out = sum(float(m.group(1)) for ln in sq_lines if ln.startswith('G1 ')
                for m in [re.search(r'E([-\d.]+)', ln)] if m and float(m.group(1)) > 0)
    check('9c _MergeWriter keine Z0.000 & E-Erhaltung',
          z0_bad == 0 and abs(e_out - e_in) / max(1.0, e_in) < 0.002,
          '(Z0.000=%d, E_ratio=%.5f, merged=%d)' % (z0_bad, e_out / e_in, sinfo['merged_segments']))
finally:
    shutil.rmtree(_tmp, ignore_errors=True)

# ---- 7b. Engine + Caller + LCD Signaturen ----
r2_post = open(os.path.join(ROOT, 'tools', 'r2_postproc.py'), encoding='utf-8').read()
r2_next = open(os.path.join(ROOT, 'tools', 'r2_postproc_next.py'), encoding='utf-8').read()
lcd = open(os.path.join(ROOT, 'menus', 'lcd_menues.cfg'), encoding='utf-8').read()
_sig_scale = str(_insp.signature(PP.apply_scale))
check('7b apply_scale Signatur (mid_x/mid_y/pos/curve)',
      all(k in _sig_scale for k in ('scale_xy_mid_x', 'scale_xy_mid_y',
                                    'scale_xy_mid_pos', 'scale_xy_curve')),
      _sig_scale)
check('7c Caller und Legacy-Shim synchron',
      all(k in r2_post for k in (
          'scale_xy_mid_x', 'scale_xy_mid_y', 'scale_xy_mid_pos', 'scale_xy_curve'))
      and 'R2_POSTPROC_COMPAT_SHIM = 1' in r2_next
      and "exec(_compat_loader.get_code('r2_postproc'), globals())" in r2_next,
      '(4 Parameter im kanonischen Caller; Legacy-Shim lädt dieselbe Engine)')
check('7d LCD __scale Menü mid_x/mid_y/pos/mid_curve',
      all(k in lcd and k in r2_post for k in (
          'scale_xy_mid_x', 'scale_xy_mid_y',
          'scale_xy_mid_pos', 'scale_xy_mid_curve')),
      '(__scale Menü + Watcher vollständig)')

# ---- 8. Parität cfg == Engine (113 Muster) ----
cfg = open(os.path.join(ROOT, 'macros', '17_generator.cfg'), encoding='utf-8').read()


def get_cfg(key):
    m = re.search(r'variable_%s: (\[.*?\])\n' % key, cfg, re.S)
    return ast.literal_eval(m.group(1)) if m else []


names = get_cfg('tx_names')
codes = get_cfg('tx_codes')
descs = get_cfg('tx_descs')
check('8a cfg codes == Engine PATTERN_NAMES', codes == list(T.PATTERN_NAMES),
      '(%d cfg == %d engine)' % (len(codes), len(T.PATTERN_NAMES)))
check('8b cfg names/codes/descs Parität == 113',
      len(names) == len(codes) == len(descs) == len(T.PATTERN_NAMES) == 113,
      '(%d/%d/%d)' % (len(names), len(codes), len(descs)))

# ---- summary ----
print('\n'.join(results))
print('\n==== %d passed, %d failed ====' % (PASS, FAIL))
sys.exit(0 if FAIL == 0 else 1)
