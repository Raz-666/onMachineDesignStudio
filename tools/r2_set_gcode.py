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


def slice_part(tris, layer_h, nozzle, line_w):
    """Yield (z, [paths]) per layer. paths = closed rings (perimeters) + hatch."""
    from r2_bricks_gcode import section, hatch, geometry_api
    Polygon, LineString, MultiPolygon, box, union = geometry_api()
    _, _, zmin, _, _, zmax = bbox(tris)
    z = layer_h / 2.0
    step = layer_h
    while z < zmax:
        geom = section(tris, z)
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
    """Return sliceable triangles, repaired if needed, or None (named in report)."""
    from r2_catalog import CatalogError
    from r2_bricks_mesh_seams import repair
    try:
        for _ in slice_part(tris, 0.2, 0.4, 0.42):   # every layer must close
            pass
        return tris
    except CatalogError:
        pass
    try:
        fixed = repair(tris, lambda: None)
        mesh = fixed[0] if isinstance(fixed, tuple) else fixed
        for _ in slice_part(mesh, 0.2, 0.4, 0.42):
            pass
        return mesh
    except CatalogError:
        return None


def plan_plates(parts, bed):
    """Return (plates, skipped). Each plate = list of placed parts."""
    instances = []
    skipped = []
    for name, count, tris in parts:
        ready = prepare_part(tris)
        if ready is None:
            skipped.append((name, count))
            continue
        oriented, w, h, deg = orient_for_bed(ready, bed)
        if deg:
            remaining = count
            while remaining > 0:
                k, group, gw, gh = group_copies(oriented, deg, remaining, bed)
                x0, y0, z0, x1, y1, z1 = bbox(group)
                instances.append(dict(name='%s (x%d)' % (name, k), tris=group,
                                      bb=(x0, y0, z0, x1, y1, z1), w=gw, h=gh))
                remaining -= k
        else:
            x0, y0, z0, x1, y1, z1 = bbox(oriented)
            for i in range(count):
                instances.append(dict(name=name, tris=oriented, bb=(x0, y0, z0, x1, y1, z1),
                                      w=w, h=h))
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
            plate.append(dict(name=inst['name'], tris=moved, z=z1 - z0))
        plates.append(plate)
        done = set(sub)
        rest = [i for i in rest if i not in done]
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
        for z, paths in slice_part(part['tris'], layer_h, nozzle, line_w):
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
    if layer_h < 0.08 or layer_h > nozzle * 0.8:
        raise ValueError('Layerhoehe passt nicht zur Duese')
    parts = read_parts(set_dir)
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
        files.append((path, len(plate)))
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
