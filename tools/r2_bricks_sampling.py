"""Stable half-open slice-plane ties; no geometry repair or layer-height change."""
import bisect,math

# Only floating arithmetic ties, five orders smaller than the normal XY join.
EVENT_ARITHMETIC_MM=1e-9


def sample_plane(nominal,events):
    first=bisect.bisect_left(events,nominal-EVENT_ARITHMETIC_MM)
    last=bisect.bisect_right(events,nominal+EVENT_ARITHMETIC_MM)
    # The triangle cutter is half-open (a <= z < b). At a vertex event, choose
    # the upper side consistently, independent of cancellation in lo+(n+.5)h.
    if first<last:return math.nextafter(events[last-1],math.inf)
    return nominal
