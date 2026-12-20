#!/usr/bin/env python3
"""Manual experimental 3-D COIN cut on a generated Range file.

This does not search for a surface or prove a connected cavity, fit, support,
strength or printability. The user supplies the box and actual Z-hop model.
The source remains unchanged; output is never overwritten or started.
"""
import argparse
import math
import os
from pathlib import Path
import tempfile

from r2_coin_rewrite import TOP_SLOT_MAX_INPUT_BYTES, rewrite_top_slot_block
from r2_output_group import publish_group


def make_manual_top_slot(source, destination, lower, upper, *, clearance,
                         zhop, z_max=None, arc_resolution=None):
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
    # Read at most one byte beyond the bound even if the file grows in flight.
    with source.open('rb') as inp:
        raw = inp.read(TOP_SLOT_MAX_INPUT_BYTES + 1)
    if len(raw) > TOP_SLOT_MAX_INPUT_BYTES:
        raise ValueError('top slot input byte limit exceeded')
    text = raw.decode('utf-8')
    lines = text.splitlines(keepends=True)
    if not any('; R2-RANGE' in line for line in lines):
        raise ValueError('expected a generated R2 Range file')
    starts = [i for i, line in enumerate(lines) if line.strip().startswith('PRINT_START ')]
    ends = [i for i, line in enumerate(lines) if line.strip().split(';', 1)[0].strip() == 'PRINT_END']
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError('expected exactly one ordered PRINT_START and PRINT_END')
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
    # Any old estimated passage describes a different geometry. Other Range
    # notes, including unsuccessful body hollowing, remain useful and intact.
    def keep(line):
        return not (line.startswith('; R2-RANGE note: COIN ') and 'path estimate:' in line)
    prefix = [line for line in lines[:starts[0]+1] if keep(line)]
    body = [line for line in lines[starts[0]+1:ends[0]] if keep(line)]
    suffix = [line for line in lines[ends[0]:] if keep(line)]
    result, count = rewrite_top_slot_block(body, lower, upper, clearance=clearance,
        arc_resolution=arc_resolution, paired_r2_retract=True, **hop)
    note = ('; R2-RANGE manual 3D COIN: %d moves cut; box %s to %s; '
            'clearance %.4fmm; Z-hop model %s; walls/support retained; '
            'cavity, fit and roof NOT verified\n' %
            (count, ','.join('%.4f' % v for v in lower),
             ','.join('%.4f' % v for v in upper), clearance, hop_note))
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
        publish_group([(temporary, str(destination))])
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass
    return count


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', help='generated R2 Range G-code')
    parser.add_argument('destination', help='new output G-code; never overwritten')
    parser.add_argument('--lower', type=float, nargs=3, required=True, metavar=('X', 'Y', 'Z'))
    parser.add_argument('--upper', type=float, nargs=3, required=True, metavar=('X', 'Y', 'Z'))
    parser.add_argument('--clearance', type=float, required=True, help='additional cut clearance in mm')
    hops = parser.add_mutually_exclusive_group(required=True)
    hops.add_argument('--zhop-off', action='store_true', help='explicitly assume the printer Z-hop is off')
    hops.add_argument('--zhop', type=float, help='actual fixed R2 Z-hop in mm')
    parser.add_argument('--z-max', type=float, help='actual machine Z maximum (required with --zhop)')
    parser.add_argument('--arc-resolution', type=float, help='actual Klipper arc resolution if arcs are present')
    args = parser.parse_args(argv)
    try:
        count = make_manual_top_slot(args.source, args.destination, args.lower, args.upper,
            clearance=args.clearance, zhop='off' if args.zhop_off else args.zhop,
            z_max=args.z_max, arc_resolution=args.arc_resolution)
    except (OSError, ValueError, RuntimeError, UnicodeError) as exc:
        parser.exit(1, '3D COIN cut not published: %s\n' % exc)
    print('Created %s (%d modified moves). Experimental: cavity, fit and roof are not verified.' %
          (args.destination, count))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
