"""r2_imaging 26.37 - die gemeinsame Bild-/Tiefen-/Kontur-Pipeline.

Recherche: docs-notes/RESEARCH-DISPLACEMENT-TIEFENMAPS-KONTUREN.md.
Eine Pipeline fuer ALLE Bild-Generatoren (Schablonen, Colorpic, Litho,
Stempel, Plotter, Textur-MAP): glaetten -> quantisieren -> Konturen ->
Tiefen/Stufen -> Pfade. Regeln aus der Recherche:

- ERST kanten-erhaltend glaetten (Median), DANN quantisieren - nie
  umgekehrt; kein Gauss direkt vor der Kante (macht Rampen/Treppen).
- Anti-Aliasing-Graurnder sind Gift: Levels-Stretch (1%..99%) und
  bewusste Schwellwerte statt Defaults.
- Verpixelung vermeiden: Konturen SUBPIXEL (Marching Squares auf einem
  Coverage-Feld), danach Douglas-Peucker + Kurven-Fitting.
- Mindest-Merkmalsbreite + Splitterfilter (turdsize) - sonst reissen
  Schablonen/Materialien.
- Inseln (O-Mitte) fallen bei Schnitt-Schablonen raus -> Bridging.
- Lithopane: Dicke ueber Beer-Lambert INVERTIERT (exponentiell), nicht
  linear; Gamma erst linearisieren; Levels gegen das Pale-Face-Problem.

Reines Python (kein numpy) - Pi-safe wie der Rest der Engines.
"""
import math

# ---------------------------------------------------------------------------
# Kontrast / Quantisierung
# ---------------------------------------------------------------------------

def levels_stretch(grid, lo_pct=1.0, hi_pct=99.0):
    """Percentile-Stretch (1..99): Ausreisser (schwarze Pupille) komprimieren,
    Nutzkontrast spreizen. Gegen das Pale-Face-Problem der Lithopane."""
    vals = sorted(v for row in grid for v in row)
    if not vals:
        return [list(r) for r in grid]
    n = len(vals)
    lo = vals[max(0, min(n - 1, int(n * lo_pct / 100.0)))]
    hi = vals[max(0, min(n - 1, int(n * hi_pct / 100.0) - 1))]
    if hi <= lo:
        return [list(r) for r in grid]
    inv = 1.0 / (hi - lo)
    out = []
    for row in grid:
        out.append([0.0 if v <= lo else (1.0 if v >= hi
                    else (v - lo) * inv) for v in row])
    return out


