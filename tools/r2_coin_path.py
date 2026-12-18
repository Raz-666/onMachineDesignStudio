"""Strict, read-only deposition reconstruction for future Range COIN analysis.

This is not wired to Range output and never changes G-code. It analyses a
caller-selected G-code block, not arbitrary start/end macros. The caller must
supply complete relevant blocks, a known initial retract debt, and the actual
Klipper arc resolution. Feature annotations are labels, not proof that a
path is safe to delete or that it belongs to the object's interior.
"""
import math
import re

from r2_path_preview import _PreviewShadow, _arc_points, _pairs

MAX_LINES = 2000000
MAX_LINE_BYTES = 1048576
MAX_SEGMENTS = 200000
MAX_PATH_WORK = 500000


def iter_reconstruct_deposition(lines, *, initial_retract, arc_resolution=None,
                           max_segments=MAX_SEGMENTS, paired_r2_retract=False,
                           r2_zhop_disabled=False, r2_zhop_height=None,
                           r2_z_max=None, tick=None):
    """Reconstruct explicit deposited XYZ segments for one self-contained block.

    Requires explicit XYZ/E modes and known coordinates before extrusion;
    Klipper millimetres and its initial XY arc plane are assumed. Negative E
    builds retract debt; positive E repays it before material can be deposited.
    Klipper arcs are expanded at the supplied machine resolution. Initial
    retract debt is mandatory, in filament mm. Axis G92, unknown commands,
    firmware retract, flow scaling and tool changes fail closed by default.
    paired_r2_retract is an explicit offline contract: the pinned R2 G10/G11
    macros and native Klipper firmware retract are installed, initial firmware
    retract and Z-hop states are clear, unretract extra is zero, and settings
    do not change. Only absolute-mode, travel-only pairs are admitted.
    If a paired travel changes Z, it must explicitly return to its original Z,
    unless r2_zhop_disabled explicitly contracts that Z-hop is off for the
    entire block. Alternatively r2_zhop_height and r2_z_max explicitly model
    an enabled, fixed R2 hop on a homed, printing machine with that Z limit.
    The machine state must actually match the selected contract. R2 feature
    and layer markers are treated as labels only under the stated assumption
    that active printer macros/overrides do not change the modelled geometry.

    Yields dictionaries with start/end tuples, deposited filament,
    source line and role. It does not decide bead width, exterior/interior,
    physical material flow, support, printability or which segments to remove.
    A successful reconstruction is therefore NOT authorization to publish.
    """
    from r2_postproc import TYPE_RE, _canon_type
    if isinstance(initial_retract, bool):
        raise ValueError('invalid initial retract debt')
    try:
        debt = float(initial_retract)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError('invalid initial retract debt') from exc
    if not math.isfinite(debt) or debt < 0:
        raise ValueError('invalid initial retract debt')
    if type(paired_r2_retract) is not bool or type(r2_zhop_disabled) is not bool:
        raise ValueError('invalid firmware retract contract')
    if (r2_zhop_disabled or r2_zhop_height is not None or r2_z_max is not None) and not paired_r2_retract:
        raise ValueError('Z-hop contract requires paired R2 retract')
    if r2_zhop_height is not None or r2_z_max is not None:
        if r2_zhop_disabled or isinstance(r2_zhop_height, bool) or isinstance(r2_z_max, bool):
            raise ValueError('invalid Z-hop contract')
        try: r2_zhop_height, r2_z_max = float(r2_zhop_height), float(r2_z_max)
        except (TypeError, ValueError, OverflowError) as exc: raise ValueError('invalid Z-hop contract') from exc
        if not all(math.isfinite(v) for v in (r2_zhop_height, r2_z_max)) or not 0 < r2_zhop_height <= 3 or r2_z_max <= 0:
            raise ValueError('invalid Z-hop contract')
    if type(max_segments) is not int or not 1 <= max_segments <= MAX_SEGMENTS:
        raise ValueError('invalid coin segment limit')
    if arc_resolution is not None:
        try: arc_resolution=float(arc_resolution)
        except (TypeError,ValueError,OverflowError) as exc: raise ValueError('invalid arc resolution') from exc
        if not math.isfinite(arc_resolution) or arc_resolution <= 0:
            raise ValueError('invalid arc resolution')
    state = _PreviewShadow(enable_arcs=True, verified_r2_passive=True,
                           klipper_passive=True)
    # Klipper's G20 is unsupported; its coordinate units are mm. We do not
    # assume either XYZ or E mode; the block has to state those explicitly.
    state.units_mm = 1.0
    state.arc_plane = 'XY'
    role = None
    segment_count = 0
    work = 0
    pair = None
    for number, raw in enumerate(lines, 1):
        if number > MAX_LINES or not isinstance(raw, str) or len(raw) > MAX_LINE_BYTES:
            raise ValueError('coin input line limit exceeded')
        if tick and number % 2048 == 0: tick()
        marker = TYPE_RE.match(raw)
        if marker:
            tag = marker.group(1).strip().upper()
            role = tag if re.fullmatch(r'C[1-9]',tag) else _canon_type(tag)
        text = raw.split(';',1)[0].strip()
        cmd = text.split(None,1)[0].upper() if text else ''
        if cmd == 'APPLY_TYPE':
            match = re.search(r'\bTYPE=([A-Za-z0-9_-]+)(?=\s|$)',text,re.I)
            if not match:
                raise ValueError('line %d: invalid feature marker' % number)
            tag=match.group(1).upper()
            role=tag if re.fullmatch(r'C[1-9]',tag) else _canon_type(tag)
        # G92 XYZ changes the coordinate origin; the shadow intentionally
        # tracks logical coordinates only. M221 and firmware retract can
        # alter the E/debt model, so reject rather than guessing.
        if text.upper() == 'G10' and paired_r2_retract:
            z=state.position['Z']
            if (pair is not None or state.xyz_absolute is not True or z is None or
                    abs(z-round(z,3)) > 1e-9 or debt > 1e-12):
                raise ValueError('line %d: unsafe firmware retract start' % number)
            pair={'z':z,'returned':True,'lifted':False}
            if r2_zhop_height is not None and r2_zhop_height > .05 and z > .05 and z+r2_zhop_height < r2_z_max:
                pair['lifted'] = True
                state.position['Z'] = round(z+r2_zhop_height, 3)
                state.feed_mm_min = 6000.
            continue
        if text.upper() == 'G11' and paired_r2_retract:
            if (pair is None or state.xyz_absolute is not True or state.position['Z'] is None or
                    (not r2_zhop_disabled and r2_zhop_height is None and
                     (not pair['returned'] or abs(state.position['Z']-pair['z'])>1e-9))):
                raise ValueError('line %d: unsafe firmware retract return' % number)
            if r2_zhop_height is not None and pair['lifted']:
                if abs(state.position['Z'] - (round(pair['z'], 3)+r2_zhop_height)) <= .06:
                    state.position['Z'] = round(pair['z'], 3)
            pair=None
            # R2 G11 may itself move Z at F6000. The subsequent feed cannot be
            # inferred without knowing whether that conditional branch ran.
            state.feed_mm_min=None
            continue
        if cmd in ('M221','G10','G11'):
            raise ValueError('line %d: unmodelled flow or firmware retract' % number)
        rec = state.process(raw, number)
        kind = rec.get('kind')
        if rec.get('command') in ('M221','G10','G11'):
            raise ValueError('line %d: unmodelled flow or firmware retract' % number)
        if kind == 'coordinate_reset' and any(axis in rec.get('parameters',{}) for axis in 'XYZ'):
            raise ValueError('line %d: unnormalised XYZ coordinate reset' % number)
        if kind in ('unknown','tool','home','motors_off','firmware_retract'):
            raise ValueError('line %d: %s' % (number, rec.get('reason','unsupported state')))
        if pair is not None:
            if kind in ('move','arc'):
                params=rec.get('parameters',{})
                if kind != 'move' or 'E' in params or state.xyz_absolute is not True:
                    raise ValueError('line %d: unsafe motion while firmware retracted' % number)
                if 'Z' in params:
                    pair['returned']=(rec['end_mm']['Z'] is not None and abs(rec['end_mm']['Z']-pair['z']) <= 1e-9)
            elif kind == 'non_motion_event' and rec.get('command') in ('M204','M106','M107','M104','M109','M140','M190','M400'):
                pass
            elif kind not in ('comment','verified_r2_passive','klipper_passive'):
                raise ValueError('line %d: unsupported state while firmware retracted' % number)
        if kind not in ('move','arc'):
            continue
        delta=rec.get('commanded_e_delta_mm')
        if delta is None:
            raise ValueError('line %d: unknown extruder position' % number)
        if delta < 0:
            debt += -delta
            if not math.isfinite(debt): raise ValueError('line %d: retract overflow' % number)
            continue
        if delta == 0:
            continue
        start,end=rec['start_mm'],rec['end_mm']
        if any(point[a] is None for point in (start,end) for a in 'XYZ'):
            raise ValueError('line %d: unknown coordinate during extrusion' % number)
        if kind == 'arc':
            if arc_resolution is None:
                raise ValueError('line %d: Klipper arc resolution required' % number)
            plane=rec.get('plane','XY');normal=_PreviewShadow._planes[plane][2]
            length=math.hypot(rec['arc_length_mm'], end[normal]-start[normal])
            steps=max(1,int(math.floor(length/arc_resolution)))
            if steps > max_segments:
                raise ValueError('line %d: arc exceeds segment limit' % number)
            points=_arc_points(rec,resolution_mm=arc_resolution,tick=tick)
        else:
            steps=1
            points=iter((tuple(start[a] for a in 'XYZ'),tuple(end[a] for a in 'XYZ')))
        work += steps
        if work > MAX_PATH_WORK:
            raise ValueError('coin reconstruction work limit exceeded')
        # Klipper divides arc E equally per planner chord. Debt can be
        # exhausted partway through a chord, then only the trailing fraction
        # is treated as deposited material.
        e_per=delta/steps
        for a,b in _pairs(points):
            paid=min(debt,e_per);debt-=paid; deposited=e_per-paid
            if deposited <= 1e-12:continue
            if math.dist(a,b) <= 1e-12:
                raise ValueError('line %d: stationary extrusion is not modelled' % number)
            t=paid/e_per
            a=tuple(x+t*(y-x) for x,y in zip(a,b))
            if segment_count >= max_segments:
                raise ValueError('coin segment limit exceeded')
            segment_count += 1
            yield {'start':a,'end':b,'e':deposited,'role':role,
                   'line':number,'feed':rec.get('feed_mm_min')}
    if pair is not None:
        raise ValueError('unclosed firmware retract pair')


