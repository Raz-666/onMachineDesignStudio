"""Straight upright coin passage estimate for generated Range G-code.

This checks a single fixed-orientation vertical route, not arbitrary coin
rotation, structure, strength, real bead width or hardware motion. Results are
non-blocking diagnostics; source paths must cover the whole printed object.
"""
import math
from r2_coin_path import iter_reconstruct_deposition
from r2_range_openings import COIN_LENGTH, COIN_WIDTH

OBJECT_ROLES=frozenset(('WALL-OUTER','WALL-INNER','SURFACE-TOP','SURFACE-BOTTOM',
                        'INFILL-SPARSE','INFILL-SOLID','GAPS','OVERHANG-PERIM',
                        'BRIDGE','INTERNAL-BRIDGE','IRONING'))
EXTERNAL_ROLES=frozenset(('SUPPORT','SKIRT','BRIM','PRIME-TOWER'))


def intersects_box(a,b,lo,hi):
    """Closed XYZ segment/box intersection, including tangencies."""
    enter,leave=0.,1.
    for x,y,minimum,maximum in zip(a,b,lo,hi):
        delta=y-x
        if delta==0:
            if x<minimum or x>maximum:return False
            continue
        t0=(minimum-x)/delta;t1=(maximum-x)/delta
        if t0>t1:t0,t1=t1,t0
        enter=max(enter,t0);leave=min(leave,t1)
        if enter>leave:return False
    return True


def estimate_straight_passage(block_factory, center, side, *, bead_width, layer_height,
                              hop_uncertainty=6.2, tick=None, coin_axis='X', entry_z=None,
                              reach_bottom=False, hop_model=None, arc_resolution=None):
    """Estimate whether an upright 2-euro bounding box has a vertical route.

    block_factory opens a fresh complete self-contained G-code iterable each
    time. The caller closes any file and must ensure both iterations refer to
    the same immutable bytes. `hop_uncertainty` enlarges Z as an additional
    uncertainty band; it cannot cover all deviations from the model. By default
    paired G10/G11 use the R2 no-hop model. `hop_model` can instead
    specify the validated fixed-hop contract from the caller, and arcs require
    the actual machine `arc_resolution`. A collision only in the Z uncertainty
    band is reported as uncertain, not a confirmed collision; a later core
    collision still takes precedence.
    XY footprint is 27.75 x 4.20 mm for axis X and 4.20 x 27.75 mm for Y.
    The comparison allows 0.003 mm coordinate rounding at the boundary; it is
    not a physical dimensional guarantee. For a sampled top slot, entry_z
    selects the actual sampled elevation rather than the object's highest Z.
    With reach_bottom, sweep the same upright box from entry down to one
    assumed layer height above the lowest labelled object path. This may find
    obstructions below the initial coin-sized entry corridor; it does not prove
    that the destination is inside a cavity, that the entry is exterior, or
    that the printed object matches this deposition model. The bounding box
    intentionally over-approximates a coin, and no rotation is considered.
    """
    if type(reach_bottom) is not bool or (reach_bottom and side != 'top'):
        raise ValueError('invalid passage destination')
    if isinstance(entry_z, bool):raise ValueError('invalid passage entry')
    try: cx,cy=map(float,center);width=float(bead_width);height=float(layer_height);unc=float(hop_uncertainty);entry=float(entry_z) if entry_z is not None else None
    except (TypeError, ValueError, OverflowError) as exc:raise ValueError('invalid passage parameters') from exc
    axis=str(coin_axis).upper()
    if (not all(math.isfinite(v) for v in (cx,cy,width,height,unc)) or width<=0 or height<=0 or unc<0 or side not in ('floor','top') or axis not in ('X','Y') or
            (entry is not None and (not math.isfinite(entry) or side!='top'))):
        raise ValueError('invalid passage parameters')
    if hop_model is None:
        hop_model={'r2_zhop_disabled':True}
    elif not isinstance(hop_model,dict) or not (
            hop_model=={'r2_zhop_disabled':True} or
            set(hop_model)=={'r2_zhop_height','r2_z_max'}):
        raise ValueError('invalid passage Z-hop contract')
    else:
        hop_model=dict(hop_model)
    if isinstance(arc_resolution,bool):raise ValueError('invalid passage arc resolution')
    opts=dict(initial_retract=0,paired_r2_retract=True,arc_resolution=arc_resolution,
              tick=tick,**hop_model)
    bottom=math.inf;top=-math.inf;count=0
    unknown_bottom=math.inf;unknown_top=-math.inf
    for seg in iter_reconstruct_deposition(block_factory(),**opts):
        if seg['role'] in OBJECT_ROLES:
            bottom=min(bottom,seg['start'][2],seg['end'][2])
            top=max(top,seg['start'][2],seg['end'][2]);count+=1
        elif seg['role'] not in EXTERNAL_ROLES:
            # These paths might belong to the object rather than a skirt,
            # support or tower. They cannot establish the object bounds, but
            # equally must not silently extend them beyond the reported entry.
            unknown_bottom=min(unknown_bottom,seg['start'][2],seg['end'][2])
            unknown_top=max(unknown_top,seg['start'][2],seg['end'][2])
    if not count:return {'status':'unknown','reason':'no labelled object deposition'}
    unknown_extent = unknown_bottom < bottom - .003 or unknown_top > top + .003
    if entry is not None and not bottom-.003 <= entry <= top+height+.003:
        return {'status':'unknown','reason':'sampled entry is outside labelled object height'}
    usable_height=(entry if entry is not None else top)-bottom
    required=COIN_LENGTH+(height if reach_bottom else 0.)
    if usable_height < required:
        if unknown_extent:
            return {'status':'unknown','reason':'unclassified deposition extends beyond labelled object height'}
        return {'status':'too_short','height':usable_height,'required':required}
    if side=='floor': z0,z1=bottom-height, bottom+COIN_LENGTH
    else:
        entry = top if entry is None else entry
        z0,z1=(bottom+height if reach_bottom else entry-COIN_LENGTH),entry+height
    margin=max(0.,width/2-.003)
    halfx,halfy=((COIN_LENGTH/2,COIN_WIDTH/2) if axis=='X' else (COIN_WIDTH/2,COIN_LENGTH/2))
    lo=(cx-halfx-margin,cy-halfy-margin,z0)
    hi=(cx+halfx+margin,cy+halfy+margin,z1+height)
    uncertain_lo=(lo[0],lo[1],lo[2]-unc)
    uncertain_hi=(hi[0],hi[1],hi[2]+unc)
    uncertain = None
    for seg in iter_reconstruct_deposition(block_factory(),**opts):
        if intersects_box(seg['start'],seg['end'],lo,hi):
            return {'status':'blocked','role':seg['role'] or 'UNKNOWN','line':seg['line'],
                    'height':top-bottom}
        if uncertain is None and unc and intersects_box(seg['start'],seg['end'],uncertain_lo,uncertain_hi):
            uncertain = {'status':'uncertain', 'role':seg['role'] or 'UNKNOWN',
                         'line':seg['line'], 'height':top-bottom, 'hop_uncertainty':unc}
    if unknown_extent:
        return {'status':'unknown','reason':'unclassified deposition extends beyond labelled object height'}
    return uncertain if uncertain is not None else {'status':'clear','height':top-bottom}
