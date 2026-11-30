#!/usr/bin/env python3
"""R287: numeric banding analysis - radial displacement per Z band around object centroid."""
import math
import os
import re
import shutil
import sys
import tempfile


def analyze(src):
    moves = []
    x = y = z = 0.0
    e = 0.0
    emode = True
    cur_z = 0.0
    xre = re.compile(r'X([-\d.]+)')
    yre = re.compile(r'Y([-\d.]+)')
    zre = re.compile(r'Z([-\d.]+)')
    ere = re.compile(r'E([-\d.]+)')
    for ln in open(src, errors='replace'):
        s = ln.strip()
        if s.startswith(';'):
            m = re.search(r'Z:([-\d.]+)', s)
            if m:
                cur_z = float(m.group(1))
            continue
        if s.startswith('M82'):
            emode = True
            continue
        if s.startswith('M83'):
            emode = False
            continue
        if s.startswith('G0') or s.startswith('G1'):
            nx, ny, nz, ne = x, y, z, e
            m = xre.search(s)
            if m:
                nx = float(m.group(1))
            m = yre.search(s)
            if m:
                ny = float(m.group(1))
            m = zre.search(s)
            if m:
                nz = float(m.group(1))
                cur_z = nz
            me = ere.search(s)
            if me:
                ne = float(me.group(1))
            if s.startswith('G1') and me is not None:
                if (emode and ne > e) or ((not emode) and ne > 0.0):
                    moves.append((cur_z, (x + nx) / 2.0, (y + ny) / 2.0))
            x, y, z, e = nx, ny, nz, ne

    cx = sum(m[1] for m in moves) / len(moves)
    cy = sum(m[2] for m in moves) / len(moves)
    zs = [m[0] for m in moves]
    zmin, zmax = min(zs), max(zs)
    N = 100
    band = max(1e-6, (zmax - zmin) / N)
    prof = []
    for i in range(N):
        za = zmin + i * band
        zb = za + band
        rad = [math.hypot(m[1] - cx, m[2] - cy)
               for m in moves if za <= m[0] < zb]
        if rad:
            prof.append((za, sum(rad) / len(rad)))

    print("Centroid=(%.2f, %.2f), extruding moves=%d, Z=%.2f..%.2f"
          % (cx, cy, len(moves), zmin, zmax))
    vals = [r for _, r in prof]
    diffs = [abs(b - a) for a, b in zip(vals, vals[1:])]
    print("Band-to-band radial step: mean=%.4f mm, max=%.4f mm"
          % (sum(diffs) / len(diffs), max(diffs)))
    return prof


if __name__ == '__main__':
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        analyze(sys.argv[1])
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, here)
        import r2_postproc as pp
        import r2_texture as T
        td = tempfile.mkdtemp(prefix='r287_band_')
        try:
            f1, _ = pp.make_shape(shape='CYLINDER', size_x=70.0, size_y=70.0,
                                  corners=8, height=150.0, walls=1, top=0,
                                  out_dir=td, version=2)
            f2, _ = pp.apply_scale(f1, sx=1.0, sy=1.0, sxt=0.65, syt=0.65, out_dir=td)
            f3, _ = pp.apply_twist(f2, deg=-30.0, out_dir=td)
            f4, info = T.apply_texture(f3, out_dir=td, mode='BUMPS',
                                       bump_pattern='WAVES', bump_scale=8.0,
                                       zsize=15.0, bump_amp=0.8)
            assert info['arc_fallback'] == 0, info
            analyze(f4)
        finally:
            shutil.rmtree(td, ignore_errors=True)
