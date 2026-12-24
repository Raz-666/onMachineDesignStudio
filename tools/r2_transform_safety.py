"""Shared conservative contracts for Scale, Twist and Mirror file transforms.

Offline checks only: G-code macros and physical obstacles are not simulated.
"""
import json
import hashlib
import math
import os
from pathlib import Path
import re
import tempfile


_WORD = re.compile(r'([XYZEFIJR])(-?(?:\d+(?:\.\d*)?|\.\d+))\Z')
_NUMBER = r'-?(?:\d+(?:\.\d*)?|\.\d+)'
_CENTER = re.compile(r'(?<!\S)CENTER=(' + _NUMBER + r'),(' + _NUMBER + r')(?=\s|$)')
_NAME = re.compile(r'(?<!\S)NAME=([^\s;]+)')


def _polygon_span(code):
    m = re.search(r'(?<!\S)POLYGON=', code)
    if not m:
        return None
    start = m.end()
    depth = 0
    end = None
    for i in range(start, len(code)):
        if code[i] == '[':
            depth += 1
        elif code[i] == ']':
            depth -= 1
            if depth == 0:
                end = i + 1
                break
        if depth < 0:
            break
    if end is None or depth != 0 or (end < len(code) and not code[end].isspace()):
        raise ValueError('malformed object polygon')
    try:
        points = json.loads(code[start:end])
        if (not isinstance(points, list) or len(points) < 3 or len(points) > 2000 or
                any(not isinstance(p, list) or len(p) != 2 or
                    any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in p)
                    for p in points)):
            raise ValueError()
    except (ValueError, TypeError, RecursionError):
        raise ValueError('malformed object polygon') from None
    return start, end, points


def metadata(line, map_center, map_polygon):
    """Transform just CENTER/POLYGON, retaining name and all other fields."""
    code, sep, comment = line.partition(';')
    if not code.strip().startswith('EXCLUDE_OBJECT_DEFINE '):
        return line
    poly = _polygon_span(code)
    if poly:
        start, end, points = poly
        mapped = map_polygon(points)
        value = '[' + ','.join('[%.3f,%.3f]' % (x, y) for x, y in mapped) + ']'
        code = code[:start] + value + code[end:]
    m = _CENTER.search(code)
    if m:
        x, y = map_center(float(m[1]), float(m[2]))
        code = code[:m.start()] + 'CENTER=%.3f,%.3f' % (x, y) + code[m.end():]
    return code + (sep + comment if sep else '')


