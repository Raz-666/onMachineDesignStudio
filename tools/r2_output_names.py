"""Shared filename convention (26.37, user's binding naming rules).

The ONE truth for every generated name - current and future tools,
modifiers and generators alike:

  <Basis>-<neuester Marker>-<...>-<aeltester Marker>.gcode

  - The BASE is the original source stem (what the file was before any
    tool ran). It survives untouched into every derived name.
  - Every applied tool inserts its marker DIRECTLY AFTER the base,
    i.e. BEFORE all older markers: the name reads newest -> oldest,
    the OLDEST operation stands at the end. The name is the tool
    history ("was wurde gemacht, was war die Ausgangsdatei").
  - NO underscores in generated names (component() transliterates
    umlauts and folds every other separator to '-').
  - NO sequential version numbers: a unique marker chain makes the
    name unique. On collision one big 'B' is appended to the NEWEST
    marker (B, BB, ...) - never a counter, never an overwrite.
  - Markers are short and hyphen-free so one '-' separates tokens:
        S100165085    Scale: 3-digit groups, first value per used
                      point/scaling (bottom, middle, top); X-only as
                      long as X==Y, a differing Y adds its own group.
                      Examples: uniform 110% = S110; taper 120->60 =
                      S120060; middle 100/165/85 = S100165085.
        T45           Twist (degrees)
        Mx / My       Mirror (axis)
        R2to8         Range window (From..To layers); R2to8F1K2 adds
                      Floor/Top window counts when set.
        CutU / CutL   Cake cut (upper / lower part)
        TexWellblech  Texture: the PRESET NAME (or texture
                      designation) used to generate it, CamelCase,
                      collision appends B to the texture marker.
        Blk.. / Frm.. Blocks / Frames compact params.

Publication is the no-clobber hard link of a fully written sibling
temporary file (r2_output_names.Output). Unsupported filesystems fail
closed and never fall back to replacing user data.

Legacy names (V01_.. heads, 00_.._V02 tails, _TX/_S110-100/_TWR45/
_MIRX/_CUT-U/_L2-8 tails) parse too: their tags migrate into the
marker history, so an old file chains on cleanly.
"""
import os
from pathlib import Path
import re
import tempfile

# One marker per applied operation. Shape-distinctive so the chain
# parses right-to-left: stop at the first token that is NOT a marker.
RE_S = re.compile(r'^S\d{3,}$')
RE_T = re.compile(r'^Tm?\d{1,4}(?:p\d{1,12})?$')
RE_M = re.compile(r'^M[xy]$')
RE_R = re.compile(r'^(?:R\d+to\d+(?:F\d+)?(?:K\d+)?|Runknown)$')
RE_CUT = re.compile(r'^Cut[UL]$')
RE_TEX = re.compile(r'^Tex[A-Z].*$')
RE_BLK = re.compile(r'^Blk[A-Z0-9].*$')
RE_FRM = re.compile(r'^Frm[A-Z0-9].*$')
RE_IMAGE = re.compile(r'^(?:Stencil[1-4]?|Collage[1-4]|ColorPic|Litho|Stamp[0-9]*|Handle[0-9]*|Plot|StatusPlot|StringArt|Bridge|Resonance(?:Plot)?|Giftbox(?:P[123])?|Shape|Seal|Ties|Angle|Frame(?:P[A-Za-z0-9]+)?[0-9]*|Bricks[0-9]*|Figures[0-9]*|Kit[0-9]*|Mold[0-9]*|Labels[0-9]*|Obj|Opt|Fix(?:Retract|Vol|Flowcap|Travel|Travelacc|Segments|Quality|Speed))$')
RE_CHAIN = re.compile(r'^Chain[0-9]*$')
RE_HIST = re.compile(r'^Hist[0-9a-f]{12}$')
MARKER_RES = (RE_S, RE_T, RE_M, RE_R, RE_CUT, RE_TEX, RE_BLK, RE_FRM, RE_IMAGE, RE_CHAIN, RE_HIST)

