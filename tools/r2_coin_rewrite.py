"""Experimental, fail-closed block rewrite for Range coin geometry.

This is an experimental toolpath primitive: it does not establish interior
classification, complete coverage,
physical bead dimensions, collision avoidance or roof printability. Callers
must supply a complete self-contained block and an independently proven box
and eligible feature roles. Range uses the planar vertical-column variant
with an explicit per-file result note and preserves the original on failure.
"""
import math
import itertools
import re

from r2_coin_geometry import split_extrusion_at_box
from r2_coin_path import iter_reconstruct_deposition
from r2_path_preview import _PreviewShadow

# Only paths explicitly identified as interior material may be cut. Never
# infer interior from an unknown label, and never cut walls or supports.
INTERIOR_ROLES = frozenset(('INFILL', 'INFILL-SOLID', 'INFILL-SPARSE'))
# This wider set is available only through the separate experimental surface
# API below, never through the existing interior-only Range column path.
TOP_SLOT_ROLES = INTERIOR_ROLES | frozenset(('SURFACE-TOP',))
TOP_SLOT_MAX_INPUT_BYTES = 8 * 1024 * 1024


def _rewrite_box_stream(lines, analysis_lines, sink, lower, upper, *, roles, clearance=0.0,
                      arc_resolution=None, paired_r2_retract=False, r2_zhop_disabled=False,
                      r2_zhop_height=None, r2_z_max=None,
                      _vertical_invariant=False, eligible_lines=None, tick=None,
                      _allowed_roles=INTERIOR_ROLES):
    """Return (new_lines, changed_count) for a restricted block.

    Straight G1 moves and Klipper arcs with a supplied resolution, in absolute
    XYZ and known E mode without retract debt, can be altered. All other lines are copied verbatim. A
    modified line must contain only X/Y/Z/E/F parameters and a numeric feed.
    Outside pieces preserve proportional filament; inside pieces become
    travel. The caller owns all higher-level safety obligations. Strings
    returned are complete lines (with their original newline convention).
    """
    if isinstance(clearance, bool): raise ValueError('invalid clearance')
    try: clearance = float(clearance)
    except (TypeError, ValueError, OverflowError) as exc: raise ValueError('invalid clearance') from exc
    if not math.isfinite(clearance) or clearance < 0: raise ValueError('invalid clearance')
    try: roles = frozenset(roles)
    except TypeError as exc: raise ValueError('invalid roles') from exc
    if not roles or not roles <= _allowed_roles:
        raise ValueError('only explicitly selected eligible roles may be cut')
    # One source pass reconstructs the state while a second emits. Only one
    # source line's planner chords are held at once. The caller MUST write to
    # a private staging file and publish only after this function returns: a
    # late parse error invalidates the entire intermediate output.
    segments = iter_reconstruct_deposition(analysis_lines, initial_retract=0,
                                       arc_resolution=arc_resolution,
                                       paired_r2_retract=paired_r2_retract,
                                       r2_zhop_disabled=r2_zhop_disabled,
                                       r2_zhop_height=r2_zhop_height, r2_z_max=r2_z_max, tick=tick)
    groups = itertools.groupby(segments, key=lambda seg: seg['line'])
    next_group = next(groups, None)
    state = _PreviewShadow(enable_arcs=True, verified_r2_passive=True,
                           klipper_passive=True)
    state.units_mm = 1.0
    state.arc_plane = 'XY'
    changed = 0
    for number, raw in enumerate(lines, 1):
        if tick and number % 2048 == 0: tick()
        command = raw.split(';', 1)[0].strip().upper()
        if paired_r2_retract and command in ('G10', 'G11'):
            # Reconstruction above has already validated the entire pair.
            if command == 'G11': state.feed_mm_min = None
            sink.write(raw)
            continue
        rec = state.process(raw, number)
        candidates = ()
        if next_group is not None and next_group[0] == number:
            candidates = list(next_group[1])
            next_group = next(groups, None)
        selected = [seg for seg in candidates if seg['role'] in roles and
                    (eligible_lines is None or eligible_lines[0] <= number < eligible_lines[1])]
        if not selected:
            sink.write(raw)
            continue
        # Decide geometry before imposing restrictions: unchanged paths are
        # copied exactly, even if a future input uses absolute extrusion.
        if len(selected) != len(candidates):
            raise ValueError('line %d: inconsistent feature classification' % number)
        # Expand slightly so coordinate rounding cannot move an emitted bead
        # centreline into the caller's original keep-out. For an arc, the
        # reader yields exactly the Klipper planner chords at the declared
        # resolution, each with its own proportional E.
        parts = []
        for seg in selected:
            parts.extend(split_extrusion_at_box(seg['start'], seg['end'], seg['e'],
                         lower, upper, clearance=clearance + 2e-9))
        if all(p['kind'] == 'extrude' for p in parts):
            sink.write(raw)
            continue
        params = rec.get('parameters', {})
        if _vertical_invariant and ('Z' in params or
                (rec.get('kind') == 'arc' and rec.get('plane') != 'XY')):
            raise ValueError('line %d: vertical column cut needs planar source moves' % number)
        delta = rec.get('commanded_e_delta_mm')
        if (rec.get('kind') not in ('move', 'arc') or rec.get('command') not in ('G1', 'G2', 'G3') or
                state.xyz_absolute is not True or state._effective_e_absolute() is None or
                set(params) - set('XYZEFIJK') or delta is None or delta <= 0 or
                not math.isclose(delta, sum(seg['e'] for seg in selected), rel_tol=1e-10, abs_tol=1e-10)):
            raise ValueError('line %d: unsupported cut movement or retract debt' % number)
        # Refuse lexical forms the parser could interpret differently from the
        # firmware. Compact words and comments are valid, arbitrary suffixes
        # or checksums are not part of this writer's contract.
        code, sep, comment = raw.rstrip('\r\n').partition(';')
        if not re.fullmatch(r'\s*G[123](?:\s*[XYZEFIJK][-+]?(?:\d+(?:\.\d*)?|\.\d+))+\s*', code, re.I):
            raise ValueError('line %d: unsupported cut syntax' % number)
        letters = re.findall(r'([XYZEFIJK])\s*[-+]?(?:\d+(?:\.\d*)?|\.\d+)', code[re.search(r'G[123]', code, re.I).end():], re.I)
        if len(letters) != len(set(letter.upper() for letter in letters)):
            raise ValueError('line %d: duplicate movement parameter' % number)
        newline = '\r\n' if raw.endswith('\r\n') else ('\n' if raw.endswith('\n') else '')
        absolute_e = state._effective_e_absolute() is True
        if absolute_e:
            # Retain the exact source E word when restoring the logical
            # coordinate: future absolute E moves must see the original target.
            eword = re.search(r'E([-+]?(?:\d+(?:\.\d*)?|\.\d+))', code, re.I)
            if not eword: raise ValueError('line %d: missing absolute E' % number)
            sink.write('M83' + (newline or '\n'))
        for i, part in enumerate(parts):
            # Do not add a Z command to an XY-only source move: R2's
            # runtime Z-hop may change physical Z without a source Z word.
            # Arcs need both coordinates of their selected plane.
            axes = set(params) & set('XYZ')
            if rec.get('kind') == 'arc':
                axes.update(_PreviewShadow._planes[rec.get('plane', 'XY')][:2])
            words = ['G1'] + [axis + ('%.9f' % value)
                              for axis, value in zip('XYZ', part['end']) if axis in axes]
            if part['kind'] == 'extrude':
                if round(part['filament'], 10) <= 0:
                    raise ValueError('line %d: cut extrusion below output precision' % number)
                words.append('E%.10f' % part['filament'])
            if i == 0 and 'F' in params: words.append('F%.9f' % params['F'])
            if i == 0 and sep: words.append(';' + comment)
            # Always terminate intermediate lines, including a final source
            # line with no trailing newline.
            sink.write(' '.join(words) + (newline or ('\n' if i < len(parts)-1 or absolute_e else '')))
        if absolute_e:
            sink.write('M82' + (newline or '\n'))
            sink.write('G92 E' + eword.group(1) + newline)
        changed += 1
    if next_group is not None:
        raise ValueError('coin analysis and output streams differ')
    return changed


