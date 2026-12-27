#!/usr/bin/env python3
"""gcode_features - Feature-Erkennung für 3D-Druck-G-Code, auch ohne Slicer-Tags.

Reine Standardbibliothek. Die Eingabedatei wird nie verändert.

    from gcode_features import analyze
    res = analyze("teil.gcode")                 # Pfad oder Liste von Zeilen
    for line_idx, feature, seg in res.changes():  # hier gehört ein Tag hin (0-basiert)
        ...

CLI:  analyze DATEI [--csv x.csv] [--json x.json] [--annotate neu.gcode] [--blind] [--model m.json]
      eval DATEI_MIT_TAGS...        blind erkennen und mit den Slicer-Tags vergleichen
      train m.json DATEI_MIT_TAGS...  Zusatzstufe aus eigenen getaggten Dateien lernen

Stufen (jede schreibt eigene Stimmen, erst am Ende wird zusammengeführt):
  0 Dialekt/Slicer-Fingerabdruck   1 Parser + Selbstkalibrierung der E-Einheit
  2 Kontext (Skirt/Brim/Raft/Purge/Turm)   3 Wände (Nachbarschaft/Luftseite)
  4 Stützen (Z-Spalt, Säulen)      5 Flächen/Füllung (Schichtstapel, Dichte)
  6 Kinematik-Konsens (leave-one-out)   7 Abfolge-Regeln   8 optional: gelerntes Modell
"""
import argparse, csv, json, math, random, re, sys
from collections import Counter, defaultdict

# ───────────────────────── Kanonisches Vokabular ─────────────────────────
OUTER_WALL, INNER_WALL, OVERHANG_WALL, THIN_WALL, GAP_FILL = (
    "OUTER_WALL", "INNER_WALL", "OVERHANG_WALL", "THIN_WALL", "GAP_FILL")
SPARSE_INFILL, SOLID_INFILL, TOP_SURFACE, BOTTOM_SURFACE = (
    "SPARSE_INFILL", "SOLID_INFILL", "TOP_SURFACE", "BOTTOM_SURFACE")
BRIDGE, INTERNAL_BRIDGE, IRONING = "BRIDGE", "INTERNAL_BRIDGE", "IRONING"
SUPPORT, SUPPORT_INTERFACE, SUPPORT_TRANSITION, SUPPORT_IRONING = (
    "SUPPORT", "SUPPORT_INTERFACE", "SUPPORT_TRANSITION", "SUPPORT_IRONING")
SKIRT, BRIM, RAFT, PRIME_TOWER, PURGE, CUSTOM = (
    "SKIRT", "BRIM", "RAFT", "PRIME_TOWER", "PURGE", "CUSTOM")
WALLS = {OUTER_WALL, INNER_WALL, OVERHANG_WALL}
SUPPORTS = {SUPPORT, SUPPORT_INTERFACE, SUPPORT_TRANSITION, SUPPORT_IRONING}

_A = {
    OUTER_WALL: "external perimeter|outer wall|wall outer|outer perimeter|perimeter path|outline|shell outer|outer edge|external",
    INNER_WALL: "shells|perimeter|inner wall|wall inner|inner perimeter|internal perimeter|loop|loop path|inset|shell inner|inner edge|wall",
    OVERHANG_WALL: "overhang perimeter|overhang wall|overhang",
    THIN_WALL: "thin wall|single extrusion|single outline",
    GAP_FILL: "gap fill|gap infill|gapfill|gap fill path",
    SPARSE_INFILL: "internal infill|sparse infill|fill|infill|sparse infill path|stacked sparse infill path|infill sparse|sparse",
    SOLID_INFILL: "solid fill|solid infill|internal solid infill|solid layer|solid path|skin|hshell|floating vertical shell|infill solid|solid",
    TOP_SURFACE: "top solid infill|top surface|top surface infill|top skin|top solid layer",
    BOTTOM_SURFACE: "bottom surface|bottom solid layer|bottom solid infill",
    BRIDGE: "bridge|bridge infill|external bridge infill",
    INTERNAL_BRIDGE: "internal bridge|internal bridge infill",
    IRONING: "ironing",
    SUPPORT: "support material|support|support path|support may stack path|tree support|softsupport",
    SUPPORT_INTERFACE: "support material interface|support interface|dense support|support interface path",
    SUPPORT_TRANSITION: "support transition",
    SUPPORT_IRONING: "support ironing|support interface ironing",
    SKIRT: "skirt|skirt brim|skirt path|draft shield|ooze shield",
    BRIM: "brim",
    RAFT: "raft|raft path|raft base|raft interface|raft surface",
    PRIME_TOWER: "wipe tower|prime tower|prime pillar|prime pillar path|pillar path",
    PURGE: "prime|purge|intro line|prime line",
}
ALIASES = {a: k for k, v in _A.items() for a in v.split("|")}
# grobe Slicer-Begriffe -> welche feineren Features dürfen daraus werden
COARSE = {"skin": {TOP_SURFACE, BOTTOM_SURFACE, SOLID_INFILL, BRIDGE, IRONING, INTERNAL_BRIDGE},
          "solid layer": {TOP_SURFACE, BOTTOM_SURFACE, SOLID_INFILL},
          "solid path": {TOP_SURFACE, BOTTOM_SURFACE, SOLID_INFILL},
          "solid infill": {BOTTOM_SURFACE, SOLID_INFILL},
          "hshell": {TOP_SURFACE, BOTTOM_SURFACE, SOLID_INFILL},
          "skirt brim": {SKIRT, BRIM},
          # Kiri:Moto kennt nur "shells" und "solid fill"
          "shells": {OUTER_WALL, INNER_WALL, OVERHANG_WALL, THIN_WALL},
          "solid fill": {TOP_SURFACE, BOTTOM_SURFACE, SOLID_INFILL, BRIDGE, INTERNAL_BRIDGE}}

# Zeilenkommentare (Slic3r "verbose") sagen nur "perimeter"/"infill" - das ist grob
ALIASES["inline perimeter"] = INNER_WALL
ALIASES["inline infill"] = SPARSE_INFILL
COARSE["inline perimeter"] = {OUTER_WALL, INNER_WALL, OVERHANG_WALL, THIN_WALL}
COARSE["inline infill"] = {SPARSE_INFILL, SOLID_INFILL, TOP_SURFACE, BOTTOM_SURFACE, BRIDGE, INTERNAL_BRIDGE}

def norm_tag(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())

PRESETS = {
    # Typnamen der R2-Generatoren (APPLY_TYPE TYPE=...)
    "r2": {OUTER_WALL: "WALL-OUTER", INNER_WALL: "WALL-INNER", SPARSE_INFILL: "INFILL-SPARSE",
           SOLID_INFILL: "INFILL-SOLID", TOP_SURFACE: "SURFACE-TOP", BOTTOM_SURFACE: "SURFACE-BOTTOM",
           BRIDGE: "BRIDGE", BRIM: "BRIM", SKIRT: "SKIRT", IRONING: "IRONING"},
    "prusa": {OUTER_WALL: "External perimeter", INNER_WALL: "Perimeter", OVERHANG_WALL: "Overhang perimeter",
              SPARSE_INFILL: "Internal infill", SOLID_INFILL: "Solid infill", TOP_SURFACE: "Top solid infill",
              BOTTOM_SURFACE: "Solid infill", BRIDGE: "Bridge infill", GAP_FILL: "Gap fill", IRONING: "Ironing",
              SUPPORT: "Support material", SUPPORT_INTERFACE: "Support material interface",
              SKIRT: "Skirt/Brim", BRIM: "Skirt/Brim", PRIME_TOWER: "Wipe tower"},
    "orca": {OUTER_WALL: "Outer wall", INNER_WALL: "Inner wall", OVERHANG_WALL: "Overhang wall",
             SPARSE_INFILL: "Sparse infill", SOLID_INFILL: "Internal solid infill", TOP_SURFACE: "Top surface",
             BOTTOM_SURFACE: "Bottom surface", BRIDGE: "Bridge", INTERNAL_BRIDGE: "Internal Bridge",
             GAP_FILL: "Gap infill", IRONING: "Ironing", SUPPORT: "Support",
             SUPPORT_INTERFACE: "Support interface", SKIRT: "Skirt", BRIM: "Brim", PRIME_TOWER: "Prime tower"},
    "cura": {OUTER_WALL: "WALL-OUTER", INNER_WALL: "WALL-INNER", SPARSE_INFILL: "FILL", SOLID_INFILL: "SKIN",
             TOP_SURFACE: "SKIN", BOTTOM_SURFACE: "SKIN", SUPPORT: "SUPPORT",
             SUPPORT_INTERFACE: "SUPPORT-INTERFACE", SKIRT: "SKIRT", BRIM: "SKIRT", PRIME_TOWER: "PRIME-TOWER"},
}

# ───────────────────────── Stufe 0: Slicer-Fingerabdruck ─────────────────────────
_SIG = [  # (Regex, Name, Familie)
    (r"OrcaSlicer|Orca-Flashforge|ElegooSlicer|AnycubicSlicer", "orcaslicer", "orca"),
    (r"BambuStudio|QIDI ?Studio", "bambustudio", "orca"),
    (r"SuperSlicer", "superslicer", "slic3r"), (r"QIDISlicer", "qidislicer", "slic3r"),
    (r"generated by PrusaSlicer", "prusaslicer", "slic3r"), (r"generated by Slic3r", "slic3r", "slic3r"),
    (r"Cura_SteamEngine", "cura", "cura"), (r"MatterSlice|MatterControl", "mattercontrol", "cura"),
    (r"ideaMaker", "ideamaker", "cura"), (r"Simplify3D", "simplify3d", "s3d"),
    (r"KISSlicer", "kisslicer", "other"), (r"Kiri:Moto", "kirimoto", "other"), (r"IceSL", "icesl", "other"),
    (r"CraftWare", "craftware", "other"), (r"FlashPrint|ffslicer", "flashprint", "other"),
    (r"Miracle.?Grue|MakerBot|MakerWare", "makerbot", "other"), (r"skeinforge", "skeinforge", "other"),
    (r"Creality.?Print", "crealityprint", "orca"), (r"R2[-_](D2|GEN)", "r2-gen", "other"),
]

