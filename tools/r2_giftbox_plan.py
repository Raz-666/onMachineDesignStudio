"""Planning primitives for a printable one-piece folding package (WIP).

This module does not generate G-code or claim a proven self-locking closure.
All dimensions are finished package dimensions in millimetres. The footprint
is a conservative rectangular envelope, including allowances for the seam,
closure flaps and (for bags) the handle region. It is not a cutting pattern.
"""
import math

MIN_SIZE = 10.0
VARIANTS = {
    'BOX': {
        'presets': ((30.0, 30.0, 30.0), (45.0, 30.0, 25.0),
                    (30.0, 30.0, 50.0)),
    },
    'BOXLOCK': {
        'presets': ((30.0, 30.0, 30.0), (45.0, 30.0, 25.0),
                    (30.0, 30.0, 50.0)),
    },
    'BAG': {
        'presets': ((30.0, 15.0, 35.0), (45.0, 20.0, 50.0),
                    (35.0, 20.0, 65.0)),
    },
    'BAGLOCK': {
        'presets': ((30.0, 15.0, 35.0), (45.0, 20.0, 50.0),
                    (35.0, 20.0, 65.0)),
    },
}
AXES = ('width', 'depth', 'height')


def footprint(width, depth, height, variant='BOX'):
    """Return conservative XY blank envelope, including seam and closures.

    Proposed layout: four side panels in a row, side seam tab, bottom and
    top flaps. BAG reserves extra area for its folded top and handle. These
    allowances must be revisited when the actual locking geometry is built.
    """
    dims = tuple(float(x) for x in (width, depth, height))
    if not all(math.isfinite(x) and x >= MIN_SIZE for x in dims):
        raise ValueError('package dimensions must be finite and at least 10 mm')
    width, depth, height = dims
    variant = str(variant).upper()
    if variant not in VARIANTS:
        raise ValueError('unknown package variant')
    seam = max(10.0, min(16.0, depth * 0.4))
    lip = max(6.0, min(12.0, depth * 0.3))
    handle = max(10.0, min(18.0, width * 0.25)) if variant.startswith('BAG') else 0.0
    return 2 * (width + depth) + seam, height + 2 * depth + 2 * lip + handle


def _bed_space(bed, margin, brim):
    x0, y0, x1, y1 = (float(v) for v in bed)
    margin, brim = float(margin), float(brim)
    if not all(math.isfinite(v) for v in (x0, y0, x1, y1, margin, brim)):
        raise ValueError('bed dimensions must be finite')
    if margin < 0 or brim < 0:
        raise ValueError('margin and brim must not be negative')
    x, y = x1-x0-2*(margin+brim), y1-y0-2*(margin+brim)
    if x <= 0 or y <= 0:
        raise ValueError('no printable bed area remains')
    return x, y


def _fits(dims, variant, space, rotated=False):
    w, h = footprint(*dims, variant=variant)
    if rotated:
        w, h = h, w
    return w <= space[0] + 1e-8 and h <= space[1] + 1e-8


def _maximum(dims, index, variant, space, rotated):
    """Largest feasible value of one axis with the other axes fixed."""
    x = list(dims)
    x[index] = MIN_SIZE
    if not _fits(x, variant, space, rotated):
        return None
    lo, hi = MIN_SIZE, max(space) + 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        x[index] = mid
        if _fits(x, variant, space, rotated):
            lo = mid
        else:
            hi = mid
    # Round down so a UI step never asks for a value outside the envelope.
    return math.floor((lo + 1e-8) * 10) / 10


def fit_dimensions(width, depth, height, bed, variant='BOX', margin=6.0,
                   brim=0.0, priority=('width', 'depth', 'height')):
    """Fit dimensions to bed while respecting newest-first priority.

    `priority` lists dimensions from most to least important, e.g. the most
    recently edited dimension first. Lower-priority values are first reduced to
    their minimum, then grown back in priority order as far as the bed allows.
    Both 0 and 90 degree orientation are considered. The returned per-axis
    maxima keep the other two returned dimensions fixed. The caller must
    persist and pass edit history; this module does not manage a UI.
    """
    variant = str(variant).upper()
    requested = (float(width), float(depth), float(height))
    footprint(*requested, variant=variant)  # validation
    if len(priority) != 3 or set(priority) != set(AXES):
        raise ValueError('priority must contain width, depth, height once each')
    space = _bed_space(bed, margin, brim)
    candidates = []
    for rotated in (False, True):
        dims = [MIN_SIZE] * 3
        if not _fits(dims, variant, space, rotated):
            continue
        for axis in priority:
            i = AXES.index(axis)
            maximum = _maximum(dims, i, variant, space, rotated)
            dims[i] = min(requested[i], maximum)
        maxima = {axis: _maximum(dims, i, variant, space, rotated)
                  for i, axis in enumerate(AXES)}
        candidates.append((tuple(dims[AXES.index(a)] / requested[AXES.index(a)]
                                 for a in priority), rotated, dims, maxima))
    if not candidates:
        raise ValueError('minimum package plus allowances does not fit bed')
    _, rotated, dims, maxima = max(candidates, key=lambda c: c[0])
    return {'width': dims[0], 'depth': dims[1], 'height': dims[2],
            'maxima': maxima, 'rotated': rotated,
            'footprint': footprint(*dims, variant=variant),
            'usable_bed': space, 'adjusted': tuple(AXES[i] for i in range(3)
                                                   if dims[i] < requested[i] - 1e-8)}
