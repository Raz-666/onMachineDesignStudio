#!/usr/bin/env python3
"""LEGO set -> arranged plates -> G-code (Bricks > Sets).

Input : lego/stl/<set>/teileliste.csv + one STL per part kind (<teil>_x<n>.stl)
        written by tools/lego.py (already scaled for fit, LDraw geometry).
Output: one G-code file per build plate in the gcodes folder:
        Set-<set>_Platte<n>of<m>.gcode

Each part instance is packed onto the plate (r2_plate_layout), sliced layer by
layer with the existing section() of r2_bricks_gcode (exact cross-sections of
the LDraw triangles), printed as two perimeters plus a solid core.

Not done here (by design, same as the bricks path): heating, homing, print
start. The printer's own start macro does that. Nothing is started.
"""
import argparse
import csv
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FIL_D = 1.75
LINE_W_FACTOR = 1.05          # line width = nozzle * factor
PERIMETERS = 2
GAP_MM = 1.0                  # spacing between parts on the plate
MARGIN_MM = 6.0


def read_stl(path):
    import struct
    data = Path(path).read_bytes()
    if data[:5] == b'solid' and b'facet' in data[:300]:
        tris, cur = [], []
        for line in data.decode('utf-8', 'replace').splitlines():
            t = line.strip().split()
            if t and t[0] == 'vertex':
                cur.append(tuple(float(v) for v in t[1:4]))
                if len(cur) == 3:
                    tris.append(tuple(cur))
                    cur = []
        return tris
    n = struct.unpack_from('<I', data, 80)[0]
    tris = []
    for i in range(n):
        v = struct.unpack_from('<12f', data, 84 + i * 50)
        tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
    return tris


def read_parts(set_dir):
    """[(name, count, triangles)] from teileliste.csv."""
    rows = list(csv.DictReader(open(Path(set_dir) / 'teileliste.csv', encoding='utf-8-sig'),
                               delimiter=';'))
    parts = []
    for r in rows:
        f = Path(set_dir) / r['Datei']
        if not f.is_file():
            raise FileNotFoundError('Teil fehlt: %s' % f.name)
        parts.append((r['Teilenummer'], int(r['Anzahl']), read_stl(f)))
    if not parts:
        raise ValueError('teileliste.csv ist leer')
    return parts


def bbox(tris):
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    return min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)


def place(tris, x0, y0, z0, dx, dy):
    """Move triangles so the part's min corner sits at (dx, dy), base at z0."""
    return [tuple((p[0] - x0 + dx, p[1] - y0 + dy, p[2] - z0) for p in t) for t in tris]


def section_evenodd(tris, z):
    """Cross-section by even-odd nesting. Works when face orientation is mixed,
    which the strict section() rejects. Needs a closed (repaired) mesh."""
    from shapely.geometry import LineString, Polygon, MultiPolygon
    from shapely.ops import unary_union, polygonize
    zz = z + 1e-7
    segs = []
    for tri in tris:
        pts = []
        for p, q in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            if (p[2] - zz) * (q[2] - zz) < 0:
                t = (zz - p[2]) / (q[2] - p[2])
                pts.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        if len(pts) == 2 and pts[0] != pts[1]:
            segs.append(LineString(pts))
    if not segs:
        return Polygon()
    faces = sorted(polygonize(unary_union(segs)), key=lambda g: -g.area)
    if not faces:
        return Polygon()
    depth = []
    for f in faces:
        rp = f.representative_point()
        depth.append(sum(1 for g in faces if g.area > f.area and g.contains(rp)))
    solids = []
    for f, d in zip(faces, depth):
        if d % 2:
            continue
        holes = [g for g, e in zip(faces, depth) if e == d + 1 and g.area < f.area and f.contains(g)]
        solids.append(f.difference(unary_union(holes)) if holes else f)
    if not solids:
        return Polygon()
    return unary_union(solids)