def envelope(points):
    """Padded rectangle; preserves conservative coverage after 3-decimal output."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    lo_x = math.floor((min(xs) - .001) * 1000) / 1000
    hi_x = math.ceil((max(xs) + .001) * 1000) / 1000
    lo_y = math.floor((min(ys) - .001) * 1000) / 1000
    hi_y = math.ceil((max(ys) + .001) * 1000) / 1000
    return [(lo_x, lo_y), (hi_x, lo_y), (hi_x, hi_y), (lo_x, hi_y)]


def rotate_envelope(points, cx, cy, tx, ty, degrees):
    """Bounds of every supplied point at all angles from 0 through degrees."""
    end = math.radians(degrees)
    low, high = min(0.0, end), max(0.0, end)
    out = []
    for x, y in points:
        dx, dy = x-cx, y-cy
        radius = math.hypot(dx, dy)
        phase = math.atan2(dy, dx)
        angles = [low, high]
        first = math.ceil((phase+low)/(math.pi/2))
        last = math.floor((phase+high)/(math.pi/2))
        angles.extend(k*math.pi/2-phase for k in range(first, last+1))
        out.extend((tx+radius*math.cos(phase+a), ty+radius*math.sin(phase+a)) for a in angles)
    return envelope(out)


def preflight(path, kind, arc_points, *, obj=None, tick=None):
    """Reject syntax/modes the engines cannot safely transform.

    Explicit G90 and E mode are required after a print-start macro. Relative E
    (including G91 with E-only moves) is supported; relative XYZ is not.
    """
    absolute = None
    e_absolute = None
    e = 0.0
    e_known = False
    x = y = z = None
    moved = False
    active_obj = None
    seen_selected = False
    needs_position = False
    if obj is not None and not re.fullmatch(r'[A-Za-z0-9_.-]+', obj):
        raise ValueError('mirror: invalid object name')
    with open(path, encoding='utf-8', errors='strict') as source:
        for number, raw in enumerate(source, 1):
            if tick and number % 2048 == 0:
                tick()
            code = raw.split(';', 1)[0].strip()
            if not code:
                continue
            parts = code.split()
            cmd, args = parts[0], parts[1:]
            def fail(reason):
                raise ValueError('%s: unsupported line %d (%s); no output published' % (kind, number, reason))
            if raw[:1].isspace() and (re.match(r'(?i)^G\d', cmd) or cmd.upper() in ('M82', 'M83') or cmd.startswith('EXCLUDE_OBJECT')):
                fail('indented motion or mode')
            if cmd == 'EXCLUDE_OBJECT_DEFINE':
                try:
                    if 'POLYGON=' in code:
                        _polygon_span(code)
                    if 'CENTER=' in code and not _CENTER.search(code):
                        raise ValueError('malformed object center')
                except ValueError as exc:
                    fail(str(exc))
                continue
            if cmd == 'EXCLUDE_OBJECT_START':
                name = _NAME.search(code)
                if not name or active_obj is not None:
                    fail('ambiguous object start')
                active_obj = name.group(1)
                if obj == active_obj:
                    seen_selected = True
                    needs_position = True
                continue
            if cmd == 'EXCLUDE_OBJECT_END':
                name = _NAME.search(code)
                if active_obj is None or (name and name.group(1) != active_obj):
                    fail('unmatched object end')
                if obj == active_obj:
                    needs_position = True
                active_obj = None
                continue
            if cmd in ('G90', 'G91'):
                if args: fail('invalid XYZ mode')
                absolute = cmd == 'G90'
                continue
            if cmd in ('M82', 'M83'):
                if args: fail('invalid extrusion mode')
                e_absolute = cmd == 'M82'
                continue
            if cmd == 'G92':
                if len(args) != 1 or not re.fullmatch('E'+_NUMBER, args[0]):
                    fail('only explicit G92 E is supported')
                e = float(args[0][1:])
                e_known = True
                if not math.isfinite(e): fail('invalid E reset')
                continue
            if cmd in ('G0', 'G1', 'G2', 'G3'):
                matches = [_WORD.fullmatch(arg) for arg in args]
                if any(m is None for m in matches) or len({m[1] for m in matches}) != len(matches):
                    fail('unsupported motion syntax')
                v = {m[1]: float(m[2]) for m in matches}
                if any(not math.isfinite(n) for n in v.values()): fail('non-finite motion')
                if cmd in ('G0', 'G1') and any(k in v for k in 'IJR'):
                    fail('invalid linear parameter')
                if 'F' in v and v['F'] <= 0: fail('nonpositive feed')
                xy = 'X' in v or 'Y' in v
                if (any(k in v for k in 'XYZ') or cmd in ('G2', 'G3')) and absolute is not True:
                    fail('relative or unknown XYZ mode')
                if 'E' in v and (e_absolute is None or absolute is None):
                    fail('extruder or XYZ mode not established')
                de = None
                if 'E' in v:
                    relative = not absolute or not e_absolute
                    if not relative and not e_known:
                        fail('absolute E requires G92 E before extrusion')
                    de = v['E'] if relative else v['E'] - e
                    e = e+v['E'] if relative else v['E']
                if xy and (x is None or y is None) and not ('X' in v and 'Y' in v):
                    fail('initial XY position needs both coordinates')
                if obj is not None and needs_position and xy:
                    if cmd not in ('G0', 'G1') or not ('X' in v and 'Y' in v) or 'E' in v:
                        fail('object transition requires an explicit XY travel')
                    needs_position = False
                nx, ny = v.get('X', x), v.get('Y', y)
                if cmd in ('G2', 'G3'):
                    if x is None or y is None or nx is None or ny is None:
                        fail('arc requires a known XY position')
                    if 'Z' in v and z is None:
                        fail('arc starting Z is unknown')
                    if 'R' in v and (('I' in v or 'J' in v) or
                                     (abs(nx-x) < 1e-9 and abs(ny-y) < 1e-9)):
                        fail('ambiguous arc center')
                    if not arc_points(x, y, nx, ny, v.get('I'), v.get('J'), v.get('R'), cw=cmd == 'G2'):
                        fail('unresolvable arc')
                x, y = nx, ny
                z = v.get('Z', z)
                moved = moved or xy or 'Z' in v or cmd in ('G2', 'G3')
                continue
            if cmd in ('PRINT_START', 'START_PRINT'):
                if moved: fail('start macro after movement')
                absolute = e_absolute = None
                e = 0.0
                e_known = False
            elif cmd in ('G20', 'M200', 'SET_GCODE_OFFSET', 'SET_KINEMATIC_POSITION',
                         'ACTIVATE_EXTRUDER', 'SAVE_GCODE_STATE', 'RESTORE_GCODE_STATE') or re.fullmatch(r'T\d+', cmd):
                fail('unsupported units, coordinate state or tool')
            elif cmd == 'G28':
                if moved: fail('homing after movement')
            elif cmd in ('G10', 'G11') and args:
                fail('parameterised firmware retract')
            elif re.match(r'(?i)^G\d', cmd) and cmd not in ('G4', 'G10', 'G11', 'G21'):
                fail('unknown G-code command')
            elif re.match(r'(?i)^M(?:82|83|200)', cmd):
                # Compact/malformed modal commands must never pass through as
                # an ignored command while affecting the printer's E mode.
                fail('unsupported extrusion mode syntax')
    if active_obj is not None:
        raise ValueError('%s: unterminated object block; no output published' % kind)
    if obj is not None and not seen_selected:
        raise ValueError('mirror: selected object not found; no output published')


def source_revision(path):
    st = os.stat(path)
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _digest(path, tick):
    h = hashlib.sha256()
    with open(path, 'rb') as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                return h.digest()
            h.update(chunk)
            if tick:
                tick()


# Conservative canonicalization of legacy Klipper G-code word forms. Unknown
# commands and malformed words are left untouched for the normal preflight.
_CANON_COMMAND = re.compile(r'^\s*(G(?:90|91|92|0|1|2|3)|M(?:82|83))(?=$|\s|[XYZEFIJR])', re.I)
_CANON_WORD = re.compile(r'([XYZEFIJR])([+-]?(?:\d+(?:\.\d*)?|\.\d+))', re.I)


def _canonical_motion_line(raw):
    """Normalize known word-based commands without interpreting other syntax."""
    code, sep, comment = raw.partition(';')
    match = _CANON_COMMAND.match(code)
    if not match:
        return raw
    cmd = match.group(1).upper()
    tail = code[match.end():]
    if cmd in ('G90', 'G91', 'M82', 'M83'):
        if tail.strip(): return raw
        words = []
    else:
        words = []
        index = 0
        while index < len(tail):
            if tail[index].isspace():
                index += 1
                continue
            word = _CANON_WORD.match(tail, index)
            if word is None: return raw
            value = word.group(2)
            words.append(word.group(1).upper() + (value[1:] if value.startswith('+') else value))
            index = word.end()
        # G92 without an explicit E and all invalid/duplicate axes stay
        # subject to existing preflight rather than gaining new semantics.
    newline = '\n' if raw.endswith('\n') else ''
    suffix = (' ;' + comment.rstrip('\r\n')) if sep else ''
    return cmd + ((' ' + ' '.join(words)) if words else '') + suffix + newline


def normalize_motion_syntax(src, work, tick=None):
    """Create a private canonical stream only when recognized syntax differs."""
    with open(src, encoding='utf-8', errors='strict', newline='') as source:
        for number, raw in enumerate(source, 1):
            if tick and number % 2048 == 0: tick()
            if _canonical_motion_line(raw) != raw:
                break
        else:
            return src
    target_dir = Path(work) / '.canonical'
    target_dir.mkdir()
    target = target_dir / Path(src).name
    with open(src, encoding='utf-8', errors='strict', newline='') as source, target.open('w', encoding='utf-8', newline='') as out:
        for number, raw in enumerate(source, 1):
            if tick and number % 2048 == 0: tick()
            out.write(_canonical_motion_line(raw))
    return str(target)


def normalize_relative_xyz(src, work, kind, tick=None):
    """Privately convert known relative XYZ moves to absolute coordinates.

    G91 also makes E relative in Klipper even with M82. Emit M83 while in
    that mode and restore the requested E mode on G90. I/J remain relative
    center offsets. Unknown axis positions are never guessed. The original
    file is untouched, and the caller verifies its revision after building.
    """
    src = normalize_motion_syntax(src, work, tick=tick)
    with open(src, encoding='utf-8', errors='strict') as source:
        has_relative = False
        for number, raw in enumerate(source, 1):
            if tick and number % 2048 == 0: tick()
            if raw.split(';', 1)[0].strip() == 'G91':
                has_relative = True
                break
    if not has_relative:
        return src
    from decimal import Decimal, InvalidOperation
    from pathlib import Path
    target_dir = Path(work) / '.input'
    target_dir.mkdir()
    target = target_dir / Path(src).name
    position = {'X': None, 'Y': None, 'Z': None}
    # Klipper's initial modal defaults are absolute XYZ and absolute E.
    # A print-start macro below invalidates these defaults.
    absolute = True
    e_absolute = True
    with open(src, encoding='utf-8', errors='strict') as source, target.open('w', encoding='utf-8') as out:
        for number, raw in enumerate(source, 1):
            if tick and number % 2048 == 0: tick()
            code, sep, comment = raw.partition(';')
            parts = code.strip().split()
            cmd = parts[0] if parts else ''
            if cmd in ('G90', 'G91') and len(parts) == 1:
                was_absolute = absolute
                absolute = cmd == 'G90'
                out.write('G90' + (' ;' + comment.rstrip('\r\n') if sep else '') + '\n')
                if e_absolute is not None and (not absolute or was_absolute is False):
                    out.write(('M82' if absolute and e_absolute else 'M83') + '\n')
                continue
            if cmd in ('M82', 'M83') and len(parts) == 1:
                e_absolute = cmd == 'M82'
                actual = 'M83' if absolute is False else cmd
                out.write(actual + (' ;' + comment.rstrip('\r\n') if sep else '') + '\n')
                continue
            if cmd in ('PRINT_START', 'START_PRINT'):
                position = dict.fromkeys(position)
                absolute = e_absolute = None
            elif cmd == 'G28':
                position = dict.fromkeys(position)
            # Custom macros can inspect the current Klipper modes. Preserve
            # those modes while the macro runs, then return to canonical XYZ.
            # Macro side effects on position remain outside this parser's model.
            if (absolute is False and cmd and cmd[0].isalpha()
                    and not re.match(r'^[GM]\d', cmd)
                    and not cmd.startswith('EXCLUDE_OBJECT_')):
                out.write('G91\n')
                if e_absolute is not None:
                    out.write(('M82' if e_absolute else 'M83') + '\n')
                out.write(raw)
                if not raw.endswith('\n'): out.write('\n')
                out.write('G90\nM83\n')
                continue
            if cmd in ('G0', 'G1', 'G2', 'G3'):
                words = parts[1:]
                matches = [_WORD.fullmatch(word) for word in words]
                # Let the existing preflight reject unsupported syntax.
                if all(matches) and len({m[1] for m in matches}) == len(matches):
                    replacement = list(words)
                    for index, match in enumerate(matches):
                        axis = match[1]
                        if axis not in position:
                            continue
                        try:
                            value = Decimal(match[2])
                        except InvalidOperation:
                            raise ValueError('%s: invalid coordinate at line %d' % (kind, number)) from None
                        if absolute is False:
                            if position[axis] is None:
                                raise ValueError('%s: relative %s at line %d has unknown starting position; no output published' % (kind, axis, number))
                            value += position[axis]
                            replacement[index] = axis + format(value, 'f')
                        position[axis] = value
                    if absolute is False:
                        code = cmd + (' ' + ' '.join(replacement) if replacement else '')
                        raw = code + (' ;' + comment.rstrip('\r\n') if sep else '') + '\n'
            out.write(raw)
        # Preserve the source's final modal state for following host commands.
        if absolute is False:
            out.write('\nG91\n')
            if e_absolute is not None:
                out.write(('M82' if e_absolute else 'M83') + '\n')
    return str(target)


def run_transaction(src, out_dir, kind, runner, *, arc_points, obj=None, tick=None):
    """Build privately, recheck input and publish the result without clobbering."""
    directory = os.path.abspath(out_dir or os.path.dirname(os.path.abspath(src)))
    revision = source_revision(src)
    digest = _digest(src, tick)
    if source_revision(src) != revision:
        raise ValueError(kind + ': source changed; no output published')
    with tempfile.TemporaryDirectory(prefix='.r2-transform-', dir=directory) as work:
        converted = normalize_relative_xyz(src, work, kind, tick=tick)
        preflight(converted, kind, arc_points, obj=obj, tick=tick)
        built, info = runner(work, converted)
        if not os.path.isfile(built) or os.path.dirname(os.path.realpath(built)) != os.path.realpath(work):
            raise ValueError(kind + ': invalid temporary output')
        if source_revision(src) != revision or _digest(src, tick) != digest or source_revision(src) != revision:
            raise ValueError(kind + ': source changed; no output published')
        if tick: tick()
        with open(built, 'rb') as fh:
            os.fsync(fh.fileno())
        name = Path(built).name
        from r2_output_names import b_suffix
        candidate_name = name
        for _ in range(10000):
            candidate = os.path.join(directory, candidate_name)
            try:
                os.link(built, candidate, follow_symlinks=False)
                info['file'] = os.path.basename(candidate)
                return candidate, info
            except FileExistsError:
                candidate_name = b_suffix(candidate_name)
        raise FileExistsError(kind + ': output variants exhausted')


class RetractionBalance:
    """Preserve explicit retract/prime filament before scaling deposited material.

    G92 changes the coordinate, not the physical retract balance. Firmware
    retracts are opaque and are intentionally not inferred here.
    """
    def __init__(self):
        self.debt = 0.0

    def scale(self, delta, factor, depositing=True):
        if delta <= 0:
            self.debt -= delta
            return delta
        recovery = min(self.debt, delta)
        self.debt = max(0.0, self.debt - recovery)
        return recovery + (delta - recovery) * (factor if depositing else 1.0)


def arc_extrusion(delta, weights, *, relative, output_e):
    """Cumulative-round signed arc extrusion; keep relative E total stable."""
    if delta is None:
        return [None] * len(weights), output_e
    cumulative = 0.0
    last_round = 0.0
    result = []
    for weight in weights:
        cumulative += delta * weight
        if relative:
            now = round(cumulative, 5)
            result.append(round(now - last_round, 5))
            last_round = now
        else:
            result.append(round(output_e + cumulative, 5))
    return result, (round(output_e + (last_round if relative else cumulative), 5))