def detect_slicer(lines):
    head = "\n".join(lines[:600] + lines[-1500:])
    for rx, name, fam in _SIG:
        m = re.search(rx, head, re.I)
        if m:
            return {"name": name, "family": fam, "confidence": 0.99, "evidence": "Signatur: " + m.group(0)}
    # Keine Signatur: Schreibstil auswerten
    st = Counter()
    for ln in lines[:60000]:
        if ln.startswith("G0 "):
            st["g0"] += 1
        elif ln.startswith("G1 "):
            st["g1"] += 1
            if ln.startswith("G1 F") and " X" in ln:
                st["ffirst"] += 1
            if " E." in ln or " E-." in ln:
                st["dot"] += 1
    g1 = max(st["g1"], 1)
    if st["dot"] / g1 > 0.15:
        return {"name": "slic3r-artig", "family": "slic3r", "confidence": 0.6, "evidence": "E ohne führende Null"}
    if st["ffirst"] / g1 > 0.02 and st["g0"] > 0:
        return {"name": "cura-artig", "family": "cura", "confidence": 0.6, "evidence": "F vor XY, G0-Leerfahrten"}
    return {"name": "unbekannt", "family": "other", "confidence": 0.0, "evidence": "keine"}

# ───────────────────────── Stufe 1: Parser ─────────────────────────
class Move:
    __slots__ = "i x0 y0 x1 y1 z dz de L f tool fan accel pa tag truth brk".split()

_TAG_RX = [re.compile(p, re.I) for p in (
    r"^;\s*TYPE:\s*(.+)$", r"^;\s*FEATURE:\s*(.+)$", r"^;\s*feature\s+(.+)$",
    r"^;\s*segType:\s*(.+)$", r"^;\s*structure:\s*(.+)$", r"^;\s*'([^']+)'")]
_PAR = re.compile(r"([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))")
_CMD = re.compile(r"^\s*(?:N\d+\s*)?([GMT])\s*(\d+)")

def parse(lines):
    moves, info = [], {"volumetric": False, "dia": None, "m101": False, "tool_changes": 0, "lh": None}
    x = y = z = 0.0
    pos_e = defaultdict(float)
    abs_xyz, abs_e, unit, f, tool, fan = True, True, 1.0, 1500.0, 0, 0.0
    accel = pa = 0.0
    tag, inline, block, brk, m101 = None, False, False, True, False
    for i, raw in enumerate(lines):
        s = raw.strip()
        if not s:
            continue
        if s[0] == ";":
            for rx in _TAG_RX:
                m = rx.match(s)
                if m:
                    tag, inline, block = m.group(1).strip(), False, True
                    break
            m = re.match(r";\s*(?:Z|Z_HEIGHT)\s*:\s*([\d.]+)\s*$", s)
            if m:                     # Z steht manchmal NUR im Kommentar (Z kommt dann aus einem Makro)
                z = float(m.group(1))
                continue
            m = re.match(r";\s*(?:layer_height|sliceHeight|layer height)\s*[=:,]\s*(\d*\.\d+)", s, re.I)
            if m and not info["lh"]:
                info["lh"] = float(m.group(1))
            m = re.search(r"filament_?diameters?\s*[=,:]\s*([12]\.\d+)", s, re.I)
            if m:
                info["dia"] = float(m.group(1))
            continue
        if s[0] == "(":  # Skeinforge
            m = re.match(r"\(<(perimeter|edge|loop|infill|bridge\w*)\b[^>]*>?\s*(outer|inner)?", s)
            if m:
                k = m.group(1)
                tag = ((m.group(2) or "outer") + " perimeter" if k in ("perimeter", "edge")
                       else "bridge" if k.startswith("bridge") else k)
            continue
        code, _, com = s.partition(";")
        code = re.sub(r"\([^)]*\)", "", code)
        U = code.upper()
        if U.startswith("SET_VELOCITY_LIMIT"):
            m = re.search(r"\bACCEL=([\d.]+)", U); accel = float(m.group(1)) if m else accel
            continue
        if U.startswith("SET_PRESSURE_ADVANCE"):
            m = re.search(r"\bADVANCE=([\d.]+)", U); pa = float(m.group(1)) if m else pa
            continue
        c = _CMD.match(U)
        if not c:
            continue
        letter, num = c.group(1), int(c.group(2))
        p = {k: float(v) for k, v in _PAR.findall(U[c.end():])}
        if letter == "T":
            if num < 32 and num != tool:
                tool, brk = num, True
                info["tool_changes"] += 1
            continue
        if letter == "M":
            if num == 82: abs_e = True
            elif num == 83: abs_e = False
            elif num == 106 and p.get("P", 0) in (0, 1): fan = p.get("S", 255) / 255
            elif num == 107: fan = 0.0
            elif num == 204: accel = p.get("S", p.get("P", accel))
            elif num == 900: pa = p.get("K", pa)
            elif num == 572: pa = p.get("S", pa)
            elif num == 101: m101 = info["m101"] = True
            elif num == 103: m101, brk = False, True
            elif num == 200:
                on = p.get("S", 1 if p.get("D", 0) > 0 else 0) > 0
                info["volumetric"] = info["volumetric"] or on
                if p.get("D", 0) > 0: info["dia"] = p["D"]
            continue
        if num in (20, 21):
            unit = 25.4 if num == 20 else 1.0
        elif num in (90, 91):
            abs_xyz = abs_e = num == 90
        elif num == 92:
            x, y, z = (p.get(k, v / unit) * unit for k, v in (("X", x), ("Y", y), ("Z", z)))
            for k in "EAB":
                if k in p: pos_e[k] = p[k] * unit
        elif num in (10, 11, 28):
            brk = True
            if num == 28: x = y = z = 0.0
        elif num in (0, 1, 2, 3):
            f = p.get("F", f / unit) * unit
            nx, ny, nz = x, y, z
            if abs_xyz:
                nx = p["X"] * unit if "X" in p else x
                ny = p["Y"] * unit if "Y" in p else y
                nz = p["Z"] * unit if "Z" in p else z
            else:
                nx += p.get("X", 0) * unit; ny += p.get("Y", 0) * unit; nz += p.get("Z", 0) * unit
            de, has_e = 0.0, False
            for k in "EAB":
                if k in p:
                    has_e = True
                    v = p[k] * unit
                    if abs_e:
                        de += v - pos_e[k]; pos_e[k] = v
                    else:
                        de += v; pos_e[k] += v
            pts = [(x, y), (nx, ny)]
            if num in (2, 3):
                pts = _arc(x, y, nx, ny, p, num == 2, unit)
            total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
            if m101 and not has_e and num != 0:
                de = total * 0.037  # alte Codes ohne E: Nennquerschnitt annehmen
            if total > 1e-4 and de > 1e-7:
                t = tag
                if com and not block:
                    ct = norm_tag(com)
                    if ct in ALIASES:
                        t, inline = ("inline " + ct if "inline " + ct in ALIASES else com.strip()), True
                    elif inline: t = None
                prev = pts[0]
                for q in pts[1:]:
                    L = math.dist(prev, q)
                    if L < 1e-5: continue
                    mv = Move()
                    mv.i, mv.x0, mv.y0, mv.x1, mv.y1 = i, prev[0], prev[1], q[0], q[1]
                    mv.z, mv.dz, mv.de, mv.L, mv.f = nz, nz - z, de * L / total, L, f
                    mv.tool, mv.fan, mv.accel, mv.pa, mv.tag, mv.brk = tool, fan, accel, pa, t, brk
                    moves.append(mv)
                    prev, brk = q, False
            elif total > 1e-4 or de < -1e-7:
                brk = True
            x, y, z = nx, ny, nz
    return moves, info

def _arc(x0, y0, x1, y1, p, cw, unit):
    if "I" in p or "J" in p:
        cx, cy = x0 + p.get("I", 0) * unit, y0 + p.get("J", 0) * unit
    elif "R" in p:
        r, d = p["R"] * unit, math.dist((x0, y0), (x1, y1))
        if d < 1e-9: return [(x0, y0), (x1, y1)]
        h = math.sqrt(max(r * r - d * d / 4, 0)) * (-1 if cw == (r > 0) else 1)
        cx, cy = (x0 + x1) / 2 - h * (y1 - y0) / d, (y0 + y1) / 2 + h * (x1 - x0) / d
    else:
        return [(x0, y0), (x1, y1)]
    r = math.hypot(x0 - cx, y0 - cy)
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    sw = (a0 - a1 if cw else a1 - a0) % (2 * math.pi) or 2 * math.pi
    n = max(2, int(sw * r / 0.8) + 1, int(sw / 0.25) + 1)
    d = -sw if cw else sw
    return [(x0, y0)] + [(cx + r * math.cos(a0 + d * k / n), cy + r * math.sin(a0 + d * k / n))
                         for k in range(1, n)] + [(x1, y1)]

# ───────────────────────── Pfade, Schichten, Raster ─────────────────────────
class Path:
    def __init__(s, m, chain):
        s.moves, s.chain, s.length, s.de = [], chain, 0.0, 0.0
        s.f, s.tool, s.fan, s.accel, s.pa, s.tag, s.z = m.f, m.tool, m.fan, m.accel, m.pa, m.tag, m.z
        s.votes = defaultdict(dict)   # Stufe -> {Feature: Gewicht}
        s.mod, s.pattern, s.closed, s.role = set(), None, False, None
    def add(s, m):
        s.moves.append(m); s.length += m.L; s.de += m.de
    def vote(s, stage, feat, w):
        s.votes[stage][feat] = s.votes[stage].get(feat, 0) + w

