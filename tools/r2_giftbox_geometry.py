"""Flat one-piece gift package blank geometry (work in progress).

All coordinates are in millimetres in the unfolded blank plane. This module
constructs a candidate net, including real through-slots and thin fold bands;
it does not claim that a specific filament, locking tab or handle fits after
printing. It contains no printer commands. Dimensions refer to the nominal
folded side panels, not a measured assembled package.
"""
import math
from collections import deque

from r2_giftbox_plan import footprint, MIN_SIZE


def _layout(width, depth, height, variant, pitch, clearance=0.5):
    """Panel layout and feature rectangles; shares footprint with the solver."""
    w, d, h = (float(width), float(depth), float(height))
    W, H = footprint(w, d, h, variant)
    seam = W - 2 * (w + d)
    lip = max(6.0, min(12.0, d * .3))
    handle = max(10.0, min(18.0, w * .25)) if variant.startswith('BAG') else 0.0
    bottom = d + lip
    y0, y1 = bottom, bottom + h
    xs = [0.0, w, w + d, 2 * w + d, 2 * (w + d)]
    # Fingers project from the flexible seam; matching slots are on panel 0.
    hook = min(4.0, seam * .32)
    seam_base = seam - hook
    fw = min(4.0, max(2.5, h * .12))
    centers = (y0 + h * .25, y0 + h * .75)
    solids = [(0, y0, xs[4], y1), (xs[4], y0, xs[4] + seam_base, y1)]
    # Slightly broaden each fingertip relative to its neck, forming a
    # compressible retention head instead of a straight sliding tongue.
    for cy in centers:
        solids.append((xs[4] + seam_base, cy-fw/2, W-hook*.45, cy+fw/2))
        solids.append((W-hook*.45, cy-(fw+1.2)/2, W, cy+(fw+1.2)/2))
    slot_width = max(1.4, 2 * pitch + clearance)
    slot_x = max(2.0, min(w * .2, seam_base * .5))
    holes = [(slot_x, cy - (fw + pitch + .3 + clearance)/2, slot_x + slot_width,
              cy + (fw + pitch + .3 + clearance)/2) for cy in centers]
    # Four panels alternate W,D,W,D. Opposed long flaps use tucked lips;
    # the other two panels have shorter dust flaps that fold inward first.
    for idx in range(4):
        a, b = xs[idx], xs[idx + 1]
        if idx in (0, 2):
            # A long lower cover from panel 2 tucks against the short
            # receiver on panel 0. Reversing the top pair avoids stacking
            # two full-length covers on the same face.
            bottom_len = d+lip if idx == 2 else d*.32
            solids.append((a, y0-bottom_len, b, y0))
            if not handle:
                top_len = d+lip if idx == 0 else d*.32
                solids.append((a, y1, b, y1+top_len))
            else:
                # Opposed handles meet when folded toward the middle. One
                # ends in a flexible head, the other in a matching slot.
                top=y1+d+lip+handle
                tab_h=min(4.0,handle*.35)
                tab_w=min(5.0,w*(.20 if variant == 'BAGLOCK' else .35))
                cx=(a+b)/2
                tab_centers = (cx-w*.23, cx+w*.23) if variant == 'BAGLOCK' else (cx,)
                if idx == 0:
                    solids.append((a,y1,b,top-tab_h))
                    for tab_x in tab_centers:
                        solids.append((tab_x-tab_w/2,top-tab_h,tab_x+tab_w/2,top-tab_h*.4))
                        solids.append((tab_x-(tab_w+1.0)/2,top-tab_h*.4,tab_x+(tab_w+1.0)/2,top))
                else:
                    solids.append((a,y1,b,top))
                    slot_h=max(1.4,2*pitch+clearance)
                    for tab_x in tab_centers:
                        holes.append((tab_x-(tab_w+pitch+.3+clearance)/2,top-slot_h-1,
                                      tab_x+(tab_w+pitch+.3+clearance)/2,top-1))
                pad = max(2.0, min(w * .22, 7.0))
                hole_h = max(3.0, min(handle * .3, 5.0))
                hy = y1+d+lip+handle*.15
                holes.append((a+pad, hy, b-pad, hy+hole_h))
        else:
            side = d * (.5 if variant in ('BOX', 'BAG') else .38)
            solids.append((a, y0-side, b, y0))
            solids.append((a, y1, b, y1+side))
    if variant == 'BOXLOCK':
        # The long cover ends in a central retained tongue; opposite short
        # receiver flaps have transverse slots. This is a distinct closure,
        # not just a different dust-flap length. Dimensions include clearance
        # for two deposited lines and remain inside the existing envelope.
        tongue_w = min(w * .42, 10.0)
        tongue_h = min(lip * .65, 5.0)
        slot_clearance = max(1.4, 2*pitch + clearance)
        for long_panel, short_panel, tip_y, receiver_y in (
                (2, 0, y0-d-lip, y0-d*.16),
                (0, 2, y1+d+lip-tongue_h, y1+d*.16)):
            c = (xs[long_panel]+xs[long_panel+1])/2
            holes.extend(((xs[long_panel], tip_y, c-tongue_w/2, tip_y+tongue_h),
                          (c+tongue_w/2, tip_y, xs[long_panel+1], tip_y+tongue_h)))
            r = (xs[short_panel]+xs[short_panel+1])/2
            holes.append((r-(tongue_w+pitch+.3+clearance)/2, receiver_y-slot_clearance/2,
                          r+(tongue_w+pitch+.3+clearance)/2, receiver_y+slot_clearance/2))
    # Adjacent dust/cover flaps must be separate, not one continuous
    # horizontal sheet. These kerfs stop at the side-wall fold and leave
    # the body connected. Reserve more than a deposited line width so the
    # opposing perimeter beads do not close the cut again.
    kerf = 2*pitch + .25
    for x in xs[1:4]:
        holes.append((x-kerf/2, 0, x+kerf/2, y0))
        holes.append((x-kerf/2, y1, x+kerf/2, H))
    folds_x = xs[1:]  # four side folds, including seam fold
    folds_y = [y0, y1, y0-d]
    if not handle:
        folds_y.append(y1+d)
    else:
        folds_y.append(y1+d+lip)
    return {'width': W, 'height': H, 'solids': solids, 'holes': holes,
            'folds_x': folds_x, 'folds_y': folds_y, 'panel_x': xs,
            'body_y': (y0, y1), 'seam_finger_centers': centers,
            'slot_width': slot_width, 'variant': variant}