_LEGACY_TAIL = re.compile(
    r'_(TX|L[0-9]+-[0-9]+|CUT-[UL]|S\d+-\d+(T\d+-\d+)?|TWR\d+|MIR[XY])$')
_LEGACY_HEAD = re.compile(r'^(?:00_)?V([0-9]+)[a-z]?_(.+)$')
_LEGACY_TAIL_V = re.compile(r'^00_(.+)_V([0-9]+)[a-z]?$')
# 26.36 pilot names: Tool-V07a-Object--param--older.gcode
_PILOT = re.compile(r'^(Range|Texture|Blocks|Frames)-V([0-9]+)([a-z]+)-(.+)\.gcode$')


def component(text, fallback='MODEL'):
    """Umlauts out, every other separator folded to '-', no underscores."""
    for a, b in {'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe',
                 'Ü': 'Ue', 'ß': 'ss'}.items():
        text = str(text).replace(a, b)
    clean = re.sub(r'[^A-Za-z0-9.-]+', '-', str(text))
    return re.sub('-+', '-', clean).strip('.-') or fallback


def marker(text):
    """One hyphen-free marker token from tool text/params."""
    out = re.sub(r'[^A-Za-z0-9]+', '', str(text))
    return out or 'X'


def is_marker(token):
    # Collision Bs are part of a marker, not the source name. Preserve them
    # when another modifier is chained or a further collision is resolved.
    return any(r.fullmatch(token) or r.fullmatch(token.rstrip('B'))
               for r in MARKER_RES)


def scale_marker(sx=1.0, sy=None, sxt=None, syt=None,
                 mid_x=None, mid_y=None, mid_pos=50.0):
    """S<groups>: one 3-digit group per used point (X only while X==Y).

    Points = bottom (sx), middle (mid), top (taper). A differing Y
    adds its own 3-digit group after its X so nothing is lost.
    """
    pts = [(sx, sx if sy is None else sy)]
    if mid_x or mid_y:
        # An unset axis remains linear between its end factors.  Represent
        # that axis at the configured middle position, not as zero.
        t = max(0., min(1., float(mid_pos) / 100.))
        topx = sx if sxt is None else sxt
        topy = (sx if sy is None else sy) if syt is None else syt
        boty = sx if sy is None else sy
        mx = mid_x if mid_x else sx + (topx - sx) * t
        my = mid_y if mid_y else boty + (topy - boty) * t
        pts.append((mx, my))
    if sxt is not None:
        pts.append((sxt, sxt if syt is None else syt))
    out = 'S'
    for x, y in pts:
        xi = max(0, min(999, round(float(x) * 100)))
        out += '%03d' % xi
        yi = max(0, min(999, round(float(y) * 100)))
        if yi != xi:
            out += '%03d' % yi
    return out


def twist_marker(deg):
    """Signed degrees without a filename separator inside the marker."""
    value = float(deg)
    text = ('%.12f' % abs(value)).rstrip('0').rstrip('.') or '0'
    return 'T' + ('m' if value < 0 and text != '0' else '') + text.replace('.', 'p')


def tex_marker(name):
    """Tex<PresetName>: the preset/texture designation used to generate."""
    words = re.sub(r'[^A-Za-z0-9äöüÄÖÜß]+', ' ', str(name)).split()
    camel = ''.join(w[0].upper() + w[1:] for w in words if w)
    for a, b in {'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe',
                 'Ü': 'Ue', 'ß': 'ss'}.items():
        camel = camel.replace(a, b)
    return 'Tex' + (camel or 'X')