def rewrite_box_block(lines, lower, upper, **kwargs):
    """Materialize a restricted rewrite; no partial result on errors."""
    from io import StringIO
    if '_allowed_roles' in kwargs:
        raise ValueError('interior rewrite cannot change the allowed roles')
    lines = list(lines)
    output = StringIO()
    changed = _rewrite_box_stream(iter(lines), iter(lines), output, lower, upper, **kwargs)
    return output.getvalue().splitlines(keepends=True), changed


def rewrite_top_slot_block(lines, lower, upper, *, clearance, arc_resolution=None,
                           paired_r2_retract=False, r2_zhop_disabled=False,
                           r2_zhop_height=None, r2_z_max=None, tick=None):
    """Experimental offline 3-D top-slot cut, never used by Range publication.

    The caller supplies a complete block, a previously chosen box and a bead
    clearance. This does not locate or certify a surface, preserve strength,
    prove a cavity or produce a printable part. Only labelled top surface and
    infill paths may change; walls, bottom, supports and unknown roles are kept.
    With firmware retract, a definite Z-hop contract is mandatory because this
    is a finite-Z cut, unlike the Z-independent Range column. The result is
    returned only after the complete block is validated, or not at all.
    """
    from io import StringIO
    from r2_coin_path import MAX_LINES, MAX_LINE_BYTES
    from r2_coin_geometry import _point, outside_box_intervals
    lower, upper = _point(lower, 'lower bound'), _point(upper, 'upper bound')
    if isinstance(clearance, bool):
        raise ValueError('invalid clearance')
    outside_box_intervals((0, 0, 0), (0, 0, 0), lower, upper, clearance=clearance)
    if paired_r2_retract and not (r2_zhop_disabled or r2_zhop_height is not None):
        raise ValueError('top slot requires an explicit Z-hop contract')
    # This experimental in-memory API may not materialize an unbounded source.
    materialized=[]
    total=0
    for number, line in enumerate(lines, 1):
        if not isinstance(line,str) or number>MAX_LINES or len(line)>MAX_LINE_BYTES:
            raise ValueError('top slot input line limit exceeded')
        total += len(line.encode('utf-8'))
        if total>TOP_SLOT_MAX_INPUT_BYTES:
            raise ValueError('top slot input byte limit exceeded')
        materialized.append(line)
        if tick and number%2048==0:tick()
    lines=materialized
    output = StringIO()
    changed = _rewrite_box_stream(iter(lines), iter(lines), output, lower, upper,
        roles=TOP_SLOT_ROLES, clearance=clearance, arc_resolution=arc_resolution,
        paired_r2_retract=paired_r2_retract, r2_zhop_disabled=r2_zhop_disabled,
        r2_zhop_height=r2_zhop_height, r2_z_max=r2_z_max, tick=tick,
        _allowed_roles=TOP_SLOT_ROLES)
    return output.getvalue().splitlines(keepends=True), changed


