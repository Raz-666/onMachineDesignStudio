"""Geometry primitives for a future Range piggy-bank implementation.

These functions operate on already reconstructed straight toolpath segments.
They do not parse G-code, select a cavity, establish printability, or authorize
publishing a COIN job. In particular an arc must be expanded by a compatible
G-code parser before these functions can be used.
"""
import math


def _point(p, label):
    try:
        p = tuple(float(x) for x in p)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid ' + label) from exc
    if len(p) != 3 or not all(math.isfinite(x) for x in p):
        raise ValueError('invalid ' + label)
    return p


def outside_box_intervals(start, end, lower, upper, clearance=0.0):
    """Return parameter intervals outside a closed axis-aligned 3D box.

    Points are start + t * (end - start), 0 <= t <= 1. `clearance` expands
    the box in all three directions; caller must establish the bead footprint
    and appropriate clearance independently. Zero-length outside pieces are
    omitted. Boundary contact is considered inside. A single-point tangent
    has zero measure and is split into two intervals at the contact point.
    """
    a, b = _point(start, 'start'), _point(end, 'end')
    lo, hi = _point(lower, 'lower bound'), _point(upper, 'upper bound')
    try:
        margin = float(clearance)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid clearance') from exc
    if not math.isfinite(margin) or margin < 0 or any(x >= y for x, y in zip(lo, hi)):
        raise ValueError('invalid box or clearance')
    lo = tuple(x - margin for x in lo)
    hi = tuple(x + margin for x in hi)
    if not all(math.isfinite(x) for x in lo + hi):
        raise ValueError('expanded box overflows')
    enter, leave = 0.0, 1.0
    for x, y, minimum, maximum in zip(a, b, lo, hi):
        delta = y - x
        if not math.isfinite(delta):
            raise ValueError('segment overflows')
        if delta == 0:
            if x < minimum or x > maximum:
                return [(0.0, 1.0)]
            continue
        first, last = (minimum - x) / delta, (maximum - x) / delta
        if first > last:
            first, last = last, first
        enter, leave = max(enter, first), min(leave, last)
        if enter > leave:
            return [(0.0, 1.0)]
    result = []
    if enter > 0:
        result.append((0.0, enter))
    if leave < 1:
        result.append((leave, 1.0))
    return result


def point_on_segment(start, end, t):
    """Interpolate XYZ on a straight move at an already checked fraction."""
    a, b = _point(start, 'start'), _point(end, 'end')
    try:
        t = float(t)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid fraction') from exc
    if not math.isfinite(t) or not 0 <= t <= 1:
        raise ValueError('invalid fraction')
    result = tuple(x + t * (y - x) for x, y in zip(a, b))
    if not all(math.isfinite(x) for x in result):
        raise ValueError('interpolation overflows')
    return result