def section_winding(tris, z, res=0.2):
    """Volumetric cross-section from the generalized winding number, computed
    per raster row from the plane's cut segments. Works on open or inconsistently
    oriented LDraw shells that the exact sections refuse. Accuracy about one
    raster cell (res mm). Returns an empty Polygon if nothing is inside."""
    try:
        import numpy as np
    except ImportError:
        raise RuntimeError('NumPy fehlt: sudo apt install python3-numpy')
    from shapely.geometry import box, Polygon
    from shapely.ops import unary_union
    T = np.asarray(tris, float)
    d = T[:, :, 2] - z
    keep = (d.min(1) <= 0) & (d.max(1) > 0)
    T = T[keep]; d = d[keep]
    x0, y0, _, x1, y1, _ = bbox(tris)
    xs = np.arange(x0 + res / 2, x1, res)
    ys = np.arange(y0 + res / 2, y1, res)
    if len(T) == 0 or len(xs) == 0 or len(ys) == 0:
        return Polygon()
    # Edge crossings: exactly two per triangle that straddles the plane.
    pts = np.zeros((len(T), 3, 2))
    msk = np.zeros((len(T), 3), bool)
    for k, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
        c = (d[:, i] > 0) != (d[:, j] > 0)
        t = np.where(c, d[:, i] / np.where(c, d[:, i] - d[:, j], 1.0), 0.0)
        pts[:, k] = T[:, i, :2] + t[:, None] * (T[:, j, :2] - T[:, i, :2])
        msk[:, k] = c
    two = msk.sum(1) == 2
    seg = pts[two][msk[two]].reshape(-1, 2, 2)
    P, Q = seg[:, 0], seg[:, 1]
    n = np.cross(T[two, 1] - T[two, 0], T[two, 2] - T[two, 0])
    w = np.sign(n[:, 0])
    ymin = np.minimum(P[:, 1], Q[:, 1]); ymax = np.maximum(P[:, 1], Q[:, 1])
    boxes = []
    for y in ys:
        m = (ymin <= y) & (y < ymax)
        if not m.any():
            continue
        Pm, Qm = P[m], Q[m]
        t = (y - Pm[:, 1]) / (Qm[:, 1] - Pm[:, 1])
        xc = Pm[:, 0] + t * (Qm[:, 0] - Pm[:, 0])
        order = np.argsort(xc)
        xc = xc[order]; wc = w[m][order]
        # Winding at x = sum of crossing weights strictly to the right of x.
        suffix = np.concatenate([np.cumsum(wc[::-1])[::-1], [0.0]])
        W = suffix[np.searchsorted(xc, xs, side='right')]
        inside = np.abs(W) > 0.5
        i = 0; nx = len(xs)
        while i < nx:
            if inside[i]:
                k = i
                while k < nx and inside[k]:
                    k += 1
                boxes.append(box(xs[i] - res / 2, y - res / 2, xs[k - 1] + res / 2, y + res / 2))
                i = k
            else:
                i += 1
    if not boxes:
        return Polygon()
    return unary_union(boxes).buffer(0.01, join_style=2).buffer(-0.01, join_style=2)


_LAYER_CACHE = {}


def slice_cached(tris, layer_h, nozzle, line_w, mode):
    """Layers of one part shape, cached by shape. Translation-invariant: the
    shape is normalized to its lower-left corner, so identical parts placed at
    different positions reuse the same work. Returns [(z, paths)] in absolute
    coordinates."""
    import hashlib
    x0 = min(p[0] for t in tris for p in t)
    y0 = min(p[1] for t in tris for p in t)
    norm = [tuple((p[0] - x0, p[1] - y0, p[2]) for p in t) for t in tris]
    digest = hashlib.sha1(repr([tuple(round(c, 4) for p in t for c in p) for t in norm]).encode()).hexdigest()
    key = (digest, mode, round(layer_h, 4), round(nozzle, 4))
    if key not in _LAYER_CACHE:
        _LAYER_CACHE[key] = list(slice_part(norm, layer_h, nozzle, line_w, mode))
    return [(z, [[(x + x0, y + y0) for x, y in path] for path in paths])
            for z, paths in _LAYER_CACHE[key]]


def slice_part(tris, layer_h, nozzle, line_w, mode='strict'):
    """Yield (z, [paths]) per layer. paths = closed rings (perimeters) + hatch."""
    from r2_bricks_gcode import section, hatch, geometry_api
    from r2_catalog import CatalogError
    Polygon, LineString, MultiPolygon, box, union = geometry_api()
    _, _, zmin, _, _, zmax = bbox(tris)
    z = layer_h / 2.0
    step = layer_h
    while z < zmax:
        if mode == 'winding':
            geom = section_winding(tris, z)
        elif mode == 'evenodd':
            geom = section_evenodd(tris, z)
        else:
            try:
                geom = section(tris, z)
            except CatalogError:
                # strict section refuses groups over its edge budget or open
                # contours; even-odd gives the same geometry for closed meshes
                geom = section_evenodd(tris, z)
        if not geom.is_empty:
            polys = [geom] if geom.geom_type == 'Polygon' else list(getattr(geom, 'geoms', []))
            paths = []
            core = []
            for poly in polys:
                if poly.is_empty or poly.area < 1e-3:
                    continue
                ring_src = poly
                for k in range(PERIMETERS):
                    inset = ring_src.buffer(-line_w * (k + 0.5), join_style=2)
                    if inset.is_empty:
                        break
                    for g in ([inset] if inset.geom_type == 'Polygon' else list(inset.geoms)):
                        paths.append(list(g.exterior.coords))
                        for hole in g.interiors:
                            paths.append(list(hole.coords))
                core_geom = ring_src.buffer(-line_w * PERIMETERS, join_style=2)
                if not core_geom.is_empty:
                    core.append(core_geom)
            if core:
                region = union(core)
                # alternate hatch direction per layer for a solid core
                vertical = int(round(z / layer_h)) % 2 == 1
                paths.extend(hatch(region, line_w * 0.9, vertical=vertical))
            if paths:
                yield z, paths
        z += step