def rewrite_vertical_column(lines, lower_xy, upper_xy, *, roles, arc_resolution=None):
    """Cut a vertical XY column without assuming a specific runtime Z-hop.

    Intended for experiments on self-contained R2 blocks. The whole vertical
    column is removed from selected interior roles. Only planar moves without a
    source Z word can be modified, so inserted moves never add a Z command;
    Klipper XY arcs require their actual configured resolution. The paired R2
    firmware-retract contract (initially clear, zero unretract extra, stable
    settings) is still required. This function does not identify interior,
    generate a slot, plan a roof or certify an actual coin path.
    """
    from r2_coin_geometry import _point
    lo = _point(tuple(lower_xy) + (-1000000.,), 'column lower')
    hi = _point(tuple(upper_xy) + (1000000.,), 'column upper')
    return rewrite_box_block(lines, lo, hi, roles=roles, arc_resolution=arc_resolution,
                             paired_r2_retract=True, r2_zhop_disabled=True,
                             _vertical_invariant=True)


def rewrite_vertical_column_stream(lines, analysis_lines, sink, lower_xy, upper_xy, *,
                                   roles, eligible_lines=None, tick=None):
    """Stream a vertical XY cut to a private sink; publish only after return.

    `lines` and `analysis_lines` must independently iterate identical immutable
    source bytes. `eligible_lines` optionally selects a 1-based half-open line
    interval for modification while the complete block is used for state.
    Arc source moves are unsupported here because machine resolution is not
    encoded in ordinary files. The source is interpreted under the paired R2
    retract contract with Z-hop off solely for XY planning; modified moves are
    required to have no Z word, so the cut is independent of actual hop height.
    """
    from r2_coin_geometry import _point
    lo = _point(tuple(lower_xy) + (-1000000.,), 'column lower')
    hi = _point(tuple(upper_xy) + (1000000.,), 'column upper')
    if eligible_lines is not None:
        if (not isinstance(eligible_lines, tuple) or len(eligible_lines) != 2 or
                any(type(i) is not int or i < 1 for i in eligible_lines) or
                eligible_lines[0] >= eligible_lines[1]):
            raise ValueError('invalid eligible line interval')
    return _rewrite_box_stream(lines, analysis_lines, sink, lo, hi, roles=roles,
                               paired_r2_retract=True, r2_zhop_disabled=True,
                               _vertical_invariant=True, eligible_lines=eligible_lines, tick=tick)
