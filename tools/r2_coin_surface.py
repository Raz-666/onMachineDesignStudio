"""Bounded heuristic search for a high 3-D COIN cut on labelled Range paths.

This samples labelled top-surface and solid-infill bead centrelines on a coarse XY grid. It does not
reconstruct a solid, certify an exterior surface, a connected cavity, coin
passage, strength, adhesion, or an actual printer's geometry. Candidates are
experimental suggestions, not permission to print. Unknown cells are rejected.
"""
import math

from r2_coin_clearance import intersects_box
from r2_coin_geometry import MAX_RASTER_VOXEL_WRITES, MAX_VOXELS, ranked_slot_surfaces
from r2_coin_rewrite import TOP_SLOT_ROLES
from r2_range_openings import COIN_LENGTH, COIN_WIDTH


def propose_top_slot(segments, *, bead_width, depth, clearance=0.0, cell_size=1.0,
                     rim_cells=1, max_height_span=2.0, tick=None):
    """Return one high, sampled candidate and its cut box, or None.

    All segments must come from the same complete validated immutable Range body.
    `bead_width` is the user's actual assumed width, not inferred from nozzle
    diameter. Each grid-cell centre must be within half that width of a
    labelled SURFACE-TOP or INFILL-SOLID segment. Solid infill may be internal,
    so this is not proof of an exterior surface. Cell centres do not prove
    material coverage between them. A rectangular rim is sampled as well. Both orthogonal coin
    directions are considered. At most 16 high candidates per direction are
    examined, so a lower usable location may be missed. Protected/unknown
    features that intersect the cutting box, and any paths above the candidate
    in its XY column, disqualify it; modelled bead extents are approximated by
    a conservative rectangular expansion. The result is a heuristic only.
    """
    numbers = (bead_width, depth, clearance, cell_size, max_height_span)
    if any(isinstance(v, bool) for v in numbers):
        raise ValueError('invalid surface search parameters')
    try:
        width, depth, gap, cell, span = map(float, numbers)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid surface search parameters') from exc
    if (not all(math.isfinite(v) for v in (width, depth, gap, cell, span)) or
            not 0 < width <= 5 or not 0 < depth <= 100 or not 0 <= gap <= 5 or
            not .25 <= cell <= 5 or not 0 <= span <= 20 or
            type(rim_cells) is not int or not 0 <= rim_cells <= 10):
        raise ValueError('invalid surface search parameters')
    bounded = []
    for seg in segments:
        if len(bounded) >= 200000:
            raise ValueError('surface segment limit exceeded')
        bounded.append(seg)
    segments = bounded
    for seg in segments:
        try:
            a,b=seg['start'],seg['end']
            valid=(len(a)==3 and len(b)==3 and all(
                not isinstance(v, bool) and math.isfinite(v) and abs(v)<=1000000
                for v in tuple(a)+tuple(b)))
            seg['role']
        except (KeyError, TypeError, ValueError, OverflowError):
            valid=False
        if not valid:raise ValueError('invalid reconstructed segment')
    top = [s for s in segments if s['role'] in ('SURFACE-TOP', 'INFILL-SOLID')]
    if not top:
        return None
    xmin = min(min(s['start'][0], s['end'][0]) for s in top)
    ymin = min(min(s['start'][1], s['end'][1]) for s in top)
    xmax = max(max(s['start'][0], s['end'][0]) for s in top)
    ymax = max(max(s['start'][1], s['end'][1]) for s in top)
    origin_x = math.floor((xmin-width/2)/cell)*cell
    origin_y = math.floor((ymin-width/2)/cell)*cell
    nx = math.ceil((xmax+width/2-origin_x)/cell)
    ny = math.ceil((ymax+width/2-origin_y)/cell)
    if nx < 1 or ny < 1 or nx*ny > MAX_VOXELS:
        raise ValueError('surface grid exceeds resource limit')
    heights = [None] * (nx*ny)
    work = 0
    radius = width/2
    for number, seg in enumerate(top, 1):
        a,b = seg['start'],seg['end']
        if not all(math.isfinite(v) for v in a+b):
            raise ValueError('invalid reconstructed surface')
        x0=max(0, math.floor((min(a[0],b[0])-radius-origin_x)/cell))
        x1=min(nx-1, math.floor((max(a[0],b[0])+radius-origin_x)/cell))
        y0=max(0, math.floor((min(a[1],b[1])-radius-origin_y)/cell))
        y1=min(ny-1, math.floor((max(a[1],b[1])+radius-origin_y)/cell))
        work += max(0,x1-x0+1)*max(0,y1-y0+1)
        if work > MAX_RASTER_VOXEL_WRITES:
            raise ValueError('surface sampling work limit exceeded')
        dx,dy=b[0]-a[0],b[1]-a[1]
        length2=dx*dx+dy*dy
        if not length2:
            continue
        for y in range(y0,y1+1):
            cy=origin_y+(y+.5)*cell
            for x in range(x0,x1+1):
                cx=origin_x+(x+.5)*cell
                t=max(0.,min(1.,((cx-a[0])*dx+(cy-a[1])*dy)/length2))
                if (cx-a[0]-t*dx)**2+(cy-a[1]-t*dy)**2 <= radius*radius+1e-12:
                    z=a[2]+t*(b[2]-a[2]);index=y*nx+x
                    if heights[index] is None or z>heights[index]:heights[index]=z
        if tick and number%2048==0:tick()
    candidates=[]
    for axis, w, h in (('X',COIN_LENGTH,COIN_WIDTH),('Y',COIN_WIDTH,COIN_LENGTH)):
        sx,sy=math.ceil(w/cell),math.ceil(h/cell)
        if sx+2*rim_cells>nx or sy+2*rim_cells>ny:
            continue
        for item in ranked_slot_surfaces(heights,(nx,ny),(sx,sy),rim_cells=rim_cells,
                                         max_height_span=span,limit=16,tick=tick):
            x,y=item['slot']
            # Fixed nominal inside opening, centered within the sampled cells.
            cx=origin_x+(x+sx/2)*cell;cy=origin_y+(y+sy/2)*cell
            lower=(cx-w/2,cy-h/2,item['z_min']-depth)
            upper=(cx+w/2,cy+h/2,item['z_max']+width/2)
            candidates.append(dict(axis=axis,lower=lower,upper=upper,
                surface_min=item['z_min'],surface_max=item['z_max']))
    candidates.sort(key=lambda c:(-c['surface_min'],c['surface_max']-c['surface_min'],
                                  c['lower'][1],c['lower'][0],c['axis']))
    if len(candidates)*len(segments)>MAX_RASTER_VOXEL_WRITES:
        raise ValueError('surface obstacle work limit exceeded')
    if not candidates:return None
    max_z=max(max(s['start'][2],s['end'][2]) for s in segments)
    for candidate in candidates:
        lo=candidate['lower'];hi=candidate['upper']
        # Include the assumed half bead width and caller's extra cut clearance.
        margin=width/2+gap
        lower=tuple(v-margin for v in lo);upper=tuple(v+margin for v in hi)
        above_lo=(lower[0],lower[1],upper[2]);above_hi=(upper[0],upper[1],max(max_z+margin,upper[2]+1e-9))
        blocked=False
        for seg in segments:
            if (seg['role'] not in TOP_SLOT_ROLES and intersects_box(seg['start'],seg['end'],lower,upper)):
                blocked=True;break
            if intersects_box(seg['start'],seg['end'],above_lo,above_hi):
                blocked=True;break
        if not blocked:return candidate
        if tick:tick()
    return None