def pack_items(items, bed):
    from r2_plate_layout import pack_rectangles
    return pack_rectangles(items, bed, margin=MARGIN_MM, gap=GAP_MM)


def rot_z(tris, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [tuple((p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]) for p in t) for t in tris]


def orient_for_bed(tris, bed):
    """Pick the rotation (0, 90 or +-45 deg around Z) that fits the usable plate.

    Long thin parts (e.g. 255 mm stems) do not fit axis-aligned on a 220 mm
    plate but fit diagonally. Returns (triangles, footprint_w, footprint_h, deg).
    """
    usable = min(bed[2] - bed[0], bed[3] - bed[1]) - 2 * MARGIN_MM
    best = None
    for deg in (0, 45, -45):
        t = rot_z(tris, deg) if deg else tris
        x0, y0, z0, x1, y1, z1 = bbox(t)
        w, h = x1 - x0, y1 - y0
        if max(w, h) <= usable and min(w, h) <= usable:
            if best is None or w * h < best[1] * best[2]:
                best = (t, w, h, deg)
    if best is None:
        raise ValueError('Teil passt in keiner Ausrichtung auf die Platte (%.0f mm nutzbar)' % usable)
    return best


def group_copies(oriented, deg, count, bed):
    """Stack parallel copies of a diagonal part into one plate item.

    Sticks at 45 deg lie side by side along their perpendicular, so many fit
    in one band instead of one per plate. Returns (k, triangles, w, h).
    """
    usable = min(bed[2] - bed[0], bed[3] - bed[1]) - 2 * MARGIN_MM
    ang = math.radians(deg)
    perp = (-math.sin(ang), math.cos(ang))
    proj = [p[0] * perp[0] + p[1] * perp[1] for t in oriented for p in t]
    pitch = (max(proj) - min(proj)) + GAP_MM
    best = None
    for k in range(1, count + 1):
        group = []
        for i in range(k):
            dx, dy = perp[0] * pitch * i, perp[1] * pitch * i
            group += [tuple((p[0] + dx, p[1] + dy, p[2]) for p in t) for t in oriented]
        x0, y0, z0, x1, y1, z1 = bbox(group)
        if max(x1 - x0, y1 - y0) > usable or min(x1 - x0, y1 - y0) > usable:
            break
        best = (k, group, x1 - x0, y1 - y0)
    if best is None:
        raise ValueError('Diagonales Teil passt nicht als Gruppe auf die Platte')
    return best


def prepare_part(tris):
    """(triangles, mode) or None. mode: 'strict' | 'evenodd'. Tries the exact
    section first, then a pymeshfix-repaired copy, then the even-odd section."""
    from r2_catalog import CatalogError
    # Slicing starts at z = layer/2 and runs up. Parts that sit below z = 0 in
    # LDraw space would yield no layers and look unsliceable (or, partly below,
    # skip their lower layers silently). Put the base on z = 0 first - the same
    # shift place() applies to every part before G-code is written.
    zfloor = min(p[2] for t in tris for p in t)
    tris = [tuple((p[0], p[1], p[2] - zfloor) for p in t) for t in tris]
    def sliceable(t, mode):
        """True only if every layer between the part's bottom and top has a
        closed cross-section. A missing layer would be a silent hole."""
        try:
            zs = [z for z, _ in slice_cached(t, 0.2, 0.4, 0.42, mode)]
        except (CatalogError, ValueError):
            return False
        if not zs:
            return False
        return all(abs((b - a) - 0.2) < 1e-6 for a, b in zip(zs, zs[1:]))
    # The original mesh first: pymeshfix can collapse small parts to a sliver.
    if sliceable(tris, 'strict'):
        return tris, 'strict'
    if sliceable(tris, 'evenodd'):
        return tris, 'evenodd'
    if sliceable(tris, 'winding'):
        return tris, 'winding'
    repaired = repair_closed(tris)
    if repaired is None:
        return None
    if sliceable(repaired, 'strict'):
        return repaired, 'strict'
    if sliceable(repaired, 'evenodd'):
        return repaired, 'evenodd'
    return None