def build_paths(moves, vase_h=None):
    paths, chain, cur, start, clen, closed_now = [], 0, None, None, 0.0, False
    z0 = 0.0
    for m in moves:
        newchain = cur is None or m.brk or m.tool != cur.tool or (closed_now and m.L > 0.6) \
            or (vase_h and abs(m.dz) > 1e-6 and m.z - z0 > vase_h * 1.01)
        new = newchain or m.tag != cur.tag or abs(m.f - cur.f) > 0.03 * cur.f or m.accel != cur.accel \
            or m.pa != cur.pa or (abs(m.z - cur.z) > 0.06 and abs(m.dz) < 1e-6)
        if not new and m.L > 0.1 and cur.length > 1.5:
            r = (m.de / m.L) / (cur.de / cur.length)
            # kurze Segmente nur bei eindeutigem Sprung trennen (z. B. Spirale -> Bügeln ohne Leerfahrt)
            new = r > 2.0 or r < 0.5 or (m.L > 0.8 and (r > 1.25 or r < 0.8))
        if newchain:
            chain += 1; start, clen, closed_now = (m.x0, m.y0), 0.0, False
            z0 = m.z - m.dz
        if new:
            cur = Path(m, chain); paths.append(cur)
        if newchain: area2 = 0.0
        cur.add(m); clen += m.L
        area2 += (m.x0 - start[0]) * (m.y1 - start[1]) - (m.x1 - start[0]) * (m.y0 - start[1])
        if clen > 2.5 and math.dist(start, (m.x1, m.y1)) < 0.4 and abs(area2) / 2 > 0.22 * clen:
            closed_now = True
    return paths

class Grid:
    CELL = 0.16
    def __init__(s, ox, oy):
        s.rows, s.ox, s.oy = {}, ox, oy
    def stamp(s, x0, y0, x1, y1, w):
        c = s.CELL; r = max(1, int(round(w / 2 / c)))
        disk = [(dy, int(math.sqrt(r * r - dy * dy))) for dy in range(-r, r + 1)]
        L = math.hypot(x1 - x0, y1 - y0); n = int(L / (c * max(1, r * 0.6))) + 1
        rows = s.rows
        for k in range(n + 1):
            cx = int((x0 + (x1 - x0) * k / n - s.ox) / c); cy = int((y0 + (y1 - y0) * k / n - s.oy) / c)
            for dy, h in disk:
                if cx - h >= 0:
                    rows[cy + dy] = rows.get(cy + dy, 0) | (((1 << (2 * h + 1)) - 1) << (cx - h))
    def get(s, x, y):
        cx = int((x - s.ox) / s.CELL)
        return cx >= 0 and (s.rows.get(int((y - s.oy) / s.CELL), 0) >> cx) & 1

def wmedian(pairs):
    pairs = sorted(pairs)
    half, acc = sum(w for _, w in pairs) / 2, 0
    for v, w in pairs:
        acc += w
        if acc >= half: return v
    return 0.0

