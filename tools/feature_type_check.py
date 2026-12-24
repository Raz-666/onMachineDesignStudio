"""Detect slicer feature tags that actually carry XY extrusion."""
import r2_postproc as pp


def extruded_feature_types(lines, canon):
    """Return canonical tags on positive XY extrusion, respecting modal E.

    Empty sections are common in generators and do not represent a printed
    feature. Unknown starting XY positions are conservatively included.
    """
    state = pp._FeatureExtrusionState()
    active = None
    seen = set()
    for line in lines:
        if line.startswith(';TYPE:'):
            active = canon.get(line[6:].strip().lower(), 'CUSTOM')
        delta = state.feed(line)
        if active and delta is not None and delta > 0 and state.xy_moved:
            seen.add(active)
    return seen