def repair_closed(tris):
    """Close a broken LDraw shell with pymeshfix. None if unavailable or empty."""
    try:
        import numpy as np
        import pymeshfix
    except ImportError:
        return None
    verts, index, faces = {}, [], []
    for t in tris:
        ids = []
        for p in t:
            k = tuple(round(c, 5) for c in p)
            if k not in verts:
                verts[k] = len(verts)
            ids.append(verts[k])
        if len(set(ids)) == 3:
            faces.append(ids)
    if not faces:
        return None
    V = np.array(list(verts.keys()), float)
    F = np.array(faces, int)
    try:
        Vf, Ff = pymeshfix.clean_from_arrays(V, F)
    except Exception:
        return None
    if len(Ff) == 0:
        return None
    return [tuple(tuple(float(c) for c in Vf[i]) for i in f) for f in Ff]


def plan_plates(parts, bed):
    """Return (plates, skipped). Each plate = list of placed parts."""
    instances = []
    skipped = []
    for name, count, tris in parts:
        prepared = prepare_part(tris)
        if prepared is None:
            skipped.append((name, count))
            continue
        ready, mode = prepared
        oriented, w, h, deg = orient_for_bed(ready, bed)
        if deg:
            remaining = count
            while remaining > 0:
                k, group, gw, gh = group_copies(oriented, deg, remaining, bed)
                x0, y0, z0, x1, y1, z1 = bbox(group)
                instances.append(dict(name='%s (x%d)' % (name, k), tris=group, mode=mode,
                                      bb=(x0, y0, z0, x1, y1, z1), w=gw, h=gh, copies=k,
                                      part=name))
                remaining -= k
        else:
            x0, y0, z0, x1, y1, z1 = bbox(oriented)
            for i in range(count):
                instances.append(dict(name=name, tris=oriented, mode=mode, bb=(x0, y0, z0, x1, y1, z1),
                                      w=w, h=h, copies=1, part=name))
    # try to fit everything; split into plates when the bed is full
    plates, rest = [], list(range(len(instances)))
    while rest:
        sub = rest[:]
        while True:
            try:
                placed = pack_items([(instances[i]['w'], instances[i]['h']) for i in sub], bed)
                break
            except ValueError:
                if len(sub) == 1:
                    raise
                sub = sub[:-1]
        plate = []
        placed_idx = [sub[p['index']] for p in placed]
        for p in placed:
            inst = instances[sub[p['index']]]
            x0, y0, z0, x1, y1, z1 = inst['bb']
            dx, dy = p['x'], p['y']
            if p['rotated']:
                # rotate 90 deg around Z before placing
                rot = [tuple((-q[1], q[0], q[2]) for q in t) for t in inst['tris']]
                rx0, ry0, rz0, *_ = bbox(rot)
                moved = place(rot, rx0, ry0, z0, dx, dy)
            else:
                moved = place(inst['tris'], x0, y0, z0, dx, dy)
            plate.append(dict(name=inst['name'], tris=moved, z=z1 - z0, mode=inst['mode'],
                              part=inst['part'], copies=inst['copies']))
        plates.append(plate)
        # Only items that were actually placed are done; the rest stays queued.
        done = set(placed_idx)
        if not done:
            raise RuntimeError('Packen hat kein Teil auf der Platte platziert')
        rest = [i for i in rest if i not in done]
    # Hard check: every requested piece is on a plate or reported as skipped.
    expected, got, lost = {}, {}, {}
    for name, count, _ in parts:
        expected[name] = count
    for plate in plates:
        for item in plate:
            got[item['part']] = got.get(item['part'], 0) + item['copies']
    for name, count in skipped:
        lost[name] = lost.get(name, 0) + count
    for name, count in expected.items():
        if got.get(name, 0) + lost.get(name, 0) != count:
            raise RuntimeError('Teilezahl stimmt nicht: %s erwartet %d, platziert %d, gemeldet %d'
                               % (name, count, got.get(name, 0), lost.get(name, 0)))
    return plates, skipped