def median3(grid):
    """3x3-Median: kanten-erhaltende Rauschentfernung (Salz-Pfeffer,
    Scanspuren). Gauss waere hier der falsche Filter."""
    if not grid or not grid[0]:
        return [list(r) for r in grid]
    rows, cols = len(grid), len(grid[0])
    out = [list(r) for r in grid]
    for r in range(rows):
        r0, r1 = max(0, r - 1), min(rows - 1, r + 1)
        for c in range(cols):
            c0, c1 = max(0, c - 1), min(cols - 1, c + 1)
            w = [grid[rr][cc] for rr in range(r0, r1 + 1)
                 for cc in range(c0, c1 + 1)]
            w.sort()
            out[r][c] = w[len(w) // 2]
    return out


def kmeans_tones(grid, k, seed=1, iters=10):
    """k-means ueber Grauwerte -> (centers aufsteigend, Zuweisungsgitter).
    Robust: init ueber Quantile, leere Cluster bleiben beim naechsten
    Zentrum (kein Absturz, keine leeren Baender)."""
    vals = sorted(v for row in grid for v in row)
    if not vals:
        return [], [[0] * len(grid[0]) for _ in grid]
    k = max(1, min(int(k), len(vals)))
    centers = [vals[min(len(vals) - 1, int((i + 0.5) * len(vals) / k))]
               for i in range(k)]
    assign = [[0] * len(grid[0]) for _ in grid]
    for _ in range(max(1, int(iters))):
        for r, row in enumerate(grid):
            ar = assign[r]
            for c, v in enumerate(row):
                best, bi = 1e18, 0
                for i, cv in enumerate(centers):
                    d = abs(v - cv)
                    if d < best:
                        best, bi = d, i
                ar[c] = bi
        sums = [0.0] * k
        cnts = [0] * k
        for r, row in enumerate(grid):
            ar = assign[r]
            for c, v in enumerate(row):
                sums[ar[c]] += v
                cnts[ar[c]] += 1
        moved = False
        for i in range(k):
            if cnts[i]:
                nc = sums[i] / cnts[i]
                if abs(nc - centers[i]) > 1e-9:
                    centers[i] = nc
                    moved = True
        if not moved:
            break
    order = sorted(range(k), key=lambda i: centers[i])
    remap = {old: new for new, old in enumerate(order)}
    for r, row in enumerate(assign):
        for c in range(len(row)):
            row[c] = remap[row[c]]
    return [centers[i] for i in order], assign


def quantize(grid, k, method='AUTO', block=9, offset=2.0, seed=1):
    """Graustufen -> k Tonebenen (0 = hellster). Methoden:
    AUTO     = KMEANS bei Foto-Verteilung, sonst LINEAR+Perzentil
    LINEAR   = aequidistante Schnitte + Perzentil-Nachschnitt
    KMEANS   = Cluster-Zentren als Schnitte (Foto-tauglich)
    ADAPTIVE = begrenzter Ausgleich lokaler Beleuchtungsabweichungen,
               danach globale Tonstufen. Gleichmaessige Flaechen behalten
               ihre absoluten Tonwerte; offset ist die Toleranz in Prozent.
    Rueckgabe: (levels-Gitter, report-Dict)."""
    k = max(1, int(k))
    rep = {'method': method}
    method = str(method or 'AUTO').upper()
    if method not in ('AUTO', 'LINEAR', 'KMEANS', 'ADAPTIVE'):
        raise ValueError('unknown quantization method: %s' % method)
    if not grid or not grid[0]:
        return [list(row) for row in grid], rep
    if method == 'ADAPTIVE':
        # Integral image makes local mean O(1) per cell on the Pi.
        rows, cols = len(grid), len(grid[0])
        radius = max(1, int(block) // 2)
        integral = [[0.0] * (cols + 1) for _ in range(rows + 1)]
        for r, row in enumerate(grid):
            acc = 0.0
            for c, value in enumerate(row):
                acc += value
                integral[r + 1][c + 1] = integral[r][c + 1] + acc
        # Only partly compensate illumination relative to the whole image.
        # A pure value-vs-local-mean threshold erases the interiors of large
        # dark/bright regions and collapses flat images to one wrong band.
        global_mean = integral[rows][cols] / (rows * cols)
        tolerance = max(0.0, float(offset)) / 100.0
        lv = []
        for r, row in enumerate(grid):
            r0, r1 = max(0, r-radius), min(rows, r+radius+1)
            dst = []
            for c, value in enumerate(row):
                c0, c1 = max(0, c-radius), min(cols, c+radius+1)
                total = (integral[r1][c1] - integral[r0][c1]
                         - integral[r1][c0] + integral[r0][c0])
                mean = total / ((r1-r0) * (c1-c0))
                delta = global_mean - mean
                correction = math.copysign(max(0.0, abs(delta) - tolerance), delta)
                adjusted = max(0.0, min(1.0, value + 0.35 * correction))
                dst.append(max(0, min(k - 1, int(adjusted * (k - 1) + 0.5))))
            lv.append(dst)
        return lv, rep
    if method == 'AUTO':
        vals = sorted(v for row in grid for v in row)
        span = vals[-1] - vals[0] if vals else 0.0
        uniq = len(set(vals[::max(1, len(vals) // 2000)])) if vals else 0
        method = 'KMEANS' if (uniq > 24 and span > 0.25) else 'LINEAR'
        rep['method'] = 'AUTO->' + method
    if method == 'KMEANS':
        centers, assign = kmeans_tones(grid, k, seed=seed)
        return assign, rep
    # Equal-width levels preserve absolute light/dark polarity and flat images.
    return [[max(0, min(k - 1, int(v * (k - 1) + 0.5)))
             for v in row] for row in grid], rep


def adaptive_ink_mask(grid, contrast=0.06, absolute=0.5):
    """Binary dark-ink detection on a 0..1 darkness grid.

    A pixel is ink when it is absolutely dark OR is sufficiently darker than
    its local neighbourhood at one of three scales. The absolute anchor keeps
    large, uniformly black filled shapes intact; local contrast recovers pale
    marks on light paper. This is intentionally separate from multi-tone
    ADAPTIVE quantization, which must retain stable absolute colour bands.

    A local threshold cannot distinguish ink from sharp lighting shadows, and
    broad pale regions wider than every window may have unfilled centres.
    Preview is essential; this is not segmentation or a width guarantee.
    Integral sums keep runtime O(pixels * scales), without numpy or PIL.
    """
    if not grid:
        return []
    rows, cols = len(grid), len(grid[0])
    if not cols or any(len(row) != cols for row in grid):
        raise ValueError('ink grid must be a nonempty rectangle')
    contrast, absolute = float(contrast), float(absolute)
    if not (math.isfinite(contrast) and 0 < contrast <= 1 and
            math.isfinite(absolute) and 0 <= absolute <= 1):
        raise ValueError('invalid ink threshold')
    integral = [[0.0] * (cols + 1) for _ in range(rows + 1)]
    for r, row in enumerate(grid):
        acc = 0.0
        for c, value in enumerate(row):
            value = float(value)
            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError('ink darkness must be finite and in 0..1')
            acc += value
            integral[r + 1][c + 1] = integral[r][c + 1] + acc
    # Keep the largest neighbourhood meaningful for small images and avoid
    # repeating identical radii. Wide windows help preserve pale fills.
    extent = max(rows, cols)
    radii = sorted({max(1, min(v, extent)) for v in (4, 16, 48)})
    mask = []
    for r, row in enumerate(grid):
        result = []
        for c, value in enumerate(row):
            marked = value >= absolute
            if not marked:
                for radius in radii:
                    r0, r1 = max(0, r-radius), min(rows, r+radius+1)
                    c0, c1 = max(0, c-radius), min(cols, c+radius+1)
                    area = (r1-r0) * (c1-c0)
                    total = (integral[r1][c1] - integral[r0][c1]
                             - integral[r1][c0] + integral[r0][c0])
                    if value - total / area >= contrast:
                        marked = True
                        break
            result.append(marked)
        mask.append(result)
    return mask


# ---------------------------------------------------------------------------
# Tiefen-Mapping (Lithopane)
# ---------------------------------------------------------------------------

def beer_thickness(grid, t_min=0.8, t_max=3.0, mu=None, gamma=2.2,
                   levels_stretch_on=True):
    """Bild -> Dicken-Gitter (mm) ueber INVERTIERTES Beer-Lambert:
    gewuenschter Licht-Durchlass proportional zur (linearisierten)
    Helligkeit, Dicke = -ln(T)/mu. Mitten bleiben offen, Schatten
    behalten Trennung (das Pale-Face-Problem der Linearkarte).
    mu=None = Material-Konstante auto (ln(4) ~ 1.39/mm, weisses PLA)."""
    g = levels_stretch(grid) if levels_stretch_on else grid
    if mu is None:
        mu = math.log(4.0)
    t_hi = math.exp(-mu * t_min)     # duennste Wand = hellster Durchlass
    t_lo = math.exp(-mu * t_max)
    out = []
    for row in g:
        orow = []
        for v in row:
            lin = max(0.0, min(1.0, v)) ** float(gamma)
            target = t_lo + lin * (t_hi - t_lo)
            target = max(1e-6, min(1.0, target))
            orow.append(-math.log(target) / mu)
        out.append(orow)
    return out


# ---------------------------------------------------------------------------
# Konturen: Mindest-Merkmale, Inseln, Bruecken
# ---------------------------------------------------------------------------

def _neighbors4(r, c, rows, cols):
    if r > 0:
        yield r - 1, c
    if r + 1 < rows:
        yield r + 1, c
    if c > 0:
        yield r, c - 1
    if c + 1 < cols:
        yield r, c + 1


def min_feature(mask, min_px):
    """Splitterfilter + Mindestmerkmal: zusammenhaengende TRUE-Inseln
    unter min_px Zellen fallen (turdsize-Regel). Die Flaeche ist kein Nachweis einer Mindestbreite: duenne Stege
    grosser Komponenten koennen bestehen bleiben."""
    rows, cols = len(mask), len(mask[0])
    seen = [[False] * cols for _ in range(rows)]
    out = [list(r) for r in mask]
    for r0 in range(rows):
        for c0 in range(cols):
            if not mask[r0][c0] or seen[r0][c0]:
                continue
            stack = [(r0, c0)]
            seen[r0][c0] = True
            comp = []
            while stack:
                r, c = stack.pop()
                comp.append((r, c))
                for nr, nc in _neighbors4(r, c, rows, cols):
                    if mask[nr][nc] and not seen[nr][nc]:
                        seen[nr][nc] = True
                        stack.append((nr, nc))
            if len(comp) < min_px:
                for r, c in comp:
                    out[r][c] = False
    return out


def bridge_islands(mask, bridge_px):
    """Schnitt-Schablonen-Regel: jede INSEL (TRUE-Zusammenhang, der den
    Rand nicht erreicht) bekommt eine Bruecke zum naechstgelegenen
    anderen Zusammenhang - kuerzeste Distanz, iterativ bis nichts mehr
    schwebt (Jump-Flood-Naeherung ueber BFS in Wellen)."""
    rows, cols = len(mask), len(mask[0])
    out = [list(r) for r in mask]
    for _ in range(16):
        seen = [[False] * cols for _ in range(rows)]
        comps = []
        edge_comp = -1
        for r0 in range(rows):
            for c0 in range(cols):
                if not out[r0][c0] or seen[r0][c0]:
                    continue
                stack = [(r0, c0)]
                seen[r0][c0] = True
                comp = []
                touches = False
                while stack:
                    r, c = stack.pop()
                    comp.append((r, c))
                    if r == 0 or c == 0 or r == rows - 1 or c == cols - 1:
                        touches = True
                    for nr, nc in _neighbors4(r, c, rows, cols):
                        if out[nr][nc] and not seen[nr][nc]:
                            seen[nr][nc] = True
                            stack.append((nr, nc))
                if touches:
                    edge_comp = len(comps)
                comps.append(comp)
        islands = [i for i in range(len(comps)) if i != edge_comp]
        if not islands:
            break
        done = False
        for i in islands:
            best = None
            for j in range(len(comps)):
                if j == i:
                    continue
                for (r, c) in comps[i]:
                    for (r2, c2) in comps[j]:
                        d = abs(r - r2) + abs(c - c2)
                        if best is None or d < best[0]:
                            best = (d, r, c, r2, c2)
            if best is None:
                continue
            _, r, c, r2, c2 = best
            dr = 0 if r2 == r else (1 if r2 > r else -1)
            dc = 0 if c2 == c else (1 if c2 > c else -1)
            rr, cc = r, c
            w = max(1, int(bridge_px))
            for _ in range(4096):
                for br in range(-(w // 2), w // 2 + 1):
                    for bc in range(-(w // 2), w // 2 + 2):
                        pr, pc = rr + br, cc + bc
                        if 0 <= pr < rows and 0 <= pc < cols:
                            out[pr][pc] = True
                if (rr, cc) == (r2, c2):
                    break
                if dr and (abs(r2 - rr) >= abs(c2 - cc) or not dc):
                    rr += dr
                else:
                    cc += dc
            done = True
        if not done:
            break
    return out


def contour_cells(mask, level=True):
    """Randzellen eines Masks-Gitters (Rohkontur als Zellkette). Fuer
    saubere Pfade siehe marching_squares auf dem Coverage-Feld."""
    rows, cols = len(mask), len(mask[0])
    edge = []
    for r in range(rows):
        for c in range(cols):
            if mask[r][c] != level:
                continue
            for nr, nc in _neighbors4(r, c, rows, cols):
                if mask[nr][nc] != level:
                    edge.append((r, c))
                    break
    return edge


def douglas_peucker(points, eps=1.2):
    """Pfad-Vereinfachung mit Fehler-Toleranz (Treppe -> Glatt)."""
    if len(points) < 3:
        return list(points)

    def _dp(pts):
        if len(pts) < 3:
            return list(pts)
        x0, y0 = pts[0]
        x1, y1 = pts[-1]
        dx, dy = x1 - x0, y1 - y0
        nrm = math.hypot(dx, dy)
        best, bi = -1.0, 0
        for i in range(1, len(pts) - 1):
            x, y = pts[i]
            if nrm < 1e-9:
                d = math.hypot(x - x0, y - y0)
            else:
                d = abs(dy * x - dx * y + x1 * y0 - y1 * x0) / nrm
            if d > best:
                best, bi = d, i
        if best > eps:
            return _dp(pts[:bi + 1])[:-1] + _dp(pts[bi:])
        return [pts[0], pts[-1]]
    return _dp(list(points))


def clean_tone_speckles(levels, bands, min_cells):
    """Remove tiny islands per cumulative tone while preserving nesting.

    This filters component *area*, not minimum width. It may remove real
    details smaller than min_cells; it does not fill registration holes.
    Returns new integer levels without mutating the input.
    """
    if not levels or not levels[0]:
        return [list(row) for row in levels]
    rows, cols = len(levels), len(levels[0])
    if any(len(row) != cols for row in levels):
        raise ValueError('tone grid must be rectangular')
    out = [[0] * cols for _ in range(rows)]
    previous = [[True] * cols for _ in range(rows)]
    for level in range(1, int(bands)):
        mask = [[bool(previous[r][c] and levels[r][c] >= level)
                 for c in range(cols)] for r in range(rows)]
        mask = min_feature(mask, max(1, int(min_cells)))
        for r in range(rows):
            for c in range(cols):
                if mask[r][c]:
                    out[r][c] = level
        previous = mask
    return out


def physical_area_cells(area_mm2, pixel_width, pixel_height, automatic=3):
    """Convert optional physical component area to a bounded cell count.

    Negative means off, zero retains the legacy automatic threshold.
    Area is not a width test.
    """
    import math
    area_mm2, pixel_width, pixel_height = map(float, (area_mm2, pixel_width, pixel_height))
    if not all(math.isfinite(x) for x in (area_mm2, pixel_width, pixel_height)):
        raise ValueError('image cleanup settings must be finite')
    if not -1 <= area_mm2 <= 36 or pixel_width < 1e-6 or pixel_height < 1e-6:
        raise ValueError('image cleanup area or cell size out of range')
    if area_mm2 < 0:
        return 1
    if area_mm2 == 0:
        return automatic
    return max(1, int(math.ceil(area_mm2 / (pixel_width * pixel_height))))


def grow_ink(mask, amount_mm, pixel_width, pixel_height):
    """Expand foreground by a user-selected amount on each axis, clipped to image.

    A separable rectangular dilation is linear in pixel count regardless of
    radius. Expansion can merge nearby features or close small holes and is
    deliberately opt-in; pixel quantisation may overshoot by one cell.
    """
    import math
    amount_mm, pixel_width, pixel_height = map(float, (amount_mm, pixel_width, pixel_height))
    if not all(math.isfinite(x) for x in (amount_mm, pixel_width, pixel_height)):
        raise ValueError('image growth settings must be finite')
    if not 0 <= amount_mm <= 2 or pixel_width < 1e-6 or pixel_height < 1e-6:
        raise ValueError('image growth or cell size out of range')
    rows = len(mask)
    cols = len(mask[0]) if rows else 0
    if not rows or not cols or any(len(row) != cols for row in mask):
        raise ValueError('invalid image mask')
    if amount_mm == 0:
        return [list(row) for row in mask]
    rx = min(cols, int(math.ceil(amount_mm / pixel_width)))
    ry = min(rows, int(math.ceil(amount_mm / pixel_height)))
    horizontal = [[False] * cols for _ in range(rows)]
    for r, row in enumerate(mask):
        count = sum(bool(v) for v in row[:rx+1])
        for c in range(cols):
            horizontal[r][c] = count > 0
            left, right = c - rx, c + rx + 1
            if left >= 0: count -= bool(row[left])
            if right < cols: count += bool(row[right])
    out = [[False] * cols for _ in range(rows)]
    for c in range(cols):
        count = sum(horizontal[r][c] for r in range(min(rows, ry+1)))
        for r in range(rows):
            out[r][c] = count > 0
            top, bottom = r - ry, r + ry + 1
            if top >= 0: count -= horizontal[top][c]
            if bottom < rows: count += horizontal[bottom][c]
    return out