def reconstruct_deposition(lines, **kwargs):
    """Materialize the strict deposition stream for analysis callers."""
    return list(iter_reconstruct_deposition(lines, **kwargs))


def analyse_coin_block(lines, *, initial_retract, shape, origin, cell_size,
                       bead_width, layer_height, margin=0.0,
                       arc_resolution=None, max_segments=MAX_SEGMENTS,
                       paired_r2_retract=False, r2_zhop_disabled=False,
                       r2_zhop_height=None, r2_z_max=None, tick=None):
    """Strictly reconstruct a block and conservatively rasterize its deposition.

    A ValueError means no result is suitable for clearance analysis. The
    result is an intermediate model only: the caller must establish that the
    block covers every relevant path, its initial state and physical material
    geometry are known, and that its coordinate frame is valid throughout.
    """
    from r2_coin_geometry import rasterize_bead_envelopes
    segments = reconstruct_deposition(lines,initial_retract=initial_retract,
                                     arc_resolution=arc_resolution,
                                     max_segments=max_segments,
                                     paired_r2_retract=paired_r2_retract,
                                     r2_zhop_disabled=r2_zhop_disabled,
                                     r2_zhop_height=r2_zhop_height, r2_z_max=r2_z_max,tick=tick)
    occupied = rasterize_bead_envelopes(shape,origin,cell_size,
                                         ((s['start'],s['end']) for s in segments),
                                         bead_width=bead_width,layer_height=layer_height,
                                         margin=margin,tick=tick)
    return {'segments':segments,'occupancy':occupied}