def gcode_for_plate(plate, layer_h, nozzle, bed, title):
    """G-code for one plate. Every move without extrusion runs at a safe height
    above the tallest part on the plate, so the nozzle never drags over printed
    parts. Only extrusion moves run at layer height."""
    line_w = nozzle * LINE_W_FACTOR
    area = math.pi * (FIL_D / 2) ** 2
    tallest = max((part['z'] for part in plate), default=0.0)
    safe = min(bed.get('max_z', 100.0), tallest + 5.0)
    lines = [
        '; R2 Bricks > Sets - %s' % title,
        '; Keine Heizung, kein Homing, kein Start: das Start-Makro des Druckers macht das.',
        '; Layer %.2f mm, Duese %.2f mm, Linienbreite %.2f mm, Leerfahrt sicher auf Z%.1f'
        % (layer_h, nozzle, line_w, safe),
        'G21', 'G90', 'M83', 'G92 E0',
        'G1 Z%.3f F3000' % safe,
    ]
    e = 0.0
    for part_no, part in enumerate(plate, 1):
        lines.append('; Teil %d: %s' % (part_no, part['name']))
        for z, paths in slice_cached(part['tris'], layer_h, nozzle, line_w, part.get('mode', 'strict')):
            layer_z = z + layer_h / 2.0
            for path in paths:
                if len(path) < 2:
                    continue
                x, y = path[0][0], path[0][1]
                lines.append('G1 Z%.3f F3000' % safe)
                lines.append('G1 X%.3f Y%.3f F6000' % (x, y))
                lines.append('G1 Z%.3f F600' % layer_z)
                for (ax, ay), (bx, by) in zip(path, path[1:]):
                    d = math.dist((ax, ay), (bx, by))
                    if d < 1e-6:
                        continue
                    e += d * layer_h * line_w / area
                    lines.append('G1 X%.3f Y%.3f E%.4f F1800' % (bx, by, e))
    lines.append('G1 Z%.3f F3000' % safe)
    return lines


def build(set_dir, out_dir, set_name, bed=(0, 0, 220, 220), layer_h=0.2, nozzle=0.4,
          max_z=100.0):
    return build_parts(read_parts(set_dir), out_dir, set_name, bed, layer_h, nozzle, max_z)


def build_parts(parts, out_dir, set_name, bed=(0, 0, 220, 220), layer_h=0.2, nozzle=0.4,
                max_z=100.0):
    """parts = [(name, count, triangles)]. Shared by the folder and catalogue paths."""
    if layer_h < 0.08 or layer_h > nozzle * 0.8:
        raise ValueError('Layerhoehe passt nicht zur Duese')
    if not parts:
        raise ValueError('Keine Teile fuer das Set')
    for name, count, tris in parts:
        _, _, _, _, _, z1 = bbox(tris)
        if z1 > max_z:
            raise ValueError('Teil %s ist %.1f mm hoch, Limit %.1f mm' % (name, z1, max_z))
    plates, skipped = plan_plates(parts, bed)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for n, plate in enumerate(plates, 1):
        title = 'Set %s, Platte %d von %d' % (set_name, n, len(plates))
        body = gcode_for_plate(plate, layer_h, nozzle, {'max_z': max_z}, title)
        path = out_dir / ('Set-%s_Platte%dof%d.gcode' % (set_name, n, len(plates)))
        tmp = path.with_suffix('.gcode.tmp')
        tmp.write_text('\n'.join(body) + '\n')
        os.replace(tmp, path)
        files.append((path, sum(item['copies'] for item in plate)))
    return files, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(description='LEGO set -> plates -> G-code')
    ap.add_argument('set_dir', help='Ordner lego/stl/<set>')
    ap.add_argument('--out', required=True, help='Zielordner (gcodes)')
    ap.add_argument('--bed', default='0,0,220,220')
    ap.add_argument('--layer', type=float, default=0.2)
    ap.add_argument('--nozzle', type=float, default=0.4)
    ap.add_argument('--max-z', type=float, default=100.0)
    a = ap.parse_args(argv)
    bed = tuple(float(v) for v in a.bed.split(','))
    name = Path(a.set_dir).name
    files, skipped = build(a.set_dir, a.out, name, bed, a.layer, a.nozzle, a.max_z)
    for path, n in files:
        print('%s  (%d Teile)' % (path, n))
    for part, count in skipped:
        print('NICHT GEDRUCKT: Teil %s (%dx) - Geometrie nicht schliessbar' % (part, count))


if __name__ == '__main__':
    main()
