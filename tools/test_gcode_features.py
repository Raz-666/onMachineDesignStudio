"""Selbsttest mit einem Mini-Slicer: erzeugt G-Code mit bekannter Wahrheit und prüft die Blind-Erkennung.
ACHTUNG: synthetische Testteile - ersetzt keine Prüfung mit echten Slicer-Dateien."""
import math, os, tempfile
from gcode_features import analyze, evaluate, train

H, W = 0.2, 0.45
S = W - H * (1 - math.pi / 4)
SPEED = {"Skirt": 30, "Brim": 30, "Outer wall": 40, "Inner wall": 60, "Sparse infill": 100,
         "Internal solid infill": 80, "Top surface": 35, "Bottom surface": 45, "Bridge": 30,
         "Overhang wall": 25, "Support": 50, "Support interface": 36, "Ironing": 20}

class Out:
    def __init__(s, cura=False, volumetric=False, dia=1.75, same=False):
        s.cura, s.vol, s.dia, s.same = cura, volumetric, dia, same
        s.l = ["G21", "G90", "M82" if cura else "M83"] + ([f"M200 D{dia}"] if volumetric else []) + ["G92 E0"]
        s.e, s.pos, s.tag, s.k = 0.0, (0, 0), None, 0
    def path(s, pts, tag, flow=1.0, w=W):
        if math.dist(s.pos, pts[0]) > 0.05:
            s.l.append(f"{'G0' if s.cura else 'G1'} F9000 X{pts[0][0]:.3f} Y{pts[0][1]:.3f}")
        if tag != s.tag:
            s.l.append(";TYPE:" + tag); s.tag = tag
        v = 20 if s.k == 0 else (50 if s.same else SPEED[tag])
        s.l.append(f"G1 F{v*60}")
        area = ((w - H) * H + math.pi * (H / 2) ** 2) * flow
        prev = pts[0]
        for p in pts[1:]:
            e = area * math.dist(prev, p) / (1 if s.vol else math.pi * s.dia ** 2 / 4)
            s.e += e
            s.l.append(f"G1 X{p[0]:.3f} Y{p[1]:.3f} E{s.e if s.cura else e:.5f}")
            prev = p
        s.pos = prev

def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

def circ(cx, cy, r, n=64):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

def loop(c, gap=0.12):
    a, b = c[-1], c[0]
    d = math.dist(a, b)
    return c + [(b[0] + (a[0] - b[0]) * gap / d, b[1] + (a[1] - b[1]) * gap / d)]

def scan(contours, ang, sp):
    ca, sa = math.cos(ang), math.sin(ang)
    rot = [[(x * ca + y * sa, -x * sa + y * ca) for x, y in c] for c in contours]
    ys = [y for c in rot for _, y in c]
    y, segs, flip = min(ys) + sp / 2, [], False
    while y < max(ys):
        xs = sorted(x0 + (y - y0) / (y1 - y0) * (x1 - x0) for c in rot
                    for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1]) if (y0 > y) != (y1 > y))
        row = [[(xs[i], y), (xs[i + 1], y)] for i in range(0, len(xs) - 1, 2) if xs[i + 1] - xs[i] > 0.6]
        if flip:
            row = [r[::-1] for r in row[::-1]]
        segs += row; y += sp; flip = not flip
    return [[(x * ca - y * sa, x * sa + y * ca) for x, y in s] for s in segs]

def fill(o, contours, ang, sp, tag, flow=1.0, w=W):
    chain = []
    for a, b in scan(contours, ang, sp):
        if chain and math.dist(chain[-1], a) < 1.6 * sp:
            chain += [a, b]
        else:
            if chain: o.path(chain, tag, flow, w)
            chain = [a, b]
    if chain: o.path(chain, tag, flow, w)