def split_stem(stem):
    """(base, [newest .. oldest]) - parse the marker chain right-to-left.

    Legacy tails (_TX, _S110-100, _TWR45, _MIRX, _CUT-U, _L2-8) migrate
    into the history; V01_/00_.._V02 heads strip; unknown text stays
    object text (never guessed tool names).
    """
    base = Path(stem).name
    if base.lower().endswith('.gcode'):
        base = base[:-6]
    tags = []
    m = _PILOT.fullmatch(base + '.gcode')
    if m:
        # 26.36 pilot: Tool-Vnn<v>-Object--param--older
        chunks = m.group(4).split('--')
        base = chunks[0]
        tags = [_legacy_tag_to_marker(c) for c in chunks[1:]]
        # The pilot put the current tool in the prefix rather than the tail.
        # Preserve that operation as the newest history item on migration.
        tool = m.group(1)
        if tool == 'Texture':
            tags.insert(0, 'TexX')  # pilot recorded no preset name
        elif tool == 'Range' and not (tags and RE_R.fullmatch(tags[0])):
            tags.insert(0, 'Runknown')  # range bounds absent in the old name
        elif tool in ('Blocks', 'Frames'):
            tags.insert(0, 'BlkX' if tool == 'Blocks' else 'FrmX')
        return component(base), tags
    m = _LEGACY_HEAD.fullmatch(base)
    if m:
        base = m.group(2)
    elif base.startswith('00_'):
        base = re.sub(r'_V[0-9]+[a-z]?$', '', base[3:])
    while True:
        m = _LEGACY_TAIL.search(base)
        if not m:
            break
        tags.insert(0, _legacy_tag_to_marker(m.group(1)))
        base = base[:m.start()]
    # new-style chain: Base-m1-m2-... (tokens right-to-left while markers)
    parts = base.split('-')
    while len(parts) > 1 and is_marker(parts[-1]):
        tags.insert(0, parts.pop())
    base = '-'.join(parts)
    return component(base), tags


def _legacy_tag_to_marker(tag):
    if tag == 'TX':
        return 'TexX'
    if tag.startswith('L'):
        return 'R' + tag[1:].replace('-', 'to')
    if tag == 'CUT-U':
        return 'CutU'
    if tag == 'CUT-L':
        return 'CutL'
    if tag.startswith('S'):
        mm = re.match(r'S(\d+)-(\d+)(?:T(\d+)-(\d+))?', tag)
        if mm:
            if mm.group(3):
                return 'S%03d%03d%03d%03d' % tuple(
                    min(999, int(v)) for v in mm.groups())
            return 'S%03d%03d' % (min(999, int(mm.group(1))),
                                  min(999, int(mm.group(2))))
    if tag.startswith('TWR'):
        return 'T' + tag[3:]
    if tag.startswith('MIR'):
        return 'M' + tag[3:].lower()
    return marker(tag)


def insert_marker(stem, new_marker):
    """Insert new_marker DIRECTLY AFTER the base, before older markers."""
    base, tags = split_stem(stem)
    return compact_stem('-'.join([base, new_marker] + tags))


def compact_stem(stem, max_bytes=234):
    """Bound a long operation history without making repeat operations fail.

    Keep the newest whole markers; replace older history with a deterministic
    digest. The digest is itself recognized as a marker on the next operation.
    Leave space for extension and collision suffixes.
    """
    import hashlib
    if len((stem + '.gcode').encode('utf-8')) <= max_bytes + 6:
        return stem
    base, tags = split_stem(stem)
    digest = 'Hist' + hashlib.sha256(stem.encode('utf-8')).hexdigest()[:12]
    # component() and all markers are ASCII, so byte/character counts agree.
    base = base[:min(80, max_bytes - len(digest) - 2)] or 'MODEL'
    kept = []
    for tag in tags:
        candidate = '-'.join([base] + kept + [tag, digest])
        if len(candidate.encode('utf-8')) > max_bytes:
            break
        kept.append(tag)
    return '-'.join([base] + kept + [digest])


