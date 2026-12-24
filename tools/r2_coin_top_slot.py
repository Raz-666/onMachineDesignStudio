#!/usr/bin/env python3
"""Experimental manual or sampled-surface 3-D COIN cut on a Range file.

The optional search is heuristic and does not prove a surface, connected
cavity, fit, support, strength or printability. Supply the actual Z-hop model.
The source remains unchanged; output is never overwritten or started.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

from r2_coin_rewrite import TOP_SLOT_MAX_INPUT_BYTES, rewrite_top_slot_block
from r2_output_group import publish_group


def _read_range(source):
    # Bound memory and parse the exact bytes used for selection or rewriting.
    with Path(source).open('rb') as inp:
        raw = inp.read(TOP_SLOT_MAX_INPUT_BYTES + 1)
    if len(raw) > TOP_SLOT_MAX_INPUT_BYTES:
        raise ValueError('top slot input byte limit exceeded')
    lines = raw.decode('utf-8').splitlines(keepends=True)
    if not any('; R2-RANGE' in line for line in lines):
        raise ValueError('expected a generated R2 Range file')
    starts = [i for i, line in enumerate(lines) if line.strip().startswith('PRINT_START ')]
    ends = [i for i, line in enumerate(lines) if line.strip().split(';', 1)[0].strip() == 'PRINT_END']
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError('expected exactly one ordered PRINT_START and PRINT_END')
    return raw, lines, starts[0], ends[0]


_FLOOR_GEOMETRY = '; R2-RANGE coin-floor-geometry-v1: '


def _floor_geometry(lines, start):
    """Read one bounded diagnostic marker, never an authorization to print.

    Old files have none. Duplicate, misplaced, malformed, or out-of-range
    markers produce no estimate; user-supplied comments cannot prove geometry.
    """
    matches=[(i,line[len(_FLOOR_GEOMETRY):].strip()) for i,line in enumerate(lines)
             if line.startswith(_FLOOR_GEOMETRY)]
    if len(matches)!=1 or matches[0][0]>=start or len(matches[0][1])>512:
        return None
    try:
        pairs=json.loads(matches[0][1],object_pairs_hook=lambda values:values)
        if (not isinstance(pairs,list) or len(pairs)!=3 or
                any(not isinstance(p,(tuple,list)) or len(p)!=2 for p in pairs)):
            return None
        obj=dict(pairs)
        if set(obj)!={'cx','cy','axis'} or obj['axis'] not in ('X','Y'):
            return None
        if any(type(obj[k]) not in (int,float) or not math.isfinite(obj[k]) or abs(obj[k])>1000000
               for k in ('cx','cy')):
            return None
        return (float(obj['cx']),float(obj['cy'])),obj['axis']
    except (ValueError,TypeError,OverflowError,RecursionError):
        return None


def _hop_contract(zhop, z_max):
    if zhop == 'off':
        if z_max is not None:
            raise ValueError('z_max is not used when Z-hop is off')
        hop = {'r2_zhop_disabled': True}
        hop_note = 'off'
    else:
        if isinstance(zhop, bool):
            raise ValueError('invalid Z-hop')
        try:
            height = float(zhop)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError('invalid Z-hop') from exc
        if not math.isfinite(height) or height <= 0 or z_max is None:
            raise ValueError('positive Z-hop and z_max required')
        hop = {'r2_zhop_height': height, 'r2_z_max': z_max}
        hop_note = '%.6g' % height
    return hop, hop_note


def make_manual_top_slot(source, destination, lower, upper, *, clearance,
                         zhop, z_max=None, arc_resolution=None,
                         expected_source_sha256=None, require_changed=False,
                         search_info=None, passage_info=None, tick=None):
    """Write a manually positioned experimental cut to a new Range file.

    `zhop` is either 'off' or a positive height in mm; the latter requires the
    actual configured z_max. R2's other paired-retract assumptions in
    iter_reconstruct_deposition must also hold. The bounded input is loaded
    once and all output is staged before publication; an existing destination
    and the original source are never replaced.
    """
    import r2_postproc as pp
    from r2_coin_geometry import _point, outside_box_intervals
    lower, upper = _point(lower, 'lower bound'), _point(upper, 'upper bound')
    if isinstance(clearance, bool):
        raise ValueError('invalid clearance')
    outside_box_intervals((0, 0, 0), (0, 0, 0), lower, upper, clearance=clearance)
    clearance = float(clearance)
    source, destination = Path(source), Path(destination)
    if tick: tick()
    raw, lines, start, end = _read_range(source)
    if tick: tick()
    if expected_source_sha256 is not None and hashlib.sha256(raw).hexdigest() != expected_source_sha256:
        raise ValueError('source changed after surface search')
    hop, hop_note = _hop_contract(zhop, z_max)
    # A top cut can invalidate the floor corridor too. Recompute against the
    # final staged body if a single valid floor marker and passage assumptions
    # exist; otherwise preserve an explicit warning instead of stale results.
    floor_geometry=_floor_geometry(lines,start) if passage_info is not None else None
    floor_declared=any('floor opening COIN' in line for line in lines[:start])
    invalidated_floor=any(line.startswith('; R2-RANGE note: COIN floor path estimate:') for line in lines)
    invalidated_top=any(line.startswith(('; R2-RANGE note: COIN top path estimate:',
                                          '; R2-RANGE sampled COIN path estimate:')) for line in lines)
    def keep(line):
        if (floor_geometry is not None and
                line.startswith('; R2-RANGE note: COIN floor passage estimate invalidated by a later 3D cut;')):
            return False
        if (passage_info is not None and
                line.startswith('; R2-RANGE note: COIN top passage estimate invalidated by a later 3D cut;')):
            return False
        return not (('path estimate:' in line) and
                    (line.startswith('; R2-RANGE note: COIN ') or
                     line.startswith('; R2-RANGE sampled COIN path estimate:')))
    prefix = [line for line in lines[:start+1] if keep(line)]
    body = [line for line in lines[start+1:end] if keep(line)]
    suffix = [line for line in lines[end:] if keep(line)]
    result, count = rewrite_top_slot_block(body, lower, upper, clearance=clearance,
        arc_resolution=arc_resolution, paired_r2_retract=True, tick=tick, **hop)
    if require_changed and count == 0:
        raise ValueError('sampled cut did not intersect eligible deposition')
    label = 'sampled 3D COIN' if require_changed else 'manual 3D COIN'
    note = ('; R2-RANGE %s: %d moves cut; box %s to %s; '
            'clearance %.4fmm; Z-hop model %s; walls/support retained; '
            'cavity, fit and roof NOT verified\n' %
            (label, count, ','.join('%.4f' % v for v in lower),
             ','.join('%.4f' % v for v in upper), clearance, hop_note))
    def retained_warning(phrase):
        return any(phrase in line for group in (prefix,body,suffix) for line in group)
    if (invalidated_floor or floor_declared) and floor_geometry is None and not retained_warning('COIN floor passage estimate invalidated by a later 3D cut'):
        note += ('; R2-RANGE note: COIN floor passage estimate invalidated by a later 3D cut; '
                 'not recomputed, floor path remains unverified\n')
    if invalidated_top and passage_info is None and not retained_warning('COIN top passage estimate invalidated by a later 3D cut'):
        note += ('; R2-RANGE note: COIN top passage estimate invalidated by a later 3D cut; '
                 'not recomputed, top path remains unverified\n')
    if search_info is not None:
        width, cell, rim, span = search_info
        note += ('; R2-RANGE sampled COIN search: bead %.4fmm, grid %.4fmm, rim %d cells, '
                 'height span %.4fmm; solid infill may be internal; surface and coin passage NOT verified\n' %
                 (width, cell, rim, span))
    if passage_info is not None:
        from r2_coin_clearance import estimate_straight_passage
        center, axis, entry_z, width, layer_height = passage_info
        try:
            estimate=estimate_straight_passage(lambda: iter(result),center,'top',
                bead_width=width,layer_height=layer_height,coin_axis=axis,entry_z=entry_z,
                reach_bottom=True,hop_model=hop,arc_resolution=arc_resolution,tick=tick)
            state=estimate['status']
            if state in ('blocked','uncertain'):
                detail='%s: %s at body line %d' % (state,estimate['role'],estimate['line'])
            elif state=='too_short':
                detail='too_short: %.2fmm below entry, %.2fmm required' % (estimate['height'],estimate['required'])
            elif state=='clear':
                detail='no paths found in straight upright sweep to near lowest object layer'
            else:
                detail='unknown: '+estimate.get('reason','not computed')
        except (ValueError,UnicodeError) as exc:
            detail='unknown: '+str(exc)
        # Generated comments never carry untrusted newlines from parser errors.
        detail=' '.join(detail.split())[:200]
        note += ('; R2-RANGE sampled COIN path estimate: %s; entry Z %.4f, axis %s, '
                 'bead %.4f, layer %.4f mm; fixed upright sweep to one layer above lowest object path, '
                 'Z-hop model %s, arc resolution %s, plus 6.2mm Z uncertainty; NOT a physical fit or cavity proof\n' %
                 (detail,entry_z,axis,width,layer_height,hop_note,
                  'unknown' if arc_resolution is None else '%.6g' % float(arc_resolution)))
        if floor_geometry is not None:
            floor_center,floor_axis=floor_geometry
            try:
                floor=estimate_straight_passage(lambda: iter(result),floor_center,'floor',
                    bead_width=width,layer_height=layer_height,coin_axis=floor_axis,
                    hop_model=hop,arc_resolution=arc_resolution,tick=tick)
                state=floor['status']
                if state in ('blocked','uncertain'):
                    floor_detail='%s: %s at body line %d' % (state,floor['role'],floor['line'])
                elif state=='too_short':
                    floor_detail='too_short: %.2fmm, %.2fmm required' % (floor['height'],floor['required'])
                elif state=='clear':
                    floor_detail='no paths found in initial upright corridor'
                else:
                    floor_detail='unknown: '+floor.get('reason','not computed')
            except (ValueError,UnicodeError) as exc:
                floor_detail='unknown: '+str(exc)
            floor_detail=' '.join(floor_detail.split())[:200]
            note += ('; R2-RANGE note: COIN floor path estimate: %s; recomputed after 3D cut '
                     'using recorded center %.6g,%.6g and axis %s; assumed bead %.4f, layer %.4f mm; '
                     'Z-hop %s, arc resolution %s, 6.2mm Z uncertainty; NOT a physical fit or cavity proof\n' %
                     (floor_detail,*floor_center,floor_axis,width,layer_height,hop_note,
                      'unknown' if arc_resolution is None else '%.6g' % float(arc_resolution)))
    # Materialize only in a private file in the output directory; finalize
    # derived metadata before linking, and never overwrite a destination.
    fd, temporary = tempfile.mkstemp(prefix='.r2coin3d-', suffix='.gcode',
                                      dir=str(destination.parent or Path('.')))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as out:
            out.writelines(prefix)
            out.writelines(result)
            if result and not result[-1].endswith(('\n', '\r')):
                out.write('\n')
            out.write(note)
            out.writelines(suffix)
        status = pp._meta_finalize(temporary, force=True)
        if status not in ('meta', 'same', 'own'):
            raise RuntimeError('metadata failed; no output published (%s)' % status)
        if tick: tick()
        publish_group([(temporary, str(destination))])
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return count


def suggest_top_slot(source, *, bead_width, depth, clearance, zhop, z_max=None,
                     arc_resolution=None, cell_size=1.0, rim_cells=1,
                     max_height_span=2.0, tick=None):
    """Return a sampled high-surface candidate and source digest; no file written."""
    from r2_coin_path import reconstruct_deposition
    from r2_coin_surface import propose_top_slot
    hop, _ = _hop_contract(zhop, z_max)
    if tick: tick()
    raw, lines, start, end = _read_range(source)
    segments = reconstruct_deposition(lines[start+1:end], initial_retract=0,
        paired_r2_retract=True, arc_resolution=arc_resolution, tick=tick, **hop)
    candidate = propose_top_slot(segments, bead_width=bead_width, depth=depth,
        clearance=clearance, cell_size=cell_size, rim_cells=rim_cells,
        max_height_span=max_height_span, tick=tick)
    return candidate, hashlib.sha256(raw).hexdigest()


def make_searched_top_slot(source, destination, *, bead_width, depth, clearance,
                           zhop, z_max=None, arc_resolution=None, cell_size=1.0,
                           rim_cells=1, max_height_span=2.0, passage_layer_height=None, tick=None):
    """Search and publish an experimental 3-D cut, with no automatic print start."""
    if passage_layer_height is not None:
        if isinstance(passage_layer_height,bool):raise ValueError('invalid passage layer height')
        try: passage_layer_height=float(passage_layer_height)
        except (TypeError,ValueError,OverflowError) as exc:raise ValueError('invalid passage layer height') from exc
        if not math.isfinite(passage_layer_height) or passage_layer_height<=0:
            raise ValueError('invalid passage layer height')
    candidate, digest = suggest_top_slot(source, bead_width=bead_width, depth=depth,
        clearance=clearance, zhop=zhop, z_max=z_max, arc_resolution=arc_resolution,
        cell_size=cell_size, rim_cells=rim_cells, max_height_span=max_height_span, tick=tick)
    if candidate is None:
        raise ValueError('no suitable sampled top surface found')
    passage_info=None
    if passage_layer_height is not None:
        lo,hi=candidate['lower'],candidate['upper']
        passage_info=(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2),candidate['axis'],
                      candidate['surface_max'],float(bead_width),passage_layer_height)
    count = make_manual_top_slot(source, destination, candidate['lower'], candidate['upper'],
        clearance=clearance, zhop=zhop, z_max=z_max, arc_resolution=arc_resolution,
        expected_source_sha256=digest, require_changed=True,
        search_info=(float(bead_width), float(cell_size), rim_cells, float(max_height_span)),
        passage_info=passage_info, tick=tick)
    return candidate, count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', help='generated R2 Range G-code')
    parser.add_argument('destination', help='new output G-code; never overwritten')
    parser.add_argument('--lower', type=float, nargs=3, metavar=('X', 'Y', 'Z'))
    parser.add_argument('--upper', type=float, nargs=3, metavar=('X', 'Y', 'Z'))
    parser.add_argument('--auto', action='store_true', help='sample labelled top paths for an experimental high slot')
    parser.add_argument('--bead-width', type=float, help='assumed physical bead width in mm, required with --auto')
    parser.add_argument('--depth', type=float, help='vertical cut depth below sampled surface, required with --auto')
    parser.add_argument('--cell-size', type=float, default=1.0, help='sample grid spacing in mm (default 1)')
    parser.add_argument('--rim-cells', type=int, default=1, help='sampled border width in cells (default 1)')
    parser.add_argument('--height-span', type=float, default=2.0, help='maximum sampled height difference in mm')
    parser.add_argument('--passage-layer-height', type=float, help='assumed layer height for a non-blocking straight passage estimate (auto only)')
    parser.add_argument('--clearance', type=float, required=True, help='additional cut clearance in mm')
    hops = parser.add_mutually_exclusive_group(required=True)
    hops.add_argument('--zhop-off', action='store_true', help='explicitly assume the printer Z-hop is off')
    hops.add_argument('--zhop', type=float, help='actual fixed R2 Z-hop in mm')
    parser.add_argument('--z-max', type=float, help='actual machine Z maximum (required with --zhop)')
    parser.add_argument('--arc-resolution', type=float, help='actual Klipper arc resolution if arcs are present')
    args = parser.parse_args(argv)
    try:
        hop = 'off' if args.zhop_off else args.zhop
        if args.auto:
            if args.lower is not None or args.upper is not None or args.bead_width is None or args.depth is None:
                raise ValueError('--auto needs --bead-width and --depth, and cannot use --lower or --upper')
            candidate, count = make_searched_top_slot(args.source, args.destination,
                bead_width=args.bead_width, depth=args.depth, clearance=args.clearance,
                zhop=hop, z_max=args.z_max, arc_resolution=args.arc_resolution,
                cell_size=args.cell_size, rim_cells=args.rim_cells, max_height_span=args.height_span,
                passage_layer_height=args.passage_layer_height)
            print('Sampled candidate %s: %s to %s, surface %.3f..%.3f mm' %
                  (candidate['axis'],candidate['lower'],candidate['upper'],
                   candidate['surface_min'],candidate['surface_max']))
        else:
            if args.lower is None or args.upper is None or args.bead_width is not None or args.depth is not None or args.passage_layer_height is not None:
                raise ValueError('manual cut needs --lower and --upper; --depth, --bead-width and --passage-layer-height require --auto')
            count = make_manual_top_slot(args.source, args.destination, args.lower, args.upper,
                clearance=args.clearance, zhop=hop, z_max=args.z_max, arc_resolution=args.arc_resolution)
    except (OSError, ValueError, RuntimeError, UnicodeError) as exc:
        parser.exit(1, '3D COIN cut not published: %s\n' % exc)
    print('Created %s (%d modified moves). Experimental: cavity, fit and roof are not verified.' %
          (args.destination, count))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
