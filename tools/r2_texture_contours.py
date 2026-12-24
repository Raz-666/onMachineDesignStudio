"""Bounded contour-side index for texture displacement.

A closed wall's signed area supplies its right-normal orientation; containment
of *outer* loops distinguishes a model exterior from a hole. Nearby parallel
inner walls can supply a material-side vote for open contours. Unpaired or ambiguous open contours are left unclassified; a single open
path has no intrinsic material side. The caller must expose that fallback, not claim it is geometric
proof. This is a best-effort geometric prepass, not a slicer or collision test.
"""
import math


def _contains(poly, p):
    x, y = p
    inside = False
    x0, y0 = poly[-1]
    for x1, y1 in poly:
        if (y1 > y) != (y0 > y):
            cut = x1 + (y - y1) * (x0 - x1) / (y0 - y1)
            if x < cut:
                inside = not inside
        x0, y0 = x1, y1
    return inside


def contour_sides(path, parse_move, parse_arc, arc_points, outer, inner,
                  type_re, apply_re, tick=None):
    """Return sorted (first line, last line, sign) and ambiguous path count.

    Limits apply per layer as well as to the final index. Arcs are sampled by
    the same geometry helper used for emission. This intentionally declines
    XYZ-relative runs rather than inventing a contour from relative points.
    """
    spans, group, run = [], [], None
    ambiguous = 0
    point_count = 0
    group_overflow = False
    x = y = z = None
    abs_xyz = True
    abs_e = True
    ep = 0.0
    kind = ''

    def finish_run():
        nonlocal run, point_count, group_overflow, ambiguous
        if run is None:
            return
        points = run['points']
        if len(points) >= 2 and run['length'] > 0.1:
            closed = (len(points) >= 4 and run['length'] > 1.0 and
                      math.hypot(points[-1][0] - points[0][0],
                                 points[-1][1] - points[0][1]) <= 0.25)
            area = (sum(a[0] * b[1] - b[0] * a[1]
                        for a, b in zip(points, points[1:] + points[:1]))
                    if closed else 0.0)
            run['area'] = area
            run['closed'] = closed and abs(area) > 0.01
            if len(group) < 256 and point_count + len(points) <= 50000:
                group.append(run)
                point_count += len(points)
            else:
                group_overflow = True
                ambiguous += 1
        else:
            ambiguous += 1
        run = None

    def finish_group():
        nonlocal group, point_count, group_overflow, ambiguous
        finish_run()
        if group_overflow:
            ambiguous += len(group)
        else:
            surfaces = [c for c in group if c['kind'] == 'outer']
            inners = [c for c in group if c['kind'] == 'inner']

            def probe(c):
                # Longest segment avoids unstable normals on tiny seam moves.
                pts = c['points']
                a, b = max(zip(pts, pts[1:]),
                           key=lambda ab: (ab[1][0]-ab[0][0])**2 + (ab[1][1]-ab[0][1])**2)
                dx, dy = b[0]-a[0], b[1]-a[1]
                length = math.hypot(dx, dy)
                return ((a[0]+b[0])/2, (a[1]+b[1])/2, dy/length, -dx/length) if length else None

            def closest(px, py, paths):
                best = None
                for other in paths:
                    pts = other['points']
                    for a, b in zip(pts, pts[1:]):
                        dx, dy = b[0]-a[0], b[1]-a[1]
                        d2 = dx*dx + dy*dy
                        if d2 <= 1e-12:
                            continue
                        t = max(0., min(1., ((px-a[0])*dx + (py-a[1])*dy)/d2))
                        qx, qy = a[0]+t*dx, a[1]+t*dy
                        dist = (px-qx)**2 + (py-qy)**2
                        if best is None or dist < best[0]:
                            length = math.sqrt(d2)
                            best = (dist, other, qx, qy, dy/length, -dx/length)
                return best

            for c in surfaces:
                if c['closed']:
                    probe_pt = c['points'][0]
                    nesting = sum(1 for o in surfaces if o is not c and o['closed'] and
                                  abs(o['area']) > abs(c['area']) and _contains(o['points'], probe_pt))
                    c['side'] = (1.0 if c['area'] > 0 else -1.0) * (-1.0 if nesting % 2 else 1.0)
                else:
                    # An open surface has no polygon interior. A nearby inner
                    # wall can supply a material-side vote; otherwise leave it
                    # ambiguous (never invent material from the global centroid).
                    p = probe(c)
                    hit = closest(p[0], p[1], inners) if p else None
                    if hit and 0.0025 <= hit[0] <= 16.0:
                        dot = (hit[2]-p[0])*p[2] + (hit[3]-p[1])*p[3]
                        if abs(dot) >= 0.2 * math.sqrt(hit[0]):
                            c['side'] = -1.0 if dot > 0 else 1.0
            for c in inners:
                p = probe(c)
                hit = closest(p[0], p[1], [o for o in surfaces if 'side' in o]) if p else None
                if hit and hit[0] <= 64.0:
                    dot = p[2]*hit[4] + p[3]*hit[5]
                    if abs(dot) >= 0.3:
                        c['side'] = hit[1]['side'] * (1.0 if dot > 0 else -1.0)
            for c in group:
                if 'side' not in c:
                    ambiguous += 1
                    continue
                if len(spans) >= 100000:
                    raise ValueError('texture contour index exceeds 100000 paths')
                spans.append((c['first'], c['last'], c['side']))
        group, point_count, group_overflow = [], 0, False

    with open(path, errors='replace') as source:
        for index, raw in enumerate(source):
            if tick and index % 2048 == 0:
                tick()
            line = raw.strip()
            if line.startswith(';LAYER_CHANGE') or line.split(';', 1)[0].strip() == 'LAYER_MARK' or line.startswith(('EXCLUDE_OBJECT_START ', 'EXCLUDE_OBJECT_END ')):
                finish_group()
                continue
            match = type_re.match(line) or apply_re.match(line)
            if match:
                finish_run()
                name = match.group(1).strip().lower()
                kind = 'outer' if outer(name) else ('inner' if inner(name) else '')
                continue
            code = line.split(';', 1)[0].strip().upper()
            if code in ('G90', 'G91', 'M82', 'M83'):
                if code == 'G90': abs_xyz = True
                if code == 'G91': abs_xyz = False
                if code == 'M82': abs_e = True
                if code == 'M83': abs_e = False
                continue
            if code.startswith('G92'):
                e = parse_move('G1 ' + code[3:])
                if e and e[4] is not None:
                    ep = e[4]
                if any(c in code[3:] for c in 'XYZ'):
                    finish_group()
                    x = y = z = None
                continue
            move = parse_move(line)
            arc = None if move else parse_arc(line)
            if not move and not arc:
                continue
            xx, yy, zz = (move[1:4] if move else arc[1:4])
            e = move[4] if move else arc[7]
            delta = None if e is None else (e if not abs_xyz or not abs_e else e - ep)
            if e is not None:
                ep = ep + e if not abs_xyz or not abs_e else e
            if not abs_xyz:
                finish_group()
                x = y = z = None
                continue
            nx, ny = (xx if xx is not None else x), (yy if yy is not None else y)
            nz = zz if zz is not None else z
            depositing = kind and delta is not None and delta > 0.0001 and x is not None and y is not None and nx is not None and ny is not None and (xx is not None or yy is not None or arc is not None)
            if not depositing:
                if (xx is not None or yy is not None):
                    finish_run()
                if zz is not None and z is not None and abs(zz-z) > 0.05:
                    finish_group()
                x, y, z = nx, ny, nz
                continue
            points = [(nx, ny)]
            if arc:
                points = arc_points(x, y, nx, ny, arc[4], arc[5], arc[6], cw=arc[0] == 'G2') or []
                if not points:
                    finish_run()
                    ambiguous += 1
                    x, y, z = nx, ny, nz
                    continue
            if run is None:
                run = {'kind': kind, 'first': index, 'last': index, 'points': [(x, y)],
                       'length': 0., 'z0': z}
            if len(run['points']) + len(points) > 50000:
                group_overflow = True
                finish_run()
                x, y, z = nx, ny, nz
                continue
            for p in points:
                prev = run['points'][-1]
                run['length'] += math.hypot(p[0]-prev[0], p[1]-prev[1])
                run['points'].append(p)
            run['last'] = index
            # Continuous vase paths can complete a revolution without a travel
            # or layer comment. Close only near their own seam; open contours
            # otherwise remain ambiguous rather than using aggregate winding.
            if (len(run['points']) >= 4 and run['length'] > 1.0 and
                    math.hypot(nx-run['points'][0][0], ny-run['points'][0][1]) <= 0.15):
                spiral = z is not None and run['z0'] is not None and abs(z-run['z0']) > 0.03
                finish_run()
                if spiral:
                    finish_group()
            x, y, z = nx, ny, nz
    finish_group()
    spans.sort()
    return spans, ambiguous