def _connected(mask, tick=None):
    rows, cols = len(mask), len(mask[0])
    total = sum(sum(row) for row in mask)
    first = next(((r, c) for r in range(rows) for c in range(cols) if mask[r][c]), None)
    if first is None:
        return False
    seen = {first}; todo = deque([first])
    processed = 0
    while todo:
        processed += 1
        if tick and processed % 4096 == 0: tick()
        r, c = todo.popleft()
        for rr, cc in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if 0 <= rr < rows and 0 <= cc < cols and mask[rr][cc] and (rr,cc) not in seen:
                seen.add((rr,cc)); todo.append((rr,cc))
    return len(seen) == total


def blank_mask(width, depth, height, variant='BOX', pitch=0.6, fold_width=1.2, clearance=0.5, tick=None):
    """Return first-layer boolean blank and a mask of thin-fold regions.

    The first layer connects the whole net. Upper layers should omit the
    returned fold regions. Slots and handle openings remain empty on all
    layers. Boolean pixels represent cell centres; no polygon bridging across
    holes is allowed. Reject disconnected shapes rather than printing scraps.
    """
    variant = str(variant).upper()
    w, d, h, pitch, fold_width, clearance = map(float, (width, depth, height, pitch, fold_width, clearance))
    if not all(math.isfinite(x) for x in (w,d,h,pitch,fold_width,clearance)):
        raise ValueError('dimensions must be finite')
    if min(w,d,h) < MIN_SIZE or not .2 <= pitch <= 1.2 or not pitch <= fold_width <= 4 or not 0 <= clearance <= 2:
        raise ValueError('invalid size, line pitch or fold width')
    layout = _layout(w,d,h,variant,pitch,clearance)
    cols, rows = math.ceil(layout['width']/pitch), math.ceil(layout['height']/pitch)
    if cols*rows > 1200000:
        raise ValueError('gift blank grid is too large')
    mask=[]; folds=[]
    # Always reserve at least the cell crossed by each fold line, including
    # the exact grid-boundary case where strict half-width tests miss both.
    fold_cols={int(x/pitch) for x in layout['folds_x']}
    fold_rows={int(y/pitch) for y in layout['folds_y']}
    for r in range(rows):
        if tick and r % 16 == 0: tick()
        y=(r+.5)*pitch; mr=[];fr=[]
        for c in range(cols):
            x=(c+.5)*pitch
            inside=any(x0 <= x < x1 and y0 <= y < y1 for x0,y0,x1,y1 in layout['solids'])
            hole=inside and any(x0 <= x < x1 and y0 <= y < y1 for x0,y0,x1,y1 in layout['holes'])
            active=inside and not hole
            mr.append(active)
            fr.append(active and (c in fold_cols or r in fold_rows or
                                  any(abs(x-v) < fold_width/2 for v in layout['folds_x'])
                                  or any(abs(y-v) < fold_width/2 for v in layout['folds_y'])))
        mask.append(mr);folds.append(fr)
    if not _connected(mask,tick=tick):
        raise ValueError('gift blank has disconnected material; adjust dimensions or nozzle')
    layout.update(mask=mask, folds=folds, pitch=pitch, rows=rows, cols=cols,
                  grid_size=(cols*pitch,rows*pitch))
    return layout