def inside(loops, x, y, skip=None):
    """even-odd: liegt (x,y) im Material laut Außenwand-Schleifen?"""
    n = 0
    for cid, (bx0, by0, bx1, by1), pts in loops:
        if cid == skip or not (bx0 <= x <= bx1 and by0 <= y <= by1): continue
        c, j = False, len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]; xj, yj = pts[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
            j = i
        n += c
    return n % 2 == 1

# ───────────────────────── Geometrie je Pfad ─────────────────────────
def sample(p, step=0.5):
    out, s, nxt = [], 0.0, step / 2
    for m in p.moves:
        ux, uy = (m.x1 - m.x0) / m.L, (m.y1 - m.y0) / m.L
        while nxt <= s + m.L:
            t = nxt - s
            out.append((m.x0 + ux * t, m.y0 + uy * t, ux, uy, nxt)); nxt += step
        s += m.L
    if not out:
        m = max(p.moves, key=lambda m: m.L)
        out = [((m.x0 + m.x1) / 2, (m.y0 + m.y1) / 2, (m.x1 - m.x0) / m.L, (m.y1 - m.y0) / m.L, p.length / 2)]
    return out

def neighbour(h, pid, q, sign, w, maxd=7.0):
    """nächste parallele Bahn seitlich: (Mittenabstand, Pfad-ID)"""
    x, y, ux, uy, s = q
    nx, ny = -uy * sign, ux * sign
    best, bp, seen = 99.0, None, set()
    for k in range(int(maxd) + 1):
        bx, by = x + nx * k, y + ny * k
        for key in {(int((bx + dx) // 1), int((by + dy) // 1)) for dx in (-.4, .4) for dy in (-.4, .4)}:
            if key in seen: continue
            seen.add(key)
            for qx, qy, vx, vy, qp, qs in h.get(key, ()):
                dx, dy = qx - x, qy - y
                t = dx * nx + dy * ny
                if 0.4 * w < t < best and t < maxd and abs(dx * ux + dy * uy) < 0.36 and abs(ux * vy - uy * vx) < 0.3 \
                        and not (qp == pid and abs(qs - s) < 3 * w + t):
                    best, bp = t, qp
        if best < k: break
    return best, bp

class Ctx:
    pass

# ───────────────────────── Hauptanalyse ─────────────────────────
def analyze(source, use_tags=True, model=None, names=None, filament_diameter=None):
    """source: Dateipfad oder Liste von Zeilen. names: Preset-Name oder {KANON: eigener Name}."""
    if isinstance(source, str):
        with open(source, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().split("\n")
    else:
        lines = [ln.rstrip("\r\n") for ln in source]
    slicer = detect_slicer(lines)
    moves, info = parse(lines)
    res = Result(lines, slicer)
    if not moves:
        res.warnings.append("Keine extrudierenden Bewegungen gefunden."); return res
    # Tags getrennt aufheben; blind dürfen sie nicht einmal die Pfadgrenzen beeinflussen
    for m in moves:
        m.truth = m.tag
        if not use_tags: m.tag = None
    total_len = sum(m.L for m in moves)
    vase = sum(m.L for m in moves if abs(m.dz) > 1e-6) > 0.1 * total_len
    vase_h = (info["lh"] or 0.2) if vase else None
    paths = build_paths(moves, vase_h)
    for p in paths:
        # Spiralwand: Z steigt stetig (viele Einzelschritte sind kleiner als die Ausgabegenauigkeit)
        p.vase = vase and p.moves[-1].z - p.moves[0].z > 0.02 and all(m.dz > -1e-6 for m in p.moves[1:]) \
            and sum(m.L for m in p.moves if m.dz > 1e-6) > 0.2 * p.length
        if vase:
            p.z = sorted(m.z for m in p.moves)[len(p.moves) // 2]
    if vase:
        ramp = [p.vase for p in paths]
        for a, b in zip(paths, paths[1:]):
            if a.vase and not b.vase and not b.moves[0].brk and abs(b.z - a.z) < vase_h: b.vase = True

    # Schichten
    if vase:
        first = min(p.z for p in paths)
        for p in paths:
            p.z = first + math.floor((p.z - first) / vase_h + 0.75) * vase_h
    zs = sorted({round(p.z, 3) for p in paths})
    steps = Counter(round(b - a, 2) for a, b in zip(zs, zs[1:]) if 0.04 <= b - a <= 1.0)
    lh = vase_h or (steps.most_common(1)[0][0] if steps else info["lh"] or 0.2)
    levels = []
    for z in zs:
        if not levels or z - levels[-1] > max(0.035, lh * 0.45): levels.append(z)
    import bisect
    layers = defaultdict(list)
    for pid, p in enumerate(paths):
        p.id = pid
        p.layer = max(0, bisect.bisect_right(levels, p.z + 1e-6) - 1)
        p.h = (levels[p.layer] - levels[p.layer - 1]) if p.layer else levels[0]
        p.h = p.h if 0.03 < p.h <= 1.2 else lh
        p.first = p.layer == 0
        layers[p.layer].append(p)
    chains = defaultdict(list)
    for p in paths: chains[p.chain].append(p)

    # Nachbarschafts-Hash
    hashes = {}
    for L, ps in layers.items():
        h = defaultdict(list)
        for p in ps:
            p.samples = sample(p)
            for x, y, ux, uy, s in p.samples:
                h[(int(x // 1), int(y // 1))].append((x, y, ux, uy, p.id, s))
        hashes[L] = h
    for ps in chains.values():
        a, b = ps[0].moves[0], ps[-1].moves[-1]
        tot = sum(p.length for p in ps)
        area2 = sum((m.x0 - a.x0) * (m.y1 - a.y0) - (m.x1 - a.x0) * (m.y0 - a.y0) for p in ps for m in p.moves)
        closed = tot > 2.5 and math.dist((a.x0, a.y0), (b.x1, b.y1)) < 0.9 and abs(area2) / 2 > 0.22 * tot
        for p in ps: p.closed, p.chain_len = closed, tot

    # Selbstkalibrierung: E-Einheit anhand gemessener Bahnabstände prüfen
    gaps = Counter()
    med_de = wmedian([(p.de / p.length, p.length) for p in paths])
    closed_paths = [p for p in paths if p.closed and p.length > 8 and p.de / p.length > 0.5 * med_de]
    for p in closed_paths[:: max(1, len(closed_paths) // 300)]:
        for q in p.samples[:: max(1, len(p.samples) // 8)]:
            for sg in (1, -1):
                g, _ = neighbour(hashes[p.layer], p.id, q, sg, 0.45, 2.5)
                if g < 2.5: gaps[round(g / 0.02) * 0.02] += 1
    spacing_meas = gaps.most_common(1)[0][0] if gaps else None
    rounded = slicer["family"] not in ("cura",)
    def widths(k):
        out = []
        for p in paths:
            a = p.de / p.length * k
            out.append(a / p.h + p.h * (1 - math.pi / 4) if rounded else a / p.h)
        return out
    dia = filament_diameter or info["dia"] or 1.75
    k = 1.0 if info["volumetric"] else math.pi * dia * dia / 4
    W = widths(k)
    med = wmedian([(w, p.length) for w, p in zip(W, paths)])
    if not (info["volumetric"] or info["dia"] or filament_diameter or info["m101"]) and spacing_meas \
            and not 0.65 < med / spacing_meas < 1.6:
        cands = {"1.75 mm": math.pi * 1.75 ** 2 / 4, "2.85 mm": math.pi * 2.85 ** 2 / 4, "volumetrisch": 1.0}
        best = min(cands, key=lambda c: abs(math.log(wmedian(
            [(w, p.length) for w, p in zip(widths(cands[c]), paths)]) / spacing_meas)))
        W, k = widths(cands[best]), cands[best]
        res.warnings.append("E-Einheit aus Bahnabstand geschätzt: " + best)
    for p, w in zip(paths, W):
        p.w = min(max(w, 0.05), 3.0); p.area = p.de / p.length * k
    base_w = wmedian([(p.w, p.length) for p in paths if p.closed]) or wmedian([(p.w, p.length) for p in paths])
    base_a = wmedian([(p.area, p.length) for p in paths])
    nozzle = min((0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0, 1.2), key=lambda n: abs(n * 1.1 - base_w))

    # Raster je Schicht
    ox = min(min(m.x0, m.x1) for m in moves) - 5; oy = min(min(m.y0, m.y1) for m in moves) - 5
    def raster(ps):
        g = Grid(ox, oy)
        for p in ps:
            for m in p.moves: g.stamp(m.x0, m.y0, m.x1, m.y1, p.w)
        return g
    grids = {L: raster(ps) for L, ps in layers.items()}
    nL = len(levels); empty = Grid(ox, oy)

    # Nachbarn, Luftseiten, Dichte
    for p in paths:
        g, h = grids[p.layer], hashes[p.layer]
        S = p.samples[:: max(1, len(p.samples) // 24)]
        p.probe = S
        d = p.w * 0.95
        touch, air, near, nb = [0, 0], [0, 0], [], [Counter(), Counter()]
        for q in S:
            m_gap = 99.0
            for j, sg in enumerate((1, -1)):
                gap, other = neighbour(h, p.id, q, sg, p.w)
                if gap <= 1.45 * max(p.w, base_w * 0.8):
                    touch[j] += 1; nb[j][other] += 1
                elif not g.get(q[0] - q[3] * sg * d, q[1] + q[2] * sg * d):
                    air[j] += 1
                m_gap = min(m_gap, gap)
            near.append(m_gap)
        n = len(S)
        p.touch, p.air, p.nb = [t / n for t in touch], [a / n for a in air], nb
        near.sort(); p.spacing = near[n // 2]
        p.density = min(1.2, base_w / p.spacing) if p.spacing < 90 else 0.0
        p.rel_area = p.area / base_a
    ctx = Ctx()
    ctx.__dict__.update(paths=paths, layers=layers, chains=chains, grids=grids, nL=nL, base_w=base_w,
                        empty=empty, lh=lh, hashes=hashes)

    _stage_walls(ctx)
    _stage_support(ctx)
    _stage_context(ctx, info)
    _stage_surfaces(ctx)
    _stage_internal_bridge(ctx)
    if model: _stage_model(ctx, model)
    if use_tags: _stage_tags(ctx)
    _stage_kinematics(ctx)
    _fuse(ctx)
    _stage_sequence(ctx)
    _modifiers(ctx)
    _patterns(ctx)

    res.paths, res.layers, res.nozzle, res.layer_height = paths, levels, nozzle, lh
    res.extrusion_lines = {m.i for m in moves}
    res._segments(names)
    return res

# ───────────────────────── Stufe 3: Wände ─────────────────────────
def _draft_shield(ctx):
    """geschlossene Schleife mit Luft auf beiden Seiten, die alles andere umschließt"""
    for ps in ctx.layers.values():
        if len(ps) < 3: continue
        bb = {p.id: (min(m.x0 for m in p.moves), min(m.y0 for m in p.moves),
                     max(m.x0 for m in p.moves), max(m.y0 for m in p.moves)) for p in ps}
        lines = {p.id for p in ps if len(p.moves) <= 2 and p.length > 30}     # z.B. Purge-Linie außerhalb
        for p in ps:
            if p.closed and min(p.air) > 0.9:
                a = bb[p.id]
                if all(a[0] < b[0] - 1.5 and a[1] < b[1] - 1.5 and a[2] > b[2] + 1.5 and a[3] > b[3] + 1.5
                       for i, b in bb.items() if i != p.id and i not in lines):
                    p.role, p.depth = SKIRT, None; p.votes["geometry"] = {SKIRT: 4.0}
def _loops_of(ctx, ps):
    out = {}
    for p in ps:
        if p.role == OUTER_WALL and p.closed and p.chain not in out:
            pts = [(m.x0, m.y0) for q in ctx.chains[p.chain] for m in q.moves]
            xs, ys = [a for a, _ in pts], [b for _, b in pts]
            out[p.chain] = (p.chain, (min(xs), min(ys), max(xs), max(ys)), pts)
    return list(out.values())

def _turn_points(ps):
    """Stellen, an denen Bahnen enden oder scharf umkehren (so setzt Füllung an Wände an)."""
    h = defaultdict(list)
    for p in ps:
        if p.closed: continue
        mv = p.moves
        pts = [(mv[0].x0, mv[0].y0), (mv[-1].x1, mv[-1].y1)]
        pts += [(a.x1, a.y1) for a, t in zip(mv, _turns(p)) if abs(t) > 1.0]
        for x, y in pts: h[(int(x // 1), int(y // 1))].append((x, y, p.id))
    return h

def _attached(p, h):
    found = [set(), set()]
    for x, y, ux, uy, _ in p.samples:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for qx, qy, q in h.get((int(x // 1) + dx, int(y // 1) + dy), ()):
                    if q == p.id: continue
                    along = (qx - x) * ux + (qy - y) * uy
                    side = -(qx - x) * uy + (qy - y) * ux
                    if abs(along) <= 0.3 and 0.3 * p.w < abs(side) <= 1.3 * p.w:
                        found[0 if side > 0 else 1].add((round(qx, 1), round(qy, 1), q))
    return [len(found[0]), len(found[1])]

def _straight(p):
    a, b = p.moves[0], p.moves[-1]
    return math.dist((a.x0, a.y0), (b.x1, b.y1)) > 0.97 * p.length

def _in_series(ctx, p):
    """offene gerade Linie mit ebenso offenen, geraden, ähnlich langen Nachbarn = Füllmuster"""
    if p.closed or not _straight(p): return False
    for side in p.nb:
        for i, c in side.items():
            q = ctx.paths[i]
            if q.depth is None and not q.closed and c >= 0.5 * len(p.probe) and _straight(q) \
                    and 0.8 < q.length / p.length < 1.25:
                return True
    return False

def _stage_walls(ctx):
    # Brim-artige Bahnen (Schicht 0, nichts darüber) zählen für die Wandsuche als Luft
    up = ctx.grids.get(1)
    brimlike = {p.id for p in ctx.layers.get(0, []) if up and _frac(p.probe, up.get) < 0.12}
    ground = ctx.grids[0]
    if brimlike:
        ground = Grid(ground.ox, ground.oy)
        for p in ctx.layers[0]:
            if p.id not in brimlike:
                for m in p.moves: ground.stamp(m.x0, m.y0, m.x1, m.y1, p.w)
    cand = {}
    for p in ctx.paths:
        p.depth = None
        if p.vase:                       # Z steigt beim Extrudieren: Spiralwand
            p.role, p.depth = OUTER_WALL, 0; p.mod.add("vase")
            continue
        if p.rel_area < 0.45 or p.id in brimlike: continue
        air, touch = list(p.air), list(p.touch)
        if p.layer == 0:
            for j in (0, 1):
                b = sum(c for i, c in p.nb[j].items() if i in brimlike) / len(p.probe)
                air[j] = min(1.0, air[j] + b); touch[j] = max(0.0, touch[j] - b)
        longish = p.closed or p.chain_len > 8 * p.w
        # geschlossene Kontur: eine Seite Luft, andere Material (auch wenn die Füllung quer dazu läuft)
        shell = longish and max(air) >= 0.7 and min(air) <= 0.35 and (p.closed or max(touch) >= 0.5)
        single = p.closed and min(air) >= 0.6 and p.chain_len > 6      # einzelne Wand / Vase / Turm
        if shell or single:
            # Außenluft-Wert: wie leer ist es auf der Luftseite auch weiter draußen?
            sg = 1 if air[0] >= air[1] else -1
            g = ground if p.layer == 0 else ctx.grids[p.layer]
            p.ext = sum(_frac3(p, g, sg, k) for k in (1, 2, 3)) / 3
            cand[p.id] = p
    ends = {L: _turn_points(ps) for L, ps in ctx.layers.items()}
    for p in cand.values():
        att = _attached(p, ends[p.layer])                 # Ansatzpunkte je Seite (links, rechts)
        air_sides = [j for j in (0, 1) if p.air[j] >= 0.7] or [0 if p.air[0] >= p.air[1] else 1]
        need = max(2.0, 0.06 * p.length)
        # Zweite Kontrolle: liegt im selben Wandstapel eine Bahn mit viel freierer Außenseite?
        near = [ctx.paths[i] for side in p.nb for i in side]
        near += [ctx.paths[i] for q in near for side in q.nb for i in side]
        rival = any(q.id in cand and q.ext > p.ext + 0.3 for q in near)
        if not all(att[j] >= need for j in air_sides) and not rival: p.role, p.depth = OUTER_WALL, 0
    # Ketten-Konsens: teilt ein Tempowechsel eine Schleife, gilt die Mehrheit
    for ps in ctx.chains.values():
        tot = sum(p.length for p in ps)
        if len(ps) > 1 and sum(p.length for p in ps if p.role == OUTER_WALL) > 0.6 * tot:
            for p in ps: p.role, p.depth = OUTER_WALL, 0
    _draft_shield(ctx)
    ctx.footprint = {L: _loops_of(ctx, ps) for L, ps in ctx.layers.items()}
    for depth in range(1, 9):
        new = []
        for p in ctx.paths:
            if p.role or p.rel_area < 0.45: continue
            best = max((sum(c for i, c in side.items() if ctx.paths[i].depth == depth - 1) for side in p.nb))
            frac = best / max(1, len(p.probe))
            if (p.closed and frac >= 0.5) or (frac >= (0.75 if _straight(p) else 0.6) and p.chain_len > 8 * p.w
                                              and not _in_series(ctx, p)):
                new.append(p)
        if not new: break
        for p in new: p.role, p.depth = INNER_WALL, depth
    wg = {}
    for L, ps in ctx.layers.items():
        g = wg[L] = Grid(ctx.grids[L].ox, ctx.grids[L].oy)
        for p in ps:
            if p.role in WALLS and (max(p.touch) >= 0.5 or p.vase):     # nur Wände mit Partner
                for m in p.moves: g.stamp(m.x0, m.y0, m.x1, m.y1, p.w * 1.3)
    for _ in range(2):
        add = []
        for p in ctx.paths:
            if p.role or not p.closed or p.rel_area < 0.45 or p.chain_len < 8 or p.layer == 0 \
                    or max(p.touch) < 0.5: continue
            for d in (-1, 1):
                g = wg.get(p.layer + d)
                if g and _frac(p.probe, g.get) >= 0.85:
                    add.append(p); break
        for p in add:
            p.role, p.depth = INNER_WALL, 1
            for m in p.moves: wg[p.layer].stamp(m.x0, m.y0, m.x1, m.y1, p.w * 1.3)

    # Wandzahl: ab welcher Ringtiefe wechseln die Einstellungen? Dahinter ist es konzentrische Füllung.
    first_f = defaultdict(list)
    for p in ctx.paths:
        if p.role == INNER_WALL and p.depth == 1: first_f[p.layer].append((p.f, p.length))
    ref = {L: wmedian(v) for L, v in first_f.items()}
    cut, seen = {}, defaultdict(lambda: [0.0, 0.0])
    for p in ctx.paths:
        if p.role == INNER_WALL and p.depth > 1 and p.layer > 0 and p.layer in ref:
            differs = abs(p.f - ref[p.layer]) > 0.05 * ref[p.layer]
            seen[p.depth][0] += p.length * differs; seen[p.depth][1] += p.length
            if differs: cut[p.layer] = min(cut.get(p.layer, 99), p.depth)
    # nur ein SYSTEMATISCHER Tempowechsel zählt (Abkühl-Drosselung streut sonst Zufallstreffer)
    cut = {L: d for L, d in cut.items() if seen[d][0] > 0.7 * seen[d][1]}
    md = {}
    for p in ctx.paths:
        if p.role in WALLS and p.closed: md[p.layer] = max(md.get(p.layer, 0), p.depth)
    if cut:
        limit = Counter(cut.values()).most_common(1)[0][0]          # erste Ringtiefe, die Füllung ist
    else:
        limit = (max(Counter(md.values()).most_common(1)[0][0], 1) + 1) if len(md) > 3 else 99
    for p in ctx.paths:
        if p.role == INNER_WALL and p.depth >= limit:
            p.role, p.depth = None, None; p.pattern = "concentric"
        if p.role:
            p.vote("geometry", p.role, 6.0 if p.vase else 3.0 if p.closed else 2.0)

# ───────────────────────── Stufe 4: Stützen ─────────────────────────
def _frac3(p, g, sg, k):
    d = p.w * 0.95 * k
    return sum(1 for x, y, ux, uy, _ in p.probe if not g.get(x - uy * sg * d, y + ux * sg * d)) / len(p.probe)

def _frac(samples, fn):
    return sum(1 for q in samples if fn(q[0], q[1])) / max(1, len(samples))

def _lonely_loop_support(ctx):
    """Druckt das Objekt mit mehreren Wänden, ist eine Schleife OHNE jeden Wandpartner keine
    Bauteilwand, sondern Stützen-Umrandung (Kiri:Moto, Baumstützen; auch ohne Z-Spalt)."""
    outer = [p for p in ctx.paths if p.role == OUTER_WALL and p.closed and not p.vase]
    partnered = sum(p.length for p in outer if max(p.touch) >= 0.5)
    inner = sum(p.length for p in ctx.paths if p.role == INNER_WALL)
    if partnered < 200 or inner < 0.5 * partnered:
        return
    lonely = [p for p in outer if max(p.touch) < 0.2 and min(p.air) >= 0.4
              and (p.layer > 0 or (1 in ctx.grids and _frac(p.probe, ctx.grids[1].get) > 0.3))]
    if len(lonely) < 10 or len({p.layer for p in lonely}) < 3:
        return
    for p in lonely:
        p.role, p.depth = SUPPORT, None; p.votes["geometry"] = {SUPPORT: 4.0}
    for L, ps in ctx.layers.items():
        ctx.footprint[L] = _loops_of(ctx, ps)
    for p in ctx.paths:      # alles außerhalb der echten Umrisse ohne Wandpartner gehört zur Stütze
        if p.role in (None, OUTER_WALL) and not p.vase and not (p.role == OUTER_WALL and max(p.touch) >= 0.5) \
                and p.layer > 0 and ctx.footprint[p.layer] \
                and sum(c for side in p.nb for i, c in side.items() if ctx.paths[i].role in WALLS) < 0.3 * len(p.probe) \
                and _frac(p.probe, lambda x, y: inside(ctx.footprint[p.layer], x, y, p.chain)) < 0.25:
            p.role, p.depth = SUPPORT, None
            p.votes["geometry"] = {SUPPORT: 3.5}
    sup = {L: [p for p in ps if p.role == SUPPORT] for L, ps in ctx.layers.items()}
    grid = {}
    for L, ps in sup.items():
        g = grid[L] = Grid(ctx.grids[L].ox, ctx.grids[L].oy)
        for p in ps:
            for m in p.moves: g.stamp(m.x0, m.y0, m.x1, m.y1, max(p.w, 2.5))
    for L, ps in sup.items():     # Interface = dicht UND am oberen Ende der Stützsäule
        above = grid.get(L + 3)
        for p in ps:
            if L > 0 and p.density >= 0.75 and not p.closed and p.length > 15 \
                    and (not above or _frac(p.probe, above.get) < 0.3):
                p.role = SUPPORT_INTERFACE; p.votes["geometry"] = {SUPPORT_INTERFACE: 3.5}

def _stage_support(ctx):
    _lonely_loop_support(ctx)
    G, e = ctx.grids, ctx.empty
    sup = {}   # Schicht -> Raster der Stützen
    for L in sorted(ctx.layers, reverse=True):
        ps = ctx.layers[L]
        g1, g2, g3 = (G.get(L + d, e) for d in (1, 2, 3))
        above_sup = sup.get(L + 1)
        found = []
        for p in ps:
            if p.layer != L or p.role in SUPPORTS: continue
            if sum(c for side in p.nb for i, c in side.items() if ctx.paths[i].role in WALLS) >= 0.5 * len(p.probe):
                continue
            has_inner = any(ctx.paths[i].depth == 1 for side in p.nb for i in side)
            if p.vase or p.role == INNER_WALL or (p.role == OUTER_WALL and has_inner): continue
            S = p.probe
            ins = _frac(S, lambda x, y: inside(ctx.footprint[L], x, y, p.chain))
            if ins > 0.5: continue
            gap = _frac(S, lambda x, y: not g1.get(x, y) and (g2.get(x, y) or g3.get(x, y)))
            col = _frac(S, lambda x, y: above_sup.get(x, y)) if above_sup else 0
            if gap >= 0.6 and L > 0:
                p.sup_top = True; found.append((p, 3.5))
            elif col >= 0.5:
                found.append((p, 3.0))
        if found:
            ids = {p.id for p, _ in found}
            # direkt angrenzende Bahnen derselben Insel mitnehmen
            for p, _ in list(found):
                for side in p.nb:
                    for i in side:
                        q = ctx.paths[i]
                        if i not in ids and q.role is None and q.tag == p.tag and abs(q.f - p.f) < .03 * p.f:
                            ids.add(i); found.append((q, 2.0))
            g = Grid(G[L].ox, G[L].oy)
            for p, _ in found:
                for m in p.moves: g.stamp(m.x0, m.y0, m.x1, m.y1, max(p.w, 2.5))
            sup[L] = g
        for p, w in found:
            top = any(getattr(p, "sup_top", False) or (L + d) in sup and p.density >= 0.6 and L + d + 1 not in sup
                      for d in (0, 1, 2))
            feat = SUPPORT_INTERFACE if p.density >= 0.6 and top and L > 0 else SUPPORT
            if p.rel_area < 0.45: feat = SUPPORT_IRONING
            p.role = feat; p.votes["geometry"] = {feat: w}
    for L, ps in ctx.layers.items():  # Modellraster ohne Stützen neu
        model = [p for p in ps if p.role not in SUPPORTS]
        ctx.footprint[L] = _loops_of(ctx, model)

# ───────────────────────── Stufe 2: Kontext ─────────────────────────
def _stage_context(ctx, info):
    paths, layers, G = ctx.paths, ctx.layers, ctx.grids
    def put(p, feat, w, extra=True):
        p.role = feat; p.votes["geometry"] = {feat: w}
    # Raft: unterste Schichten ganz ohne Wandschleifen
    first_wall = next((L for L in sorted(layers) if ctx.footprint[L]), 0)
    coarse = sum(p.length for p in layers[0] if p.w > 1.3 * ctx.base_w or p.density < 0.6)
    if 0 < first_wall <= 6 and coarse > 0.5 * sum(p.length for p in layers[0]) \
            and not any(p.closed and p.role in WALLS for L in range(first_wall) for p in layers.get(L, [])):
        for L in range(first_wall):
            for p in layers.get(L, []): put(p, RAFT, 4.0)
    is_raft = any(p.role == RAFT for p in layers[0])
    base = ctx.base = first_wall if is_raft else 0
    # Skirt/Brim: erste Modellschicht, darüber nichts
    up = G.get(base + 1)
    if up and layers.get(base):
        cand = {p.id for p in layers[base] if p.role not in SUPPORTS
                and _frac(p.probe, up.get) < 0.12 and (p.closed or p.chain_len > 30)}
        obj = [p for p in layers[base] if p.id not in cand and p.role not in SUPPORTS]
        touching = {i for i in cand for side in paths[i].nb for j in side if j not in cand}
        touching |= {j for p in obj for side in p.nb for j in side if j in cand}
        grow = True
        while grow:
            add = {i for i in cand - touching if any(j in touching for s in paths[i].nb for j in s)}
            grow = bool(add); touching |= add
        def gap_to_object(p):
            h, ds = ctx.hashes[p.layer], []
            for q in p.probe:
                best = 99.0
                for sg in (1, -1):
                    g, other = neighbour(h, p.id, q, sg, p.w, ctx.base_w + 1.3)
                    if other is not None and other not in cand: best = min(best, g)
                ds.append(best)
            return sorted(ds)[len(ds) // 2]
        near = {i for i in cand - touching if gap_to_object(paths[i]) <= ctx.base_w + 1.0}
        if near:
            touching |= near
            grow = True
            while grow:
                add = {i for i in cand - touching if any(j in touching for s in paths[i].nb for j in s)}
                grow = bool(add); touching |= add
        first_obj = min((p.id for p in obj), default=10 ** 9)
        for i in cand:
            p = paths[i]
            xs = [m.x0 for m in p.moves] + [p.moves[-1].x1]
            ys = [m.y0 for m in p.moves] + [p.moves[-1].y1]
            straight = math.hypot(max(xs) - min(xs), max(ys) - min(ys)) > 0.93 * p.length
            if straight and p.length > 30 and p.id < first_obj and i not in touching and not p.closed:
                put(p, PURGE, 4.0)
            else:
                put(p, BRIM if i in touching else SKIRT, 3.5)
    for p in paths:  # Purge aus Start-G-Code (eigene Höhe oder lange Einzellinie am Anfang)
        if p.id < 6 and p.first and not p.closed and max(p.air) > .8 and p.length > 50 and len(p.moves) <= 2:
            put(p, PURGE, 4.0)
    # Prime-Tower: erste Extrusion nach Werkzeugwechsel immer am selben Ort
    if info["tool_changes"] >= 3:
        spots = Counter()
        for a, b in zip(paths, paths[1:]):
            if a.tool != b.tool:
                m = b.moves[0]; spots[(round(m.x0 / 15), round(m.y0 / 15))] += 1
        if spots:
            (cx, cy), n = spots.most_common(1)[0]
            if n >= max(3, 0.55 * info["tool_changes"]):
                for p in paths:
                    if all(abs(m.x1 - cx * 15) < 20 and abs(m.y1 - cy * 15) < 20 for m in p.moves):
                        put(p, PRIME_TOWER, 3.5)
    for L, ps in layers.items():   # Turm, Purge, Skirt, Brim, Raft gehören nicht zum Bauteil-Umriss
        ctx.footprint[L] = _loops_of(ctx, [p for p in ps if p.role not in SUPPORTS])

# ───────────────────────── Stufe 5: Flächen und Füllung ─────────────────────────
def _between_walls(ctx, p, wg):
    hit = 0
    for x, y, ux, uy, _ in p.probe:
        hit += all(any(wg.get(x - uy * sg * d, y + ux * sg * d) for d in
                       (0.5 * ctx.base_w, 0.8 * ctx.base_w, 1.15 * ctx.base_w, 1.6 * ctx.base_w)) for sg in (1, -1))
    return hit / len(p.probe)

def _covered_before(ctx, p, fullgrid):
    """Anteil des Pfads, der auf vorher gedrucktem, normal gefülltem Material derselben Höhe liegt"""
    for pid, rows in fullgrid[p.layer]:
        if pid == p.id:
            g = Grid(ctx.grids[p.layer].ox, ctx.grids[p.layer].oy); g.rows = rows
            return _frac(p.probe, g.get)
    return 0.0

def _stage_surfaces(ctx):
    paths, F, G = ctx.paths, ctx.footprint, ctx.grids
    wallgrid, supgrid, fullgrid = {}, {}, {}
    for L, ps in ctx.layers.items():
        fg = fullgrid[L] = []
        g_full = Grid(G[L].ox, G[L].oy)
        for p in sorted(ps, key=lambda p: p.id):
            if p.rel_area < 0.35:
                fg.append((p.id, dict(g_full.rows)))
            else:
                for m in p.moves: g_full.stamp(m.x0, m.y0, m.x1, m.y1, p.w)
        g = wallgrid[L] = Grid(G[L].ox, G[L].oy)
        u = supgrid[L] = Grid(G[L].ox, G[L].oy)
        for p in ps:
            target = g if p.role in WALLS else u if p.role in (SUPPORT, SUPPORT_INTERFACE) else None
            if target:
                for m in p.moves: target.stamp(m.x0, m.y0, m.x1, m.y1, p.w)
    lone = defaultdict(int)
    def lone_key(p):
        m = max(p.moves, key=lambda m: m.L)
        return p.layer, round(math.degrees(math.atan2(m.y1 - m.y0, m.x1 - m.x0)) % 180 / 10) % 18
    for p in paths:
        if not p.role and max(p.touch) < 0.2 and min(p.air) > 0.8: lone[lone_key(p)] += 1
    for p in paths:
        L, S = p.layer, p.probe
        grid_below = G.get(L - 1, ctx.empty)
        p.below = 1.0 if p.first else _frac(S, grid_below.get)
        def inloops(k):
            if F.get(k):
                return _frac(S, lambda x, y: inside(F[k], x, y))
            return _frac(S, G[k].get) if k in G else 0.0
        p.in_below = 1.0 if p.first else inloops(L - 1)
        p.in_above = inloops(L + 1) if L + 1 < ctx.nL else 0.0
        if p.role in WALLS:
            if not p.first and p.below < 0.5:
                p.vote("geometry", OVERHANG_WALL, 3.6)
            continue
        if p.role == SUPPORT_IRONING and p.spacing >= 0.75 * ctx.base_w: p.role = None
        if p.role: continue
        touches_wall = sum(1 for side in p.nb if any(paths[i].depth is not None for i in side))
        wallshare = sum(c for s in p.nb for i, c in s.items() if paths[i].depth is not None) / max(1, len(S))
        if p.rel_area < 0.35 and p.length > 3 and _covered_before(ctx, p, fullgrid) > 0.7:
            under = _frac(S, supgrid[L].get) > 0.5
            p.vote("geometry", SUPPORT_IRONING if under else IRONING, 4.5)
        elif p.rel_area < 0.45 and p.spacing < 0.75 * ctx.base_w:
            under = _frac(S, supgrid[L].get) > 0.5 or any(paths[i].role in SUPPORTS for s in p.nb for i in s)
            p.vote("geometry", SUPPORT_IRONING if under else IRONING, 4.0)
        elif p.chain_len < 40 and (p.w < 0.85 * ctx.base_w or p.length < 8) and (
                _between_walls(ctx, p, wallgrid[L]) >= 0.6 or (wallshare >= 0.6 and touches_wall == 2)):
            p.vote("geometry", GAP_FILL, 3.2)
        elif max(p.touch) < 0.2 and min(p.air) > 0.8 and lone[lone_key(p)] < 4 \
                and _frac(S, lambda x, y: inside(F.get(L, []), x, y)) < 0.3:
            p.vote("geometry", THIN_WALL, 2.5)
        elif p.closed and p.chain_len > 8 and not p.first and p.below < 0.6 and p.pattern != "concentric" \
                and not _straight(p):
            p.vote("geometry", OVERHANG_WALL, 3.3)
        elif (p.density >= 0.68 and sum(p.touch) >= 0.8) or (p.length < 6 and p.spacing < 1.5 * ctx.base_w):
            if p.first or p.layer == getattr(ctx, "base", 0):
                p.vote("geometry", BOTTOM_SURFACE, 3.5)
            elif p.in_below < 0.45 and p.below < 0.6:
                p.vote("geometry", BRIDGE, 3.2)
                if p.in_above < 0.3: p.vote("geometry", TOP_SURFACE, 1.0)
            elif p.in_above < 0.45:
                p.vote("geometry", TOP_SURFACE, 3.2)
            else:
                p.vote("geometry", SOLID_INFILL, 3.0)
                if p.below < 0.75: p.vote("geometry", INTERNAL_BRIDGE, 1.2)
        elif p.layer == getattr(ctx, "base", 0) and (lone[lone_key(p)] >= 4
                or _frac(S, lambda x, y: inside(F.get(L, []), x, y)) > 0.7):
            p.vote("geometry", BOTTOM_SURFACE, 2.5)    # erste Schicht ist praktisch immer Unterseite
        else:
            p.vote("geometry", SPARSE_INFILL, 3.0)

# ───────────────────────── Tags des Slicers (falls vorhanden) ─────────────────────────
def _stage_tags(ctx):
    for p in ctx.paths:
        if not p.tag: continue
        t = norm_tag(p.tag)
        feat = ALIASES.get(t)
        if feat is None:
            if t not in ("custom",): p.raw_custom = p.tag
            continue
        geo = p.votes.get("geometry", {})
        best = max(geo, key=geo.get) if geo else None
        if t in COARSE and best in COARSE[t]:
            feat = best
        p.vote("tag", feat, 12.0)

# ───────────────────────── Stufe 6: Kinematik-Konsens ─────────────────────────
def _sig(p):
    return (p.tool, p.first, round(p.f / 60), p.accel, p.pa, round(p.rel_area, 1))

def _top(votes):
    tot = defaultdict(float)
    for stage, v in votes.items():
        for f, w in v.items(): tot[f] += w
    return dict(tot)

def _stage_internal_bridge(ctx):
    solid = [p for p in ctx.paths if p.votes.get("geometry", {}).get(SOLID_INFILL) and not p.first]
    ref = [p for p in solid if p.below >= 0.75]
    if not ref: return
    rf = wmedian([(p.f, p.length) for p in ref]); ra = wmedian([(p.area, p.length) for p in ref])
    for p in solid:
        if p.below < 0.75 and p.in_above > 0.9 and (abs(p.f - rf) > 0.05 * rf or abs(p.area - ra) > 0.1 * ra):
            # ganz über dem Bauteilinneren = intern; ragt ein Teil ins Freie = normale Brücke
            p.vote("geometry", INTERNAL_BRIDGE if p.in_below > 0.9 else BRIDGE, 3.5)

def _stage_kinematics(ctx):
    total, own = defaultdict(Counter), defaultdict(Counter)
    for p in ctx.paths:
        p.sig = _sig(p)
        s = _top(p.votes)
        if s:
            f = max(s, key=s.get)
            if s[f] >= 2.5:
                total[p.sig][f] += p.length; own[(p.sig, p.chain)][f] += p.length
    for p in ctx.paths:
        rest = total[p.sig] - own[(p.sig, p.chain)]   # eigene Stimme zählt nicht
        n = sum(rest.values())
        if n < 40: continue
        f, v = rest.most_common(1)[0]
        if v / n >= 0.8:
            mine = _top(p.votes)
            strong = mine and max(mine.values()) >= 3.0
            p.vote("kinematics", f, (0.8 if strong else 2.2) * v / n)
    # Außen ist in fast allen Profilen langsamer als innen: schwacher Stichentscheid
    sp = {f: wmedian([(p.f, p.length) for p in ctx.paths if p.role == f and not p.first] or [(0, 1)])
          for f in (OUTER_WALL, INNER_WALL)}
    if 0 < sp[OUTER_WALL] < sp[INNER_WALL] * 0.95:
        for p in ctx.paths:
            if p.role in (OUTER_WALL, INNER_WALL) and not p.first:
                near = min(sp, key=lambda f: abs(sp[f] - p.f))
                if abs(sp[near] - p.f) < 0.03 * p.f: p.vote("kinematics", near, 0.5)

# ───────────────────────── Zusammenführung ─────────────────────────
def _fuse(ctx):
    for p in ctx.paths:
        tot = _top(p.votes)
        if not tot:
            p.feature, p.conf, p.cands = CUSTOM, 0.0, {}; continue
        ex = {f: math.exp(min(w, 30)) for f, w in tot.items()}
        z = sum(ex.values()) + math.e
        p.cands = {f: v / z for f, v in sorted(ex.items(), key=lambda a: -a[1])}
        p.feature = next(iter(p.cands)); p.conf = p.cands[p.feature]
        if p.conf < 0.45 or getattr(p, "raw_custom", None): p.feature = CUSTOM

# ───────────────────────── Stufe 7: Abfolge ─────────────────────────
def _stage_sequence(ctx):
    ps = ctx.paths
    def change(p, f, why):
        if "tag" in p.votes: return
        p.feature = f; p.conf = max(0.55, min(p.conf, 0.8)); p.votes["sequence"] = {f: 1.0}; p.mod.add(why)
    for a, b, c in zip(ps, ps[1:], ps[2:]):   # kurzes Bruchstück zwischen gleichen Nachbarn
        if b.length < 3 and a.feature == c.feature != b.feature and a.sig == b.sig == c.sig:
            change(b, a.feature, "from_neighbours")
    for group in ctx.chains.values():          # eine Kette mit gleicher Signatur = ein Feature
        by = defaultdict(Counter)
        for p in group: by[p.sig][p.feature] += p.length
        for p in group:
            f = by[p.sig].most_common(1)[0][0]
            if p.feature != f and p.conf < 0.6: change(p, f, "from_chain")
    for group in ctx.layers.values():          # kurze Schnipsel: Mehrheit gleicher Einstellungen
        by = defaultdict(Counter)
        for p in group:
            if p.length >= 8: by[p.sig][p.feature] += p.length
        for p in group:
            if p.length < 8 and p.feature in (SPARSE_INFILL, CUSTOM, THIN_WALL) and by.get(p.sig):
                f = by[p.sig].most_common(1)[0][0]
                if f in (SOLID_INFILL, TOP_SURFACE, BOTTOM_SURFACE): change(p, f, "from_layer")
    for L, group in ctx.layers.items():        # Ausschlussregeln
        seen_surface = False
        for p in sorted(group, key=lambda p: p.id):
            if p.feature == IRONING and not seen_surface: p.mod.add("check_order"); p.conf *= 0.8
            if p.feature in (TOP_SURFACE, SOLID_INFILL, SUPPORT_INTERFACE): seen_surface = True
            if p.feature in (SKIRT, BRIM) and L > 8 and "tag" not in p.votes and p.feature == BRIM:
                p.feature, p.conf = CUSTOM, 0.3

def _modifiers(ctx):
    for p in ctx.paths:
        if p.first: p.mod.add("first_layer")
        if any(abs(m.dz) > 1e-4 for m in p.moves): p.mod.add("z_ramp")
        if p.feature in WALLS:
            if not p.first and p.below < 0.95:
                p.mod.add("overhang_%d" % (25 * max(1, math.ceil((1 - p.below) * 4 - 0.2))))
            if p.closed and p.chain_len <= 2 * math.pi * 6.5: p.mod.add("small_perimeter")
            if p.closed and inside(ctx.footprint.get(p.layer, []), p.probe[0][0], p.probe[0][1], p.chain):
                p.mod.add("hole_or_inner_contour")
            if len(p.moves) > 20 and p.length / len(p.moves) < 1.2:
                t = _turns(p)
                if t and sum(1 for a, b in zip(t, t[1:]) if a * b < 0) / len(t) > 0.55: p.mod.add("fuzzy")

def _turns(p):
    out = []
    for a, b in zip(p.moves, p.moves[1:]):
        ax, ay, bx, by = a.x1 - a.x0, a.y1 - a.y0, b.x1 - b.x0, b.y1 - b.y0
        out.append(math.atan2(ax * by - ay * bx, ax * bx + ay * by))
    return out

def _patterns(ctx):
    groups = defaultdict(list)
    for p in ctx.paths:
        if p.feature in (SPARSE_INFILL, SOLID_INFILL, TOP_SURFACE, BOTTOM_SURFACE, BRIDGE, SUPPORT,
                         SUPPORT_INTERFACE, IRONING):
            groups[(p.layer, p.feature)].append(p)
    for ps in groups.values():
        tot = sum(p.length for p in ps)
        if sum(p.length for p in ps if p.closed) > 0.6 * tot:
            name = "concentric"
        else:
            hist, lens, turns = Counter(), [], []
            for p in ps:
                for m in p.moves:
                    hist[int(math.degrees(math.atan2(m.y1 - m.y0, m.x1 - m.x0)) % 180 / 5 + .5) % 36] += m.L
                    lens.append(m.L)
                turns += [abs(a) for a in _turns(p)]
            peaks = []
            for b, v in hist.most_common():
                if (v + hist[(b - 1) % 36] + hist[(b + 1) % 36]) / tot >= 0.15 and \
                        all(min((b - c) % 36, (c - b) % 36) > 3 for c in peaks):
                    peaks.append(b)
            lens.sort(); turns.sort()
            ml = lens[len(lens) // 2]; mt = math.degrees(turns[len(turns) // 2]) if turns else 0
            share = sum(hist[(c + d) % 36] for c in peaks for d in (-1, 0, 1)) / tot
            if ml < 2.0 and 2 < mt < 35 and share < 0.75: name = "gyroid"
            elif len(peaks) == 3: name = "honeycomb" if ml < 6 and 45 < mt < 75 else "triangles_or_cubic"
            elif len(peaks) == 2: name = "grid_or_crosshatch"
            elif len(peaks) == 1: name = "rectilinear"
            else: name = "irregular"
        for p in ps: p.pattern = name

# ───────────────────────── Stufe 8: lernbares Modell (Random Forest) ─────────────────────────
def features_of(ctx, p):
    fmed = getattr(ctx, "fmed", None)
    if fmed is None:
        fmed = ctx.fmed = wmedian([(q.f, q.length) for q in ctx.paths]) or 1
        ctx.amed = wmedian([(q.accel, q.length) for q in ctx.paths]) or 1
    g = p.votes.get("geometry", {})
    n = len(ctx.layers[p.layer])
    order = [q.id for q in ctx.layers[p.layer]].index(p.id) / max(1, n - 1)
    keys = (OUTER_WALL, INNER_WALL, SPARSE_INFILL, SOLID_INFILL, TOP_SURFACE, BRIDGE, SUPPORT, SUPPORT_INTERFACE)
    return [p.layer, p.layer / ctx.nL, p.f / fmed, p.accel / ctx.amed, p.rel_area, p.w / ctx.base_w, p.fan,
            p.closed, math.log1p(p.length), math.log1p(p.chain_len), max(p.air), min(p.air), max(p.touch),
            min(p.touch), min(p.spacing, 10) / ctx.base_w, getattr(p, "below", 1), getattr(p, "in_below", 1),
            getattr(p, "in_above", 0), order, p.tool, -1 if p.depth is None else p.depth] + [g.get(k, 0) for k in keys]

def _gini(c, n):
    return 1 - sum((v / n) ** 2 for v in c.values())

def _grow(X, y, idx, edges, rng, depth):
    cnt = Counter(y[i] for i in idx)
    if depth == 0 or len(cnt) == 1 or len(idx) < 5:
        return {k: v / len(idx) for k, v in cnt.items()}
    best, n = None, len(idx)
    for j in rng.sample(range(len(edges)), max(2, int(len(edges) ** .5) + 1)):
        bins = defaultdict(Counter)
        for i in idx: bins[X[i][j]][y[i]] += 1
        left, nl = Counter(), 0
        for b in sorted(bins)[:-1]:
            left.update(bins[b]); nl += sum(bins[b].values())
            score = nl * _gini(left, nl) + (n - nl) * _gini(cnt - left, n - nl)
            if best is None or score < best[0]: best = (score, j, b)
    if best is None:
        return {k: v / n for k, v in cnt.items()}
    _, j, b = best
    return [j, b, _grow(X, y, [i for i in idx if X[i][j] <= b], edges, rng, depth - 1),
            _grow(X, y, [i for i in idx if X[i][j] > b], edges, rng, depth - 1)]

def _predict(model, row):
    import bisect
    x = [bisect.bisect_left(e, v) for e, v in zip(model["edges"], row)]
    out = Counter()
    for t in model["trees"]:
        while isinstance(t, list):
            t = t[2] if x[t[0]] <= t[1] else t[3]
        for k, v in t.items(): out[k] += v / len(model["trees"])
    return out

def _stage_model(ctx, model):
    if isinstance(model, str):
        with open(model) as fh: model = json.load(fh)
    for p in ctx.paths:
        for f, v in _predict(model, features_of(ctx, p)).most_common(3):
            if v > 0.1: p.vote("model", f, 4.0 * v)

def train(files, out, trees=30, depth=14, limit=25000, seed=1):
    rows, labels = [], []
    for fn in files:
        r = analyze(fn, use_tags=False)
        if not r.paths: continue
        ctx = Ctx(); layers = defaultdict(list)
        for p in r.paths: layers[p.layer].append(p)
        ctx.__dict__.update(paths=r.paths, layers=layers, nL=len(r.layers),
                            base_w=wmedian([(p.w, p.length) for p in r.paths if p.closed] or [(.45, 1)]))
        for p in r.paths:
            c = Counter()
            for m in p.moves:
                k = norm_tag(m.truth) if m.truth else None
                t = ALIASES.get(k)
                if k in COARSE:           # grobe Tags nicht als Wahrheit lernen: nur verfeinert übernehmen
                    t = p.feature if p.feature in COARSE[k] else None
                if t: c[t] += m.L
            if c: rows.append(features_of(ctx, p)); labels.append(c.most_common(1)[0][0])
    if not rows: raise SystemExit("Keine getaggten Pfade gefunden.")
    rng = random.Random(seed)
    if len(rows) > limit:
        pick = rng.sample(range(len(rows)), limit)
        rows, labels = [rows[i] for i in pick], [labels[i] for i in pick]
    import bisect
    edges = []
    for col in zip(*rows):
        s = sorted(col)
        edges.append(sorted({s[len(s) * q // 32] for q in range(1, 32)}))
    X = [[bisect.bisect_left(e, v) for e, v in zip(edges, row)] for row in rows]
    forest = [_grow(X, labels, [rng.randrange(len(X)) for _ in X], edges, rng, depth) for _ in range(trees)]
    with open(out, "w") as fh: json.dump({"edges": edges, "trees": forest}, fh)
    return len(rows), Counter(labels)

# ───────────────────────── Ergebnis ─────────────────────────
class Segment:
    def __init__(s, **kw): s.__dict__.update(kw)
    def as_dict(s): return dict(s.__dict__)
    def __repr__(s): return f"Segment({s.start}-{s.end} L{s.layer} {s.slot} {s.confidence:.2f})"

class Result:
    def __init__(s, lines, slicer):
        s.lines, s.slicer, s.warnings, s.segments, s.paths, s.layers = lines, slicer, [], [], [], []
        s.nozzle = s.layer_height = None
        s.extrusion_lines = set()

    def _segments(s, names):
        if isinstance(names, str): names = PRESETS[names]
        names = names or {}
        # Slots: gleiches Feature mit anderen Einstellungen -> FEATURE#2, Unbekanntes -> CUSTOM_n
        sigs = defaultdict(Counter)
        for p in s.paths:
            if not p.first: sigs[p.feature][(p.sig[0],) + p.sig[2:]] += p.length
        rank = {f: {k: n for n, (k, _) in enumerate(c.most_common(), 1)} for f, c in sigs.items()}
        custom = {}
        for p in s.paths:
            key = (p.sig[0],) + p.sig[2:]
            if p.feature == CUSTOM:
                ck = getattr(p, "raw_custom", None) or key
                custom.setdefault(ck, len(custom) + 1)
                slot = f"CUSTOM_{custom[ck]}"
            else:
                r = rank.get(p.feature, {}).get(key, 1)
                slot = p.feature if p.first or r == 1 else f"{p.feature}#{r}"
            a, b = p.moves[0].i, p.moves[-1].i
            prev = s.segments[-1] if s.segments else None
            if prev and prev.slot == slot and prev.chain == p.chain:
                prev.end = b; prev.confidence = min(prev.confidence, p.conf)
                prev.modifiers = sorted(set(prev.modifiers) | p.mod); continue
            stage_best = {st: max(v, key=v.get) for st, v in p.votes.items() if v}
            s.segments.append(Segment(
                start=a, end=b, feature=p.feature, slot=slot,
                name=names.get(p.feature, slot), confidence=round(p.conf, 3),
                best_guess=next(iter(p.cands), None), layer=p.layer, z=round(p.z, 3), chain=p.chain,
                speed=round(p.f / 60, 1), width=round(p.w, 3), flow=round(p.area * p.f / 60, 2),
                accel=p.accel, pa=p.pa, fan=round(p.fan, 2), tool=p.tool, pattern=p.pattern,
                modifiers=sorted(p.mod), stages=stage_best, raw_tag=p.tag, length=round(p.length, 2)))

    def line_features(s, attr="feature"):
        """Liste so lang wie die Datei: je Extrusionszeile das Feature, sonst None."""
        out = [None] * len(s.lines)
        for g in s.segments:
            for i in range(g.start, g.end + 1):
                if i in s.extrusion_lines:
                    out[i] = getattr(g, attr)
        return out

    def changes(s, attr="name"):
        """[(Zeilenindex, Feature, Segment)] - Tag VOR diese Zeile setzen.
        Parameterzeilen davor (G1 F.., M204, PA, Lüfter) werden mit eingeschlossen."""
        out, last, floor = [], None, -1
        for g in s.segments:
            val = getattr(g, attr)
            if val != last:
                i = g.start
                while i - 1 > floor and re.match(
                        r"\s*(G[01]\s+F[\d.]+\s*(;.*)?$|M204|M205|M900|M572|M106|M107|SET_)", s.lines[i - 1]):
                    i -= 1
                out.append((i, val, g)); last = val
            floor = g.end
        return out

    def annotated(s, fmt=";TYPE:{}"):
        """Neue Zeilenliste mit Tags. Vorhandene Zeilen bleiben unangetastet."""
        ins = {i: f for i, f, _ in s.changes()}
        out = []
        for i, ln in enumerate(s.lines):
            if i in ins: out.append(fmt.format(ins[i]))
            out.append(ln)
        return out

    def summary(s):
        c = defaultdict(lambda: [0, 0.0, 0.0])
        for g in s.segments:
            e = c[g.slot]; e[0] += 1; e[1] += g.length; e[2] += g.confidence * g.length
        return {k: {"segmente": v[0], "meter": round(v[1] / 1000, 3), "konfidenz": round(v[2] / v[1], 2)}
                for k, v in sorted(c.items(), key=lambda a: -a[1][1])}

# ───────────────────────── Auswertung gegen Slicer-Tags ─────────────────────────
def evaluate(source, model=None):
    """Blind erkennen, dann mit den vorhandenen Tags vergleichen (längengewichtet)."""
    res = analyze(source, use_tags=False, model=model)
    conf, per = Counter(), defaultdict(lambda: [0.0, 0.0])
    ok = tot = 0.0
    for p in res.paths:
        for m in p.moves:
            if not m.truth: continue
            t = norm_tag(m.truth); truth = ALIASES.get(t)
            if not truth: continue
            hit = p.feature == truth or p.feature in COARSE.get(t, ())
            tot += m.L; ok += m.L * hit
            per[truth][0] += m.L * hit; per[truth][1] += m.L
            if not hit: conf[(truth, p.feature)] += m.L
    return {"genauigkeit": ok / tot if tot else None,
            "je_feature": {k: round(a / b, 3) for k, (a, b) in sorted(per.items())},
            "verwechslungen_mm": [(a, b, round(v)) for (a, b), v in conf.most_common(12)],
            "slicer": res.slicer, "warnungen": res.warnings}

def main(argv=None):
    ap = argparse.ArgumentParser(description="G-Code Feature-Erkennung")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze"); a.add_argument("file")
    for o in ("--csv", "--json", "--annotate", "--model"): a.add_argument(o)
    a.add_argument("--blind", action="store_true"); a.add_argument("--names", choices=PRESETS)
    a.add_argument("--diameter", type=float)
    e = sub.add_parser("eval"); e.add_argument("files", nargs="+"); e.add_argument("--model")
    t = sub.add_parser("train"); t.add_argument("out"); t.add_argument("files", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "train":
        n, c = train(args.files, args.out)
        print(f"{n} Pfade gelernt:", dict(c)); return
    if args.cmd == "eval":
        for fn in args.files:
            print(fn); print(json.dumps(evaluate(fn, args.model), indent=2, ensure_ascii=False))
        return
    res = analyze(args.file, use_tags=not args.blind, model=args.model, names=args.names,
                  filament_diameter=args.diameter)
    print("Slicer:", res.slicer, "| Düse ~", res.nozzle, "| Schicht", res.layer_height, "| Schichten", len(res.layers))
    for w in res.warnings: print("Hinweis:", w)
    for k, v in res.summary().items(): print(f"  {k:24s} {v['meter']:9.3f} m  Konfidenz {v['konfidenz']:.2f}")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            cols = ["start", "end", "layer", "z", "slot", "feature", "confidence", "pattern", "modifiers",
                    "speed", "width", "flow", "accel", "pa", "fan", "tool"]
            w = csv.writer(fh); w.writerow(cols)
            for g in res.segments:
                d = g.as_dict(); d["start"] += 1; d["end"] += 1; d["modifiers"] = " ".join(d["modifiers"])
                w.writerow([d[c] for c in cols])
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"slicer": res.slicer, "segments": [g.as_dict() for g in res.segments]}, fh)
    if args.annotate:
        import os
        if os.path.abspath(args.annotate) == os.path.abspath(args.file):
            raise SystemExit("--annotate darf nicht die Originaldatei sein.")
        with open(args.annotate, "w", encoding="utf-8") as fh:
            fh.write("\n".join(res.annotated()))

if __name__ == "__main__":
    main()