def walls(o, outer_fn, hole_fn, outer_first, over_x=None):
    order = [0, 1] if outer_first else [1, 0]
    for fn, sign in ((outer_fn, 1), (hole_fn, -1)):
        for n in order:
            pts = loop(fn(sign * (W / 2 + n * S)))
            base = "Outer wall" if n == 0 else "Inner wall"
            if over_x is None or sign < 0:
                o.path(pts, base); continue
            # Überhangteil separat mit eigenem Tempo
            dense = [pts[0]]
            for a, b in zip(pts, pts[1:]):
                if (a[0] - over_x) * (b[0] - over_x) < 0:
                    t = (over_x - a[0]) / (b[0] - a[0]); dense.append((over_x, a[1] + t * (b[1] - a[1])))
                dense.append(b)
            run, cur = [dense[0]], None
            for a, b in zip(dense, dense[1:]):
                t = "Overhang wall" if (a[0] + b[0]) / 2 > over_x else base
                if cur and t != cur:
                    o.path(run, cur); run = [a]
                cur = t; run.append(b)
            o.path(run, cur)

def make(shape="box", outer_first=False, n=20, **kw):
    o = Out(**kw)
    bx, by = 60.0, 60.0
    for k in range(n):
        o.k = k
        o.l += [";LAYER_CHANGE", f"G1 Z{(k+1)*H:.3f} F9000"]
        if shape == "box":
            x1 = bx + (38 if k >= 15 else 30)
            outer = lambda d, x1=x1: rect(bx + d, by + d, x1 - d, by + 30 - d)
            hole = lambda d: circ(bx + 15, by + 15, 6 - d)          # d<0 -> Radius wächst
            if k < 14:
                area = [rect(bx + 31.8, by + 1, bx + 37.6, by + 29)]
                if k >= 12: fill(o, area, 0, S, "Support interface")
                else: fill(o, area, math.pi / 2, 2.5, "Support")
        else:
            outer = lambda d: circ(bx + 18, by + 18, 18 - d)
            hole = lambda d: rect(bx + 13 + d, by + 13 + d, bx + 23 - d, by + 23 - d)
        if k == 0:
            if shape == "box":
                for j in (1, 0):
                    o.path(loop(rect(bx - 5 - j * S, by - 5 - j * S, bx + 43 + j * S, by + 35 + j * S)), "Skirt")
            else:
                for j in (1, 0): o.path(loop(circ(bx + 18, by + 18, 24 + j * S)), "Skirt")
            for j in (3, 2, 1): o.path(loop(outer(W / 2 - j * S)), "Brim")
        walls(o, outer, hole, outer_first, bx + 30.4 if shape == "box" and k == 15 else None)
        d = W / 2 + 1.85 * S
        region = [outer(d), hole(-d)]
        ang = math.pi / 4 if k % 2 else 3 * math.pi / 4
        if k == 0: fill(o, region, ang, S, "Bottom surface")
        elif k < 3: fill(o, region, ang, S, "Internal solid infill")
        elif k < n - 5 or (k == n - 5 and shape != "box"):
            for a in (math.pi / 4, 3 * math.pi / 4): fill(o, region, a, 2 * S / 0.2, "Sparse infill")
        elif k == n - 5:
            inner = [rect(bx + d, by + d, bx + 30, by + 30 - d), hole(-d)]
            for a in (math.pi / 4, 3 * math.pi / 4): fill(o, inner, a, 2 * S / 0.2, "Sparse infill")
            fill(o, [rect(bx + 30.2, by + d, bx + 38 - d, by + 30 - d)], 0, S, "Bridge")
        elif k < n - 1: fill(o, region, ang, S, "Internal solid infill")
        else:
            fill(o, region, ang, S, "Top surface")
            fill(o, region, ang + math.pi / 2, 0.1, "Ironing", flow=1.0, w=0.075)
    return o.l

VARIANTS = {
    "box_innen_zuerst": dict(),
    "box_aussen_zuerst_curastil": dict(outer_first=True, cura=True),
    "zylinder_volumetrisch": dict(shape="cyl", volumetric=True),
    "box_2.85mm_ohne_Angabe": dict(dia=2.85),
    "box_ueberall_gleiches_Tempo": dict(same=True),
}

if __name__ == "__main__":
    d = tempfile.mkdtemp()
    files = {}
    for name, kw in VARIANTS.items():
        files[name] = os.path.join(d, name + ".gcode")
        open(files[name], "w").write("\n".join(make(**kw)))
    for name, fn in files.items():
        r = evaluate(fn)
        print(f"{name:32s} {r['genauigkeit']*100:5.1f} %", r["warnungen"] or "")
        print("    ", r["je_feature"])
        print("    Fehler (wahr, erkannt, mm):", r["verwechslungen_mm"][:6])