def make_name(tool, source, parameters=(), name_hint=None):
    """Build the full new-style filename for `tool` applied to `source`.

    `name_hint` (optional) overrides the tool's marker text (e.g. the
    texture preset name). `parameters` are folded into the marker
    (hyphen-free). Version numbers do NOT exist here on purpose.
    """
    markers_by_tool = {
        'Range': 'R', 'Texture': 'Tex', 'Blocks': 'Blk', 'Frames': 'Frm',
        'Twist': 'T', 'Mirror': 'M', 'Scale': 'S', 'Cake': 'Cut',
    }
    if name_hint:
        mk = marker(name_hint) if not str(name_hint).startswith('Tex') \
            else tex_marker(str(name_hint)[3:] or 'X')
        if tool == 'Texture' and not mk.startswith('Tex'):
            mk = tex_marker(name_hint)
    else:
        base_mk = markers_by_tool.get(tool)
        if base_mk is None:
            raise ValueError('Unknown tool %r' % (tool,))
        if tool == 'Range':
            mk = _range_marker(parameters)
        elif tool == 'Texture':
            mk = tex_marker(parameters[0]) if parameters else 'TexX'
        else:
            mk = marker(base_mk + ''.join(str(p) for p in parameters))
    stem, tags = split_stem(source)
    return compact_stem('-'.join([stem, mk] + tags)) + '.gcode'


def _range_marker(parameters):
    if not parameters:
        return 'R0to0'
    m = re.match(r'L(\d+)-(\d+)', str(parameters[0]))
    if m:
        return 'R%sto%s' % (m.group(1), m.group(2))
    return 'R' + marker(parameters[0])


def b_suffix(name):
    """Append B to the newest marker, compacting old history when needed.

    Keep the same budget as generated names so the filename still leaves room
    for preview siblings. Very long newest markers cannot always coexist with
    a history digest: refuse rather than silently dropping the newest operation.
    """
    stem = name[:-6] if name.lower().endswith('.gcode') else name
    base, tags = split_stem(stem)
    if tags:
        tags[0] = tags[0] + 'B'
    else:
        base = base + 'B'
    result = compact_stem('-'.join([base] + tags))
    if tags:
        _, kept = split_stem(result)
        if not kept or kept[0] != tags[0]:
            raise ValueError('collision name cannot preserve newest marker within filename budget')
    return result + '.gcode'


class Output:
    """Private build, then atomic no-overwrite publication.

    Collisions append B to the newest marker (B, BB, ...) - the
    naming rule; nothing is ever overwritten.
    """

    def __init__(self, directory, name):
        if not name.lower().endswith('.gcode') or '/' in name or \
                '--' in name or '_' in name:
            raise ValueError('Invalid output name %r' % (name,))
        self.directory = Path(directory)
        self.name = name
        self.path = None
        self.published = None

    def __enter__(self):
        fd, path = tempfile.mkstemp(prefix='.r2pending-', suffix='.r2tmp',
                                    dir=self.directory)
        os.close(fd)
        self.path = path
        return self

    def publish(self):
        if self.published:
            return self.published
        with open(self.path, 'rb') as f:
            os.fsync(f.fileno())
        name = self.name
        for _ in range(10000):
            target = self.directory / name
            try:
                os.link(self.path, target)
            except FileExistsError:
                name = b_suffix(name)
                continue
            self.published = str(target)
            return self.published
        raise FileExistsError('10,000 output variants occupied; '
                              'no files overwritten')

    def __exit__(self, kind, error, tb):
        if self.path:
            try:
                os.unlink(self.path)
            except FileNotFoundError:
                pass


def version_of(name):
    """Legacy helper - names carry no versions anymore (kept for old files)."""
    name = Path(name).name
    m = _PILOT.fullmatch(name)
    if m:
        return int(m.group(2))
    m = _LEGACY_HEAD.fullmatch(name[:-6] if name.endswith('.gcode') else name)
    if m:
        return int(m.group(1))
    m = _LEGACY_TAIL_V.fullmatch(name[:-6] if name.endswith('.gcode') else name)
    return int(m.group(2)) if m else None


def next_version(directory):
    return 1 + max((version_of(p.name) or 0
                    for p in Path(directory).iterdir()), default=0)
