"""Experimental, fail-closed block rewrite for Range coin geometry.

This is NOT a piggy-bank implementation and must not be used to publish a
print: it does not establish interior classification, complete coverage,
physical bead dimensions, collision avoidance or roof printability. Callers
must supply a complete self-contained block and an independently proven box
and eligible feature roles. Range COIN remains independently testable.
"""
import math
import re

from r2_coin_geometry import split_extrusion_at_box
from r2_coin_path import reconstruct_deposition
from r2_path_preview import _PreviewShadow

# Only paths explicitly identified as interior material may be cut. Never
# infer interior from an unknown label, and never cut walls or supports.
INTERIOR_ROLES = frozenset(('INFILL', 'INFILL-SOLID', 'INFILL-SPARSE'))


def rewrite_box_block(lines, lower, upper, *, roles, clearance=0.0,
                      arc_resolution=None, paired_r2_retract=False, r2_zhop_disabled=False,
                      r2_zhop_height=None, r2_z_max=None):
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
    lines = list(lines)
    try: roles = frozenset(roles)
    except TypeError as exc: raise ValueError('invalid roles') from exc
    if not roles or not roles <= INTERIOR_ROLES:
        raise ValueError('only explicitly selected interior roles may be cut')
    # Validate the ENTIRE block before emitting anything. This also checks
    # unknown macros, G92 XYZ, unmodelled E debt and arc requirements.
    segments = reconstruct_deposition(lines, initial_retract=0,
                                       arc_resolution=arc_resolution,
                                       paired_r2_retract=paired_r2_retract,
                                       r2_zhop_disabled=r2_zhop_disabled,
                                       r2_zhop_height=r2_zhop_height, r2_z_max=r2_z_max)
    by_line = {}
    for seg in segments:
        by_line.setdefault(seg['line'], []).append(seg)
    state = _PreviewShadow(enable_arcs=True, verified_r2_passive=True,
                           klipper_passive=True)
    state.units_mm = 1.0
    state.arc_plane = 'XY'
    output = []
    changed = 0
    for number, raw in enumerate(lines, 1):
        command = raw.split(';', 1)[0].strip().upper()
        if paired_r2_retract and command in ('G10', 'G11'):
            # Reconstruction above has already validated the entire pair.
            if command == 'G11': state.feed_mm_min = None
            output.append(raw)
            continue
        rec = state.process(raw, number)
        candidates = by_line.get(number, ())
        selected = [seg for seg in candidates if seg['role'] in roles]
        if not selected:
            output.append(raw)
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
            output.append(raw)
            continue
        params = rec.get('parameters', {})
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
            output.append('M83' + (newline or '\n'))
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
            output.append(' '.join(words) + (newline or ('\n' if i < len(parts)-1 or absolute_e else '')))
        if absolute_e:
            output.append('M82' + (newline or '\n'))
            output.append('G92 E' + eword.group(1) + newline)
        changed += 1
    return output, changed
