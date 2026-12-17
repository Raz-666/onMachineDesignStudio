#!/usr/bin/env python3
# ============================================================================
# toolchain.py — Toolchain-Vertrag + Ausführungs-Engine (§20/§21/§22), Phase 1+2a
# ============================================================================
# WAS DAS IST (und was NICHT):
#   Experimenteller, offline nutzbarer Vertrag fuer Toolchain-Presets UND
#   eine Ausfuehrungs-Engine mit den Gates aus dem Gesamtbriefing:
#     - §20.1  geordnete Kette: jedes Werkzeug erhaelt die Ausgabe des
#              vorherigen (plan_chain + run_chain)
#     - §20.2  Presets enthalten NIEMALS eine Eingabedatei (erzwungen)
#     - §20.3/§22.4 Job N+1 erst nach validierter Ausgabe von Job N;
#              temporäre Zwischenstände werden erst gelöscht, wenn der
#              Nachfolger sie übernommen hat (Engine setzt genau das um)
#     - §21    Ausgabemodi save/preview/queue für die Gesamtkette
#     - §22.1  Zustände queued/running/success/failed/cancelled; Erfolg
#              heisst: Datei existiert, lesbar, nicht leer, registriert
#
# REGISTRY — ZWEI SICHTEN, EINE WAHRHEIT:
#   TOOL_REGISTRY  : handverifizierte Anker (range/scale/texture) mit
#                    semantischen Parameternamen — Grundlage des
#                    Preset-Vertrags. Alle Bereiche sind GEGEN das LCD-
#                    Menü gesichert (registry_drift() == leer, CI-Test).
#   build_registry(): vollständige Werkzeugliste AUS DEN MENÜ-DATEN
#                    (web/menu_structure.json, exportiert von
#                    menu_json_export.py — Quelle der Wahrheit): 8 Mods-
#                    Werkzeuge mit ihren LCD-Wertebereichen. Ändert jemand
#                    das Menü, schlägt der Drift-Test an.
#
# PROVENIENZ (Code, nicht Doku):
#   range   — tools/r2_postproc.py:1937 make_range(src, start, end, floor,
#             top, brim, first_h, floor_shape, floor_fill, top_shape,
#             top_fill, floor_hole, top_hole, ...)
#   scale   — menus/lcd_menues.cfg:3883 ff. (X/Y 25..300 %, Top 0..300 %)
#   texture — macros/17_generator.cfg:1178-1180 (27 Muster-Codes),
#             Richtung: lcd_menues.cfg:3458 (LCD-Index 1 = OUT, 0 = IN),
#             Engine-Default 'OUT' (r2_postproc.py:28286)
#   Menü    — web/menu_structure.json, Baum __main __preprint __mods mit
#             input_min/input_max/input_step und SAVE_VARIABLE-Namen
#
# GRENZEN (bewusst, Phase 2a):
#   - run_chain arbeitet mit EINSETZBAREN Schritt-Funktionen (step_runner);
#     die ANBINDUNG der echten System-Werkzeuge (Watcher/_spawn_job/Makros)
#     ist Phase 2b — hier wird NICHTS am Produkt r2_postproc.py geändert
#   - Multi-Output-Werkzeuge (Cake PART=BOTH -> U+L) bleiben in Ketten
#     abgelehnt (outputs != 1), bis die Verzweigungssemantik geklärt ist
#   - Ausgabe-Namenskonvention Vnn_<stem>.gcode im Ordner Toolchain/ ist
#     SEIT R259 (Phase 2b/2) Systemverhalten: der Watcher hebt die Nummer
#     mit _next_gen_version an (plan_chain, first_version) — kein zweiter
#     Lauf kollidiert mit der Endausgabe des ersten.
# ============================================================================

import argparse
import json
import os
import re
import sys
import time

SCHEMA = 'r2-toolchain/1'
PLAN_SCHEMA = 'r2-toolchain-plan/1'
RUN_SCHEMA = 'r2-toolchain-run/1'
MAX_STEPS = 16
MAX_PARAMS_PER_STEP = 32
MAX_DESCRIPTION = 200
OUTPUT_MODES = ('save', 'preview', 'queue')   # §21
JOB_STATES = ('queued', 'running', 'success', 'failed', 'cancelled')  # §22.1

# §20.2 — Presets enthalten keine Eingabedatei. Diese Schluessel (in jeder
# Ebene: Preset, Step, Params) werden kategorisch abgelehnt.
_FORBIDDEN_KEYS = re.compile(
    r'^(input|infile|in_file|file|source|src|path|filename|gcode_file)$', re.I)

# R260: Preset-Namen duerfen Umlaute tragen (Anzeige/RESPOND) — der
# Datei-Tag transliteriert sie (ae/oe/ue). Bewusst NUR diese sieben
# Zeichen, kein freies Unicode (Pfad-/Display-Sicherheit).
_PRESET_NAME_RE = re.compile(
    r'^[A-Za-z0-9ÄÖÜäöüß][A-Za-z0-9ÄÖÜäöüß _().+-]{0,63}$')
# R260: Ketten-Eingabe darf aus Unterordnern kommen (Range/V02_x.gcode) —
# §20.2 erweitert auf RELATIVE Pfade: kein fuehrendes '/', kein '..'
# (Segmente muessen alphanumerisch anfangen — Kletterei ist bauartlich
# unmoeglich), keine Laufwerks-/URL-Reste. Umlaut-Dateinamen sind legal
# (der Stem wird fuer die AUSGABE ohnehin transliteriert+sanitiert).
_INPUT_NAME_RE = re.compile(
    r'^(?:[A-Za-z0-9ÄÖÜäöüß][A-Za-z0-9ÄÖÜäöüß _().+-]*/)*'
    r'[A-Za-z0-9ÄÖÜäöüß][A-Za-z0-9ÄÖÜäöüß _().+-]*\.gcode$')

# R260: deutsche Umschrift VOR dem ASCII-Sanitize — generierte Namen bleiben
# auf jedem LCD und jeder SD-Karte lesbar: "Größer Rahmen" -> Groesser_Rahmen
# statt Gr_er_Rahmen. Zwillings-Map in r2_postproc._translit_name (Drift-
# Wächter in test_toolchain_steps).
_TRANSLIT = {
    'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'ß': 'ss',
    'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue',
}


def _translit(text):
    return ''.join(_TRANSLIT.get(ch, ch) for ch in str(text))


def _sanitize_stem(name, dflt='MODEL'):
    """R260: Pendant zum Engine-_gen_stem (Transliteration + ASCII)."""
    st = re.sub(r'[^A-Za-z0-9._-]+', '_', _translit(name)).strip('_')
    return st or dflt


def _chain_tag(preset, limit=24):
    """R260: Preset-Name als Wortkette (CamelCase) fuer die ENDAUSGABE.

    "Scale up + twist" -> "ScaleUpTwist". Abgeschnitten wird an einer
    Wortgrenze (limit-Zeichen); gibt es kein Wort, bleibt der Tag aus.
    """
    words = re.findall(r'[A-Za-z0-9]+',
                       _translit(preset.get('name') or ''))
    parts, used = [], 0
    for word in words:
        word = word[0].upper() + word[1:]
        if parts and used + len(word) > limit:
            break
        parts.append(word)
        used += len(word)
    return ''.join(parts)[:limit]

# macros/17_generator.cfg:1179 — die 27 Muster-Codes (Reihenfolge dort).
# The chain uses exactly the patterns supported by the active texture engine.
from r2_texture import PATTERN_NAMES as TEXTURE_PATTERNS

# ---------------------------------------------------------------------------
# Menü-Zuordnung: LCD-Gruppe (letztes Segment der Menü-ID) -> Werkzeugname.
# Quelle: web/menu_structure.json, Baum __main __preprint __mods
# (Gruppen: __poff __tex __rng __scale __twist __mirror __cake __plot).
# cake: PART=BOTH erzeugt ZWEI Dateien (H3) -> outputs=2, in Ketten gesperrt.
# ---------------------------------------------------------------------------
MENU_TOOL_MAP = {
    '__rng':    {'name': 'range',   'title': 'Range — Schichtfenster (make_range:1937)'},
    '__tex':    {'name': 'texture', 'title': 'Texture — Muster auf Außenwand (17_generator:1178)'},
    '__scale':  {'name': 'scale',   'title': 'Scale — X/Y/Taper (lcd_menues:3883)'},
    '__cake':   {'name': 'cake',    'title': 'Cake — Schnitt (PART=BOTH: 2 Dateien, H3)',
                 'outputs': 2},
    '__twist':  {'name': 'twist',   'title': 'Twist — Verdrillen (lcd-Menü __twist)'},
    '__mirror': {'name': 'mirror',  'title': 'Mirror — Achse spiegeln (lcd-Menü __mirror)'},
    '__blocks': {'name':'blocks','title':'Blocks - supported voxel print'},
    '__mold': {'name':'mold','title':'Mold'},
    '__poff':   {'name': 'offset',  'title': 'Offset — XY/Z-Versetzen (lcd-Menü __poff; '
                                             'Parameter laufen nicht über SAVE_VARIABLE)'},
    '__plot':   {'name': 'plot',    'title': 'Plot — Plotter-Overrides (lcd-Menü __plot)'},
}

# Anreicherungen für die MENÜ-Registry (Pflicht/Regeln; die Menü-Daten
# kennen keine Pflichtfelder — das ist Engine-Wissen):
_MENU_ENRICHMENTS = {
    'range': {
        'required': ('range_start', 'range_end'),
        'rules': [{'a': 'range_start', 'b': 'range_end', 'op': 'le'}],
    },
    'scale': {'required': ('scale_x', 'scale_y'), 'rules': []},
    'texture': {'required': ('texture_scale', 'texture_zsize', 'texture_amp'),
                'rules': []},
}

# Alias-Brücke Anker-Registry <-> Menü-Variable (für den Drift-Wächter).
_ANCHOR_MENU_ALIASES = {
    'range': {'start': 'range_start', 'end': 'range_end',
              'floor': 'range_floor', 'top': 'range_top',
              'brim': 'range_brim', 'floor_hole': 'range_floor_hole',
              'top_hole': 'range_top_hole'},
    'scale': {'x': 'scale_x', 'y': 'scale_y',
              'top_x': 'scale_top_x', 'top_y': 'scale_top_y',
              'mid_x': 'scale_xy_mid_x', 'mid_y': 'scale_xy_mid_y',
              'mid_pos': 'scale_xy_mid_pos',
              'mid_curve': 'scale_xy_mid_curve'},
    'texture': {'scale_mm': 'texture_scale', 'zsize_mm': 'texture_zsize',
                'depth_mm': 'texture_amp', 'delta_mm': 'texture_delta',
                'seed': 'texture_seed'},
    'twist': {'deg': 'twist_deg'},
    'mirror': {},   # Achse ist Enum (x/y) vs. LCD-Index 0/1: keine
                    # Bereichs-Alteste vergleichbar; Zuordnung im Adapter
}

# ---------------------------------------------------------------------------
# Anker-Registry (Preset-Vertrag). Alle Bereiche GEGEN das LCD-Menü
# gesichert (registry_drift — CI-Test). range_start/-end Maximum ist im
# Menü dynamisch (total_layers-abhängig) -> statischer Fallback 9999.
# ---------------------------------------------------------------------------
TOOL_REGISTRY = {
    'range': {
        'title': 'Range — Schichtfenster (make_range:1937)',
        'outputs': 1,
        'params': {
            # R286: Range-Start ab Schicht 1 erlaubt (war min=2, machte
            # start=1 zu einem Schema-Verstoß - die Engine clampft nicht).
            'start': {'type': 'int', 'min': 1, 'max': 999999, 'required': True,
                      'note': 'Menü-Maximum; Dateianzahl wird beim Generieren ermittelt'},
            'end': {'type': 'int', 'min': 1, 'max': 999999, 'required': True,
                    'note': 'Menü-Maximum; Dateianzahl wird beim Generieren ermittelt'},
            'floor': {'type': 'int', 'min': 0, 'max': 999999,
                      'required': False, 'default': 0},
            'top': {'type': 'int', 'min': 0, 'max': 999999,
                    'required': False, 'default': 0},
            'brim': {'type': 'int', 'min': 0, 'max': 10,
                     'required': False, 'default': 0},
            'floor_hole': {'type': 'number', 'min': 0.0, 'max': 80.0,
                           'required': False, 'default': 0.0},
            'top_hole': {'type': 'number', 'min': 0.0, 'max': 80.0,
                         'required': False, 'default': 0.0},
        },
        'rules': [{'a': 'start', 'b': 'end', 'op': 'le'}],
    },
    'scale': {
        'title': 'Scale — X/Y/Taper (menus/lcd_menues.cfg:3883 ff.)',
        'outputs': 1,
        'params': {
            'x': {'type': 'int', 'min': 25, 'max': 300, 'required': True},
            'y': {'type': 'int', 'min': 25, 'max': 300, 'required': True},
            'top_x': {'type': 'int', 'min': 0, 'max': 300,
                      'required': False, 'default': 0},
            'top_y': {'type': 'int', 'min': 0, 'max': 300,
                      'required': False, 'default': 0},
            # R285: MIDDLE control point - the factors at mid_pos % of
            # the Z span; 0 = off per axis (no middle -> byte-identical
            # to the classic taper).
            'mid_x': {'type': 'int', 'min': 0, 'max': 300,
                      'required': False, 'default': 0},
            'mid_y': {'type': 'int', 'min': 0, 'max': 300,
                      'required': False, 'default': 0},
            'mid_pos': {'type': 'int', 'min': 0, 'max': 100,
                        'required': False, 'default': 50},
            'mid_curve': {'type': 'enum', 'values': ('bezier', 'linear'),
                          'required': False, 'default': 'bezier'},
        },
        'rules': [],
    },
    'texture': {
        'title': 'Texture — Muster auf Außenwand (17_generator.cfg:1178 ff.)',
        'outputs': 1,
        'params': {
            'pattern': {'type': 'enum', 'values': TEXTURE_PATTERNS,
                        'required': True},
            'scale_mm': {'type': 'number', 'min': 3.0, 'max': 80.0,
                         'required': True},
            'zsize_mm': {'type': 'number', 'min': 0.5, 'max': 200.0,
                         'required': True},
            'depth_mm': {'type': 'number', 'min': 0.05, 'max': 4.0,
                         'required': True},   # R266: >1.0 = DEEP RELIEF
            # 26.37 DISPLACE: Delta-Tiefe (0 = aus; >0 = Displacement-Modus,
            # Flow-Konvention: E reitet die verschobene Sehnenlaenge)
            'delta_mm': {'type': 'number', 'min': 0.0, 'max': 25.0,
                         'required': False, 'default': 0.0},
            # lcd_menues.cfg:3458: LCD-Index 1 = OUT, 0 = IN;
            # Engine-Default 'OUT' (r2_postproc.py:28286).
            'direction': {'type': 'enum', 'values': ('IN', 'OUT'),
                          'required': False, 'default': 'OUT'},
            'seed': {'type': 'int', 'min': 0, 'max': 999,
                     'required': False, 'default': 1},
            'mode': {'type': 'enum', 'values': ('AUTO', 'FUZZY', 'BUMPS', 'DISPLACE'), 'required': False, 'default': 'AUTO'},
            'fuzzy_thick': {'type': 'number', 'min': 0.05, 'max': 1.5, 'required': False, 'default': 0.3},
            'fuzzy_density': {'type': 'number', 'min': 10, 'max': 100, 'required': False, 'default': 100},
            'tilt': {'type': 'enum', 'values': ('OFF', 'ON'), 'required': False, 'default': 'OFF'},
            'blur': {'type': 'number', 'min': 0, 'max': 2, 'required': False, 'default': 0},
            'top_surface': {'type': 'int', 'min': 0, 'max': 1, 'required': False, 'default': 0},
            'map_mode': {'type': 'enum', 'values': ('TILE', 'ONCE'), 'required': False, 'default': 'TILE'},
            'map_pos': {'type': 'enum', 'values': ('TOP', 'CENTER', 'BOTTOM'), 'required': False, 'default': 'CENTER'},
            'preset_tag': {'type': 'tag', 'required': False},
        },
        'rules': [],
    },
    'twist': {
        'title': 'Twist — um Z verdrillen (apply_twist:24186; LCD -720..720)',
        'outputs': 1,
        'params': {
            'deg': {'type': 'number', 'min': -720.0, 'max': 720.0,
                    'required': True},
        },
        'rules': [],
    },
    'mirror': {
        'title': 'Mirror — Achse spiegeln (apply_mirror:24442; '
                 'LCD-Index 0 = X, 1 = Y, lcd_menues.cfg:3981)',
        'outputs': 1,
        'params': {
            'axis': {'type': 'enum', 'values': ('x', 'y'), 'required': True},
        },
        'rules': [],
    },
    # R270 (J2): casting mold around the current file. The LCD-UI is the
    # GENERATOR menu (__main __preprint __mods __mold), not __mods - the anchor
    # registry is the contract (no menu mirror, like the enums below it
    # the ranges are engine law: make_mold clamps + refuses).
    'mold': {
        'title': 'Mold — Gießform um die Datei (make_mold R270/J2; '
                 'LCD-UI im Generator-Menü __preprint __mods __mold)',
        'outputs': 1,
        'params': {
            'wall': {'type': 'int', 'min': 3, 'max': 15,
                     'required': False, 'default': 5},
            'gap': {'type': 'number', 'min': 0.05, 'max': 0.30,
                    'required': False, 'default': 0.15},
            'pour': {'type': 'int', 'min': 5, 'max': 15,
                     'required': False, 'default': 8},
            'funnel': {'type': 'enum', 'values': ('NONE', 'CONICAL'),
                       'required': False, 'default': 'CONICAL'},
            'vent': {'type': 'number', 'min': 1.5, 'max': 4.0,
                     'required': False, 'default': 2.5},
            'pin': {'type': 'int', 'min': 3, 'max': 8,
                    'required': False, 'default': 3},
            'draft': {'type': 'number', 'min': 0.0, 'max': 3.0,
                      'required': False, 'default': 0.0},
            # R272: surface mode - chain-friendly (no output-count
            # change): STANDARD/FINE (ironing + 20mm/s)/FUZZY (matte)
            'surface': {'type': 'enum', 'values': ('STANDARD', 'FINE',
                                                   'FUZZY'),
                        'required': False, 'default': 'STANDARD'},
            # BOTH (2 Dateien) hat in Ketten keine Semantik (die Cake-
            # Regel) - der Enum lehnt es schon bei der Preset-Validierung
            # ab, der Adapter zur Laufzeit gleich mit
            'part': {'type': 'enum', 'values': ('TOP', 'BOTTOM', 'BOTH'),
                     'required': False, 'default': 'TOP'},
            'plane': {'type': 'enum', 'values': ('AUTO', 'MID', 'OFF'),
                      'required': False, 'default': 'AUTO'},
            'layout': {'type': 'enum', 'values': ('AUTO', 'VSPLIT', 'FLAT'),
                       'required': False, 'default': 'AUTO'},
            'zoff': {'type': 'number', 'min': -50.0, 'max': 250.0,
                     'required': False, 'default': 0.0},
            # R271: sector stage - in Ketten immer 0 gepinnt (die Regel
            # unten): 3/4-part schreibt MEHRERE Dateien (Stueck-Set) und
            # wird im LCD-Menue gebaut, nicht in der Kette. Typisiert +
            # sichtbar bleibt der Parameter, damit Presets eine klare
            # Meldung statt "unbekannt" kriegen.
            'sectors': {'type': 'int', 'min': 0, 'max': 2,
                        'required': False, 'default': 0,
                        'note': 'Mehrteilige Ausgabe wird verzweigt weiterverarbeitet'},
        },
        'rules': [],
    },

    # R273 (J2 bite 2): parametric BLANK mold - no input file needed
    # (the blank IS the source; the chain input is ignored). 16 params
    # = the cap: the rest (gap, pour, funnel, vent, pin, draft, zoff,
    # pocket dims) stays on the engine defaults - the LCD menu carries
    # the full set. part=BOTH (2 Dateien) und Sektoren (Stueck-Set)
    # bleiben wie beim mold in Ketten gesperrt.
    'mold_blank': {
        'title': 'Blank-Mold — parametrischer Grundkoerper (make_mold_'
                 'blank R273/J2; LCD-UI im Generator-Menue __preprint __mods __mold '
                 '__blank)',
        'outputs': 1,
        'params': {
            'shape': {'type': 'enum',
                      'values': ('MEDALLION', 'PLAQUE', 'BAR'),
                      'required': False, 'default': 'MEDALLION'},
            'dia': {'type': 'int', 'min': 15, 'max': 100,
                    'required': False, 'default': 40},
            'thick': {'type': 'number', 'min': 4.0, 'max': 25.0,
                      'required': False, 'default': 8.0},
            'width': {'type': 'int', 'min': 20, 'max': 150,
                      'required': False, 'default': 60},
            'height': {'type': 'int', 'min': 20, 'max': 150,
                       'required': False, 'default': 40},
            'corner': {'type': 'number', 'min': 0.0, 'max': 12.0,
                       'required': False, 'default': 4.0},
            'length': {'type': 'int', 'min': 30, 'max': 180,
                       'required': False, 'default': 90},
            'bar_w': {'type': 'int', 'min': 15, 'max': 90,
                      'required': False, 'default': 40},
            'bar_h': {'type': 'int', 'min': 10, 'max': 60,
                      'required': False, 'default': 25},
            'taper': {'type': 'number', 'min': 0.5, 'max': 1.0,
                      'required': False, 'default': 0.85},
            # relief seat depth in the cast top face (0 = plain blank);
            # the pocket DIMS default per shape (dia-10 / w-12 / h-12)
            'pocket_t': {'type': 'number', 'min': 0.0, 'max': 10.0,
                         'required': False, 'default': 2.0},
            'wall': {'type': 'int', 'min': 3, 'max': 15,
                     'required': False, 'default': 5},
            'surface': {'type': 'enum', 'values': ('STANDARD', 'FINE',
                                                   'FUZZY'),
                        'required': False, 'default': 'STANDARD'},
            'part': {'type': 'enum', 'values': ('TOP', 'BOTTOM', 'BOTH'),
                     'required': False, 'default': 'TOP'},
            'plane': {'type': 'enum', 'values': ('AUTO', 'MID', 'OFF'),
                      'required': False, 'default': 'OFF'},
            'sectors': {'type': 'int', 'min': 0, 'max': 2,
                        'required': False, 'default': 0,
                        'note': 'Mehrteilige Ausgabe wird verzweigt weiterverarbeitet'},
        },
        'rules': [],
    },
}

# U46: every actual pre-print transformation has an executable adapter.
TOOL_REGISTRY.update({
    'filefix': {'title':'File fix on previous output', 'outputs':1, 'params':{
        'what':{'type':'enum','values':('RETRACT','VOL','FLOWCAP','TRAVEL','TRAVELACC','SEGMENTS','QUALITY','SPEED'),'default':'RETRACT'},
        'cap':{'type':'number','min':.5,'max':50,'default':12},
        'speed':{'type':'number','min':0,'max':300,'default':0},
        'accel':{'type':'int','min':0,'max':100000,'default':8000}},'rules':[]},
    'blocks': {'title':'Blocks - supported occupancy print', 'outputs':1,
        'params':{a:{'type':'number','min':1,'max':8,'default':3} for a in ('x','y','z')},'rules':[]},
    'cake': {'title':'Cut & Split - upper, lower, or both','outputs':1,'params':{
        'pitch':{'type':'number','min':-90,'max':90,'default':0},
        'roll':{'type':'number','min':-90,'max':90,'default':0},
        'zoff':{'type':'number','min':-50,'max':250,'default':5},
        'part':{'type':'enum','values':('UPPER','LOWER','BOTH'),'default':'UPPER'},
        'reorient':{'type':'int','min':0,'max':1,'default':1}},'rules':[]},
    'plot': {'title':'Plot - frozen start overrides, pen files only','outputs':1,'params':{
        'speed':{'type':'int','min':10,'max':400,'default':100},
        'x':{'type':'number','min':-10,'max':10,'default':0},
        'y':{'type':'number','min':-10,'max':10,'default':0},
        'z':{'type':'number','min':-1,'max':1,'default':0}},'rules':[]}})


# ---------------------------------------------------------------------------
# Menü-Daten laden und Registry ableiten
# ---------------------------------------------------------------------------

# Range openings belong to each saved chain step, independently for floor/top.
for _side in ('floor','top'):
    TOOL_REGISTRY['range']['params'][_side+'_hole_kind']={'type':'enum','values':('OFF','ROUND','POLYGON','COIN'),'required':False,'default':'ROUND'}
    TOOL_REGISTRY['range']['params'][_side+'_hole_sides']={'type':'int','min':3,'max':64,'required':False,'default':6}
    TOOL_REGISTRY['range']['params'][_side+'_shape']={'type':'int','min':0,'max':1,'required':False,'default':0}
    TOOL_REGISTRY['range']['params'][_side+'_fill']={'type':'int','min':0,'max':1,'required':False,'default':1 if _side=='top' else 0}

# Additional Scale profile points are carried through presets and LCD chains.
for _i in (2,3,4):
    _prefix='p%d_'%_i
    TOOL_REGISTRY['scale']['params'].update({
        _prefix+'on': {'type':'int','min':0,'max':1,'required':False,'default':0},
        _prefix+'x': {'type':'int','min':25,'max':300,'required':False,'default':100},
        _prefix+'y': {'type':'int','min':25,'max':300,'required':False,'default':100},
        _prefix+'pos': {'type':'int','min':1,'max':99,'required':False,'default':{2:25,3:50,4:75}[_i]},
        _prefix+'curve': {'type':'enum','values':('linear','bezier'),'required':False,'default':'bezier'},
    })
TOOL_REGISTRY['scale']['params']['top_curve']={'type':'enum','values':('linear','bezier'),'required':False,'default':'linear'}


def load_menu_data(path=None):
    """Laedt den Menü-Export (web/menu_structure.json — Quelle der Wahrheit,
    exportiert von tools/menu_json_export.py)."""
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), 'web', 'menu_structure.json')
    with open(path, 'r', encoding='utf-8') as handle:
        return json.load(handle)


def _walk(node):
    yield node
    for child in node.get('children') or []:
        yield from _walk(child)


def _find_node(root, node_id):
    for node in _walk(root):
        if node.get('id') == node_id:
            return node
    return None


def _save_variable(gcode_lines):
    for line in gcode_lines or []:
        match = re.search(r'SAVE_VARIABLE VARIABLE=([A-Za-z0-9_]+)', line)
        if match:
            return match.group(1)
    return None


def _static_number(value):
    """LCD-Werte sind Strings; Jinja-Ausdrücke sind dynamisch -> None."""
    if not isinstance(value, str) or '{' in value or '}' in value:
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return int(number) if number == int(number) else number


def _param_spec(node):
    step = _static_number(node.get('input_step'))
    lo = _static_number(node.get('input_min'))
    hi = _static_number(node.get('input_max'))
    kind = 'int' if isinstance(step, int) else 'number'
    spec = {'type': kind, 'required': False}
    if lo is not None:
        spec['min'] = lo
    if hi is not None:
        spec['max'] = hi
    if step is not None:
        spec['step'] = step
    if lo is None or hi is None:
        spec['note'] = 'Menü-Grenze dynamisch (Jinja) — Bereichsprüfung ausgesetzt'
    return spec


def build_registry(menu_data):
    """Vollständige Werkzeug-Registry aus den MENÜ-DATEN (8 Mods-Werkzeuge).

    Parameternamen sind die SAVE_VARIABLE-Namen des LCD. Pflichtfelder und
    Querschnittsregeln kommen aus _MENU_ENRICHMENTS (Engine-Wissen, im
    Quelltext mit Fundstelle). Das texture-Muster ist kein LCD-Input
    (Auswahl läuft über Presets) und wird als Enum ergänzt.
    """
    mods = _find_node(menu_data['tree'], '__main __preprint __mods')
    if mods is None:
        raise ValueError('Menübaum kennt __main __preprint __mods nicht')
    registry = {}
    for group in mods.get('children') or []:
        group_id = group.get('id', '').split()[-1]
        meta = MENU_TOOL_MAP.get(group_id)
        if meta is None or meta['name']=='offset':
            continue
        params = {}
        for child in group.get('children') or []:
            if child.get('type') != 'input':
                continue
            var = _save_variable(child.get('gcode'))
            if var is None:
                continue          # z. B. __rng __stop: kein Zustandsparameter
            params[var] = _param_spec(child)
        enrich = _MENU_ENRICHMENTS.get(meta['name'], {})
        for name in enrich.get('required', ()):
            if name in params:
                params[name]['required'] = True
        if meta['name'] == 'texture':
            params['pattern'] = {'type': 'enum', 'values': TEXTURE_PATTERNS,
                                 'required': True,
                                 'note': 'kein LCD-Input — Preset-Auswahl '
                                         '(17_generator.cfg:1179)'}
        if meta['name'] in ('mold','blocks','cake','plot'):
            registry[meta['name']] = dict(TOOL_REGISTRY[meta['name']])
            continue
        registry[meta['name']] = {
            'title': meta['title'],
            'outputs': meta.get('outputs', 1),
            'params': params,
            'rules': list(enrich.get('rules', [])),
        }
    # File fixes live in Pre-Print > Fixes, not in the modifier subgroup.
    if _find_node(menu_data['tree'], '__main __preprint __fixes __chain') is not None:
        registry['filefix'] = dict(TOOL_REGISTRY['filefix'])
    return registry


def registry_drift(registry=None, menu_data=None):
    """Wächter gegen stille Menü-Änderungen: vergleicht die Anker-Registry
    mit den Menü-Daten (Aliase siehe _ANCHOR_MENU_ALIASES). Leer == konsistent.
    Nur GEMEINSAME Parameter werden verglichen; dynamische Menü-Grenzen
    werden übersprungen (aber gemeldet, wenn der Anker eine statische
    Grenze behauptet, wo das Menü dynamisch ist)."""
    if registry is None:
        registry = TOOL_REGISTRY
    if menu_data is None:
        menu_data = load_menu_data()
    menu_registry = build_registry(menu_data)
    drift = []
    for tool, aliases in _ANCHOR_MENU_ALIASES.items():
        if tool not in menu_registry:
            drift.append('Werkzeug %r fehlt in den Menüdaten' % tool)
            continue
        menu_params = menu_registry[tool]['params']
        for anchor_name, menu_name in aliases.items():
            anchor_spec = registry[tool]['params'].get(anchor_name)
            menu_spec = menu_params.get(menu_name)
            if anchor_spec is None or menu_spec is None:
                drift.append('%s: Parameter %r/%r fehlt auf einer Seite'
                             % (tool, anchor_name, menu_name))
                continue
            for bound in ('min', 'max'):
                a_val = anchor_spec.get(bound)
                m_val = menu_spec.get(bound)
                if bound in menu_spec and 'note' in menu_spec:
                    continue          # dynamische Menü-Grenze: nicht vergleichbar
                # The chain's zero is the disabled sentinel; the LCD row is
                # visible only in DISPLACE mode and starts at 0.5 mm.
                if (tool, anchor_name, bound, a_val, m_val) == ('texture', 'delta_mm', 'min', 0.0, 0.5):
                    continue
                if a_val is not None and m_val is not None and a_val != m_val:
                    drift.append('%s.%s: Anker-%s=%r != Menü-%s=%r'
                                 % (tool, anchor_name, bound, a_val,
                                    bound, m_val))
    return drift


# ---------------------------------------------------------------------------
# Preset-Vertrag (Phase 1)
# ---------------------------------------------------------------------------

def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _type_ok(value, spec):
    kind = spec['type']
    if kind == 'int':
        return _is_int(value)
    if kind == 'number':
        return _is_number(value)
    if kind == 'enum':
        return isinstance(value, str) and value in spec['values']
    if kind == 'tag':
        return isinstance(value, str) and bool(re.fullmatch(r'[A-Za-z0-9]{1,48}', value))
    return False


def _check_forbidden(mapping, where, errors):
    for key in mapping:
        if _FORBIDDEN_KEYS.match(str(key)):
            errors.append(
                '%s: Schluessel "%s" ist verboten — Presets enthalten keine '
                'Eingabedatei (Gesamtbriefing §20.2)' % (where, key))


def _validate_params(tool, params, where, errors, registry):
    if not isinstance(params, dict):
        errors.append('%s: "params" muss ein Objekt sein' % where)
        return
    _check_forbidden(params, where + '.params', errors)
    spec = registry[tool]['params']
    if len(params) > MAX_PARAMS_PER_STEP:
        errors.append('%s: zu viele Parameter (%d > %d)'
                      % (where, len(params), MAX_PARAMS_PER_STEP))
    for name, value in params.items():
        if name not in spec:
            errors.append('%s: Werkzeug "%s" kennt Parameter "%s" nicht '
                          '(erlaubt: %s)'
                          % (where, tool, name, ', '.join(sorted(spec))))
            continue
        pspec = spec[name]
        if not _type_ok(value, pspec):
            errors.append('%s: Parameter "%s" hat falschen Typ (%s erwartet)'
                          % (where, name, pspec['type']))
            continue
        if 'min' in pspec and value < pspec['min']:
            errors.append('%s: Parameter "%s" = %r unter Minimum %r'
                          % (where, name, value, pspec['min']))
        if 'max' in pspec and value > pspec['max']:
            errors.append('%s: Parameter "%s" = %r ueber Maximum %r'
                          % (where, name, value, pspec['max']))
    for name, pspec in spec.items():
        if pspec.get('required') and name not in params:
            errors.append('%s: Pflichtparameter "%s" fehlt (Werkzeug "%s")'
                          % (where, name, tool))
    delta = params.get('delta_mm') if tool == 'texture' else None
    if _is_number(delta) and 0 < delta < 0.5:
        errors.append('%s: texture delta_mm must be 0 (off) or at least 0.5 mm' % where)
    for rule in registry[tool].get('rules', ()):
        a = params.get(rule['a'])
        b = params.get(rule['b']) if 'b' in rule else None
        if rule['op'] == 'is':
            # fester Wert (kein zweiter Parameter) - R271: mold-sectors
            # ist in Ketten auf 0 gepinnt (Mehr-Datei-Ausgaben sind die
            # Cake-Regel), der Parameter bleibt sichtbar + typisiert
            if a is not None and a != rule.get('value'):
                errors.append('%s: "%s" muss %s sein (%s)'
                              % (where, rule['a'], rule.get('value'),
                                 rule.get('msg', 'Kettenregel')))
            continue
        if _is_number(a) and _is_number(b):
            if rule['op'] == 'le' and not a <= b:
                errors.append('%s: "%s" (%r) muss <= "%s" (%r) sein'
                              % (where, rule['a'], a, rule['b'], b))


def effective_outputs(tool, params, registry=None):
    """Wirkliche Ausgabemenge eines Kettenschritts.

    Cake/Mold erzeugen je nach Parametern ein oder mehrere Ergebnisse.
    Mehrteilige Schritte werden vom Queue-Runner verzweigt, die nachfolgenden
    Schritte auf jeden Zweig einzeln angewendet. Der Wert ist ein Erkennungs-
    merkmal, keine exakte Anzahl der Sektor-Dateien."""
    reg = (registry or TOOL_REGISTRY).get(tool, {})
    n = reg.get('outputs', 1)
    if tool in ('cake', 'mold', 'mold_blank'):
        p = params or {}
        part = str(p.get('part', '') or '').strip().upper()
        try:
            sec = int(float(p.get('sectors', 0) or 0))
        except (TypeError, ValueError):
            sec = 0
        if sec <= 0 and (part == '' or part in ('UPPER', 'LOWER', 'TOP', 'BOTTOM')):
            return 1
        return max(n, 2)
    return n


def validate_preset(preset, registry=None):
    """Prueft ein Toolchain-Preset gegen den Vertrag.

    Rueckgabe: (ok_bool, errors_liste) — Fehler sind Klartext mit
    Schritt-Bezug, niemals eine Ausnahme. Keine Datei wird angefasst.
    """
    if registry is None:
        registry = TOOL_REGISTRY
    errors = []
    if not isinstance(preset, dict):
        return False, ['Preset muss ein JSON-Objekt sein']
    _check_forbidden(preset, 'preset', errors)

    allowed_top = {'schema', 'name', 'description', 'steps'}
    for key in preset:
        if key not in allowed_top:
            errors.append('preset: unbekannter Schluessel "%s" (erlaubt: %s)'
                          % (key, ', '.join(sorted(allowed_top))))

    if preset.get('schema') != SCHEMA:
        errors.append('preset: "schema" muss "%s" sein' % SCHEMA)
    name = preset.get('name')
    if not isinstance(name, str) or not _PRESET_NAME_RE.match(name):
        errors.append('preset: "name" fehlt oder ist ungueltig '
                      '(1-64 Zeichen, kein Pfadtrenner)')
    description = preset.get('description')
    if description is not None:
        if not isinstance(description, str):
            errors.append('preset: "description" muss ein String sein')
        elif len(description) > MAX_DESCRIPTION:
            errors.append('preset: "description" zu lang (%d > %d)'
                          % (len(description), MAX_DESCRIPTION))

    steps = preset.get('steps')
    if not isinstance(steps, list) or not steps:
        errors.append('preset: "steps" fehlt oder ist leer')
        return False, errors
    if len(steps) > MAX_STEPS:
        errors.append('preset: %d Schritte uebersteigen das Maximum %d'
                      % (len(steps), MAX_STEPS))

    for idx, step in enumerate(steps, start=1):
        where = 'Schritt %d' % idx
        if not isinstance(step, dict):
            errors.append('%s: muss ein Objekt sein' % where)
            continue
        _check_forbidden(step, where, errors)
        for key in step:
            if key not in ('tool', 'params'):
                errors.append('%s: unbekannter Schluessel "%s"' % (where, key))
        tool = step.get('tool')
        if tool not in registry:
            errors.append('%s: unbekanntes Werkzeug %r (registriert: %s)'
                          % (where, tool, ', '.join(sorted(registry))))
            continue
        _eff_out = effective_outputs(tool, step.get('params') or {}, registry)
        if _eff_out != 1 and tool not in ('cake', 'mold', 'mold_blank'):
            if tool in ('mold', 'mold_blank'):
                errors.append('%s: %s erzeugt mit diesen Einstellungen %d '
                              'Dateien - eine lineare Kette braucht genau '
                              'eine (Teil UPPER/LOWER bzw. TOP/BOTTOM '
                              'waehlen, sectors=0). Mehrdatei-Modi (BOTH / '
                              'Stueck-Set) baut das Generator-Menue '
                              'standalone' % (where, tool, _eff_out))
            else:
                errors.append('%s: Werkzeug "%s" erzeugt mehrere Ausgaben '
                              '- in Ketten nicht zulaessig' % (where, tool))
        if 'params' in step:
            _validate_params(tool, step['params'], where, errors, registry)
        else:
            errors.append('%s: "params" fehlt' % where)

    for idx,step in enumerate(steps):
        if isinstance(step,dict) and step.get('tool')=='plot' and idx!=len(steps)-1:
            errors.append('Plot ist ein terminaler Pen-Startjob; keine Extrusions-Tools danach')
    return not errors, errors


def _effective_params(tool, params, registry):
    spec = registry[tool]['params']
    merged = dict(params or {})
    for name, pspec in spec.items():
        if name not in merged and 'default' in pspec:
            merged[name] = pspec['default']
    return merged


def plan_chain(preset, input_name, registry=None, first_version=1):
    """Baut den reinen Ausfuehrungsplan: welche Jobs, in welcher Reihenfolge,

    mit welcher Ein-/Ausgabe-Datei und welchem Temp-/Gate-Status. Fuehrt
    NICHTS aus und schreibt keine Datei.

    first_version (R259, System-Anbindung): die V-Nummer des ERSTEN
    Schritts. Der Watcher uebergibt _next_gen_version(Ausgabeordner), so
    dass aufeinanderfolgende Laeufe nie auf eine existierende Endausgabe
    treffen (§22: nichts wird ueberschrieben). Default 1 = K2a-Verhalten.
    """
    if registry is None:
        registry = TOOL_REGISTRY
    if not isinstance(first_version, int) or first_version < 1:
        return None, ['first_version muss eine ganze Zahl >= 1 sein '
                      '(got %r)' % (first_version,)]
    ok, errors = validate_preset(preset, registry)
    if not ok:
        return None, errors
    if not isinstance(input_name, str) or not _INPUT_NAME_RE.match(input_name):
        return None, ['Eingabedatei %r ist kein relativer .gcode-Pfad im '
                      'Gcodes-Ordner (Unterordner ok, kein .. / absoluter '
                      'Pfad — §20.2/R260: die Auswahl trifft der Nutzer '
                      'zur Laufzeit)' % input_name]

    # R260: Stem = sanitierter BASENAME (Unterordner-Eingaben!), ein
    # fuehrendes V<nn>_ einer vorigen Werkzeug-Ausgabe faellt weg — die
    # Kette setzt ihre eigene Versionsnummer davor.
    stem = _sanitize_stem(
        os.path.basename(input_name)[:-len('.gcode')])
    stem = re.sub(r'^V\d+_', '', stem) or stem
    tag = _chain_tag(preset)
    steps = []
    current_input = input_name
    for idx, step in enumerate(preset['steps'], start=1):
        tool = step['tool']
        output = 'V%02d_%s.gcode' % (first_version + idx - 1, stem)
        if idx == len(preset['steps']) and tag:
            # R260: nur die ENDAUSGABE traegt den Preset-Namen — die
            # temporaeren Zwischenstaende sterben doch (§22.4)
            output = 'V%02d_%s_%s.gcode' % (first_version + idx - 1,
                                            stem, tag)
        job = {
            'job': idx,
            'tool': tool,
            'title': registry[tool]['title'],
            'params': _effective_params(tool, step.get('params'), registry),
            'input': current_input,
            'output': output,
            # §20.3/§22.4: Zwischenstand, bis der Nachfolger ihn uebernommen
            # hat; nur die letzte Ausgabe ist dauerhaft.
            'temp': idx < len(preset['steps']),
        }
        if idx > 1:
            job['requires'] = 'validierte Ausgabe von Job %d' % (idx - 1)
        steps.append(job)
        current_input = output

    plan = {
        'schema': PLAN_SCHEMA,
        'input': input_name,
        'output_dir': 'Toolchain/',   # R259: Watcher-Verhalten (_gensub)
        'naming': 'V<nn>_<stem>[_<PresetWortkette>].gcode (R259: nn = '
                  'first_version + Schritt - 1, der Watcher uebergibt die '
                  'naechste freie Nummer; R260: Stem = sanitierter Basis- '
                  'name der Eingabe (Umlaute ae/oe/ue, V<nn>_ einer '
                  'Vorgaenger-Ausgabe faellt weg), der Preset-Name als '
                  'Wortkette haengt NUR an der Endausgabe)',
        'steps': steps,
        'final_output': steps[-1]['output'],
        'temp_outputs': sum(1 for s in steps if s['temp']),
        'limits': [
            'Plan ohne Ausfuehrung — Toolchain-Konzept Phase 2a '
            '(analyse/TOOLCHAIN-KONZEPT.md)',
            'Job N+1 startet erst nach validierter Ausgabe von Job N '
            '(§20.3/§22.4) — run_chain setzt das durch',
            'Temporaere Zwischenstaende werden erst geloescht, wenn der '
            'Naechste sie uebernommen hat (§22.4)',
            'Original bleibt unveraendert (§20.2)',
        ],
    }
    return plan, []


def load_preset_file(path, registry=None):
    """R259 (Phase 2b/2): Preset-DATEI laden und validieren.

    Die Preset-Auswahl am LCD ist ein DATEI-Pick (SD-Browser klickt ein
    .json an, macros/13_system.cfg SDNAV_GO) — hier entsteht daraus das
    Preset-Diktat: Lesefehler, JSON-Fehler und Vertragverletzungen werden
    zu Klartext-Fehlern (keine Ausnahme), damit der Watcher sie als
    NOTIFY/M117 melden kann. Offline testbar, fasst nichts an.

    Rueckgabe: (preset|None, errors_liste) — preset ist nur bei leerer
    Fehlerliste nicht None.
    """
    if not os.path.isfile(path):
        return None, ['Preset-Datei fehlt: %s' % path]
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            preset = json.load(handle)
    except OSError as err:
        return None, ['Preset nicht lesbar: %s (%s)' % (path, err)]
    except json.JSONDecodeError as err:
        return None, ['Preset ist kein gueltiges JSON: %s (Zeile %d, '
                      'Spalte %d)' % (err.msg, err.lineno, err.colno)]
    ok, errors = validate_preset(preset, registry)
    if not ok:
        return None, ['%s: %s' % (os.path.basename(path), e) for e in errors]
    return preset, []


def output_stem(source, steps, selected_first=None):
    """Accumulate applied operation markers; newest is directly after base.

    Only call for steps actually applied. selected_first identifies the
    independently queued plate of a multi-output mold step (zero based).
    """
    from r2_output_names import insert_marker, scale_marker, tex_marker, twist_marker, compact_stem
    stem = os.path.basename(source)
    if stem.lower().endswith('.gcode'):
        stem = stem[:-6]
    for index, step in enumerate(steps):
        tool = step['tool']
        p = _effective_params(tool, step.get('params'), TOOL_REGISTRY)
        if tool == 'range':
            mk = 'R%dto%d' % (p['start'], p['end'])
        elif tool == 'scale':
            sx, sy = p['x']/100., p['y']/100.
            tx = (p.get('top_x') or p['x'])/100.
            ty = (p.get('top_y') or p['y'])/100.
            taper = (tx != sx or ty != sy or
                     (p.get('mid_x') and p['mid_x'] != p['x']) or
                     (p.get('mid_y') and p['mid_y'] != p['y']))
            mk = scale_marker(sx, sy, tx if taper else None, ty if taper else None,
                              (p.get('mid_x') or 0)/100., (p.get('mid_y') or 0)/100., p.get('mid_pos', 50))
        elif tool == 'texture':
            mk = tex_marker(p.get('preset_tag') or p.get('pattern') or 'Texture')
        elif tool == 'twist':
            mk = twist_marker(p['deg'])
        elif tool == 'mirror':
            mk = 'M' + p['axis'].lower()
        elif tool == 'cake':
            mk = 'CutU' if p.get('part', 'UPPER') == 'UPPER' else 'CutL'
        elif tool in ('mold', 'mold_blank'):
            mk = 'Mold' + (str(selected_first + 1) if index == 0 and selected_first is not None else '')
        elif tool == 'filefix':
            mk = 'Fix' + p.get('what', 'RETRACT').title()
        elif tool == 'blocks':
            mk = 'Blk%dx%dx%d' % (round(p['x']), round(p['y']), round(p['z']))
        elif tool == 'plot':
            mk = 'Plot'
        else:
            raise ValueError('No output marker for tool %s' % tool)
        stem = insert_marker(stem, mk)
    return compact_stem(stem)


def registry_report(registry=None):
    """Kurzbericht ueber eine Registry (fuer Tests und spaetige UI-Anzeige)."""
    if registry is None:
        registry = TOOL_REGISTRY
    report = {}
    for tool, spec in registry.items():
        report[tool] = {
            'title': spec['title'],
            'outputs': spec.get('outputs', 1),
            'params': sorted(spec['params']),
            'required': sorted(p for p, v in spec['params'].items()
                               if v.get('required')),
        }
    return report


# ---------------------------------------------------------------------------
# Ausführungs-Engine (Phase 2a) — §21/§22
# ---------------------------------------------------------------------------

def default_validator(path):
    """§22.1-Erfolgsbegriff: Die Datei existiert, ist lesbar und nicht leer.

    Rueckgabe None = ok, sonst Klartext-Fehler.
    """
    if not os.path.exists(path):
        return 'Ausgabe fehlt: %s' % path
    if os.path.getsize(path) <= 0:
        return 'Ausgabe ist leer: %s' % path
    try:
        with open(path, 'rb') as handle:
            handle.read(1)
    except OSError as err:
        return 'Ausgabe nicht lesbar: %s (%s)' % (path, err)
    return None


def run_chain(plan, workspace, input_path, step_runner,
              validator=None, output_mode='save', on_output=None,
              cancel_check=None, on_step=None):
    """Fuehrt einen PLAN aus — mit den Gates aus dem Gesamtbriefing.

    Vertrag:
      plan         — Ergebnis von plan_chain() (schema-geprueft)
      workspace    — Zielordner fuer die Vnn_-Ausgaben (wird angelegt);
                     existiert die ENDAUSGabe schon, wird NOTHING ueberschrieben
      input_path   — Pfad zur ausgewaehlten Originaldatei (bleibt unveraendert)
      step_runner  — callable(step, input_path, output_path); Erfolg = keine
                     Ausnahme; die Funktion MUSS die Ausgabedatei erzeugen
      validator    — callable(path) -> None|Fehlertext (Default: §22.1-Pruefung)
      output_mode  — 'save'|'preview'|'queue' (§21); preview/queue rufen den
                     on_output-Hook auf — schlaegt der fehl, gilt die Kette
                     als FAILED (§22.1: korrekt registriert)
      cancel_check — callable(schritt_index, 1-basiert) -> True bricht ab
      on_step      — callable(idx, gesamt, werkzeug), gerufen wenn Schritt
                     idx ZU ARBEITEN BEGINNT (R261: Fortschritt am LCD,
                     'Chain 2/3: Twist'). Kosmetik: ein Fehler im Hook
                     wird geschluckt — anders als on_output, dessen
                     Scheitern die Registrierung und damit die Kette
                     verfaelschen wuerde

    Rueckgabe: Laufbericht (dict, schema r2-toolchain-run/1) mit den
    Zustaenden queued/running/success/failed/cancelled je Schritt (§22.1).
    Temporaere Zwischenstaende werden erst NACH validierter Uebernahme durch
    den Nachfolger geloescht (§22.4); bei Fehler/Abbruch bleiben sie zur
    Nachvollziehbarkeit liegen.
    """
    if not isinstance(plan, dict) or plan.get('schema') != PLAN_SCHEMA:
        raise ValueError('plan ist kein %s-Plan (erst plan_chain rufen)'
                         % PLAN_SCHEMA)
    if output_mode not in OUTPUT_MODES:
        raise ValueError('output_mode %r ungueltig (erlaubt: %s)'
                         % (output_mode, ', '.join(OUTPUT_MODES)))
    if validator is None:
        validator = default_validator

    os.makedirs(workspace, exist_ok=True)
    records = [{'job': s['job'], 'tool': s['tool'], 'state': 'queued',
                'output': os.path.join(workspace, s['output']),
                'error': None, 'seconds': None}
               for s in plan['steps']]
    final_path = os.path.join(workspace, plan['steps'][-1]['output'])
    temp_deleted = []
    started = time.monotonic()

    def finish(state, error=None):
        return {
            'schema': RUN_SCHEMA,
            'ok': state == 'success',
            'state': state,
            'error': error,
            'steps': records,
            'temp_deleted': temp_deleted,
            'final_output': final_path if state == 'success' else None,
            'output_mode': output_mode,
            'duration_s': round(time.monotonic() - started, 3),
        }

    # Kein Ueberschreiben: existiert die Endausgabe, laeuft gar nichts an.
    if os.path.exists(final_path):
        return finish('failed',
                      'Endausgabe existiert bereits — nichts wird '
                      'ueberschrieben: %s' % final_path)

    # §22.1 gilt auch fuer die Eingabe: sie muss existieren und lesbar sein.
    input_error = validator(input_path)
    if input_error is not None:
        return finish('failed', 'Eingabedatei unbrauchbar: %s' % input_error)

    for idx, step in enumerate(plan['steps'], start=1):
        if cancel_check is not None and cancel_check(idx):
            return finish('cancelled',
                          'Abbruch vor Schritt %d (Nutzer/Queue)' % idx)
        record = records[idx - 1]
        record['state'] = 'running'
        if on_step is not None:
            # R261: Fortschritt JE SCHRITT (Start-Semantik: der Hook feuert,
            # BEVOR der Schritt laeuft - das LCD sagt die Wahrheit ueber
            # den Moment). Kosmetik: Fehler im Hook werden geschluckt.
            try:
                on_step(idx, len(plan['steps']), step['tool'])
            except Exception:                        # noqa: BLE001 — Kosmetik
                pass
        in_path = (input_path if idx == 1
                   else os.path.join(workspace, step['input']))
        try:
            step_runner(step, in_path, record['output'])
        except Exception as err:                    # noqa: BLE001 — Bericht, kein Crash
            record['state'] = 'failed'
            record['error'] = '%s: %s' % (type(err).__name__, err)
            return finish('failed',
                          'Schritt %d (%s) gescheitert: %s'
                          % (idx, step['tool'], record['error']))
        step_error = validator(record['output'])
        if step_error is not None:
            record['state'] = 'failed'
            record['error'] = step_error
            return finish('failed',
                          'Validierung von Schritt %d (%s) fehlgeschlagen: %s'
                          % (idx, step['tool'], step_error))
        record['state'] = 'success'
        record['seconds'] = None   # Messwert folgt mit der System-Anbindung
        # §22.4: Vorgaenger-Zwischenstand erst JETZT loeschen — der
        # Nachfolger hat ihn erfolgreich uebernommen.
        if idx > 1:
            prev = plan['steps'][idx - 2]
            if prev.get('temp'):
                prev_path = os.path.join(workspace, prev['output'])
                if os.path.exists(prev_path):
                    os.remove(prev_path)
                    temp_deleted.append(prev_path)

    # §21/§22.1: Ausgabemodus. save = nur ablegen; preview/queue muessen
    # registriert werden — ein scheiternder Hook macht die Kette FAILED.
    if output_mode in ('preview', 'queue'):
        if on_output is None:
            return finish('failed',
                          'output_mode %r braucht einen on_output-Hook'
                          % output_mode)
        try:
            on_output(output_mode, final_path)
        except Exception as err:                    # noqa: BLE001
            return finish('failed',
                          'Ausgabemodus %r nicht registriert: %s: %s'
                          % (output_mode, type(err).__name__, err))

    return finish('success')


# ---------------------------------------------------------------------------
# R285: the LCD JOB LIST - the chain is first-class STATE, not only a file.
#
# The job list lives in two save_variables the WATCHER owns (macros only
# ever bump nonces - all validation and all edits happen in Python):
#   toolchain_chain      machine form, e.g. 'scale:x=110,y=110|twist:deg=45'
#                        (compact charset [a-z0-9:=,|._-] - Klipper-safe in a
#                        SAVE_VARIABLE line, no quotes/backslashes ever)
#   toolchain_chain_lcd  display form ' | '-joined ('1:Scale 110/110% | ...'),
#                        the LCD job rows split on '|' - Jinja cannot parse
#                        JSON, so the watcher pre-renders the rows
# Operations (TOOLCHAIN_OP): DEL (the FIRST job is protected - the user
# rule), UP, DOWN, GOTO (preload the job's params into the tool's own
# variables so its menu opens pre-filled), CLEAR (the escape hatch when the
# protected first job must go too). Preset save/load maps 1:1 onto the job
# list - a preset IS a named job list.
# ---------------------------------------------------------------------------

# anchor-param <-> save_variable (the watcher's rv dict carries these).
# R285: this map is the SINGLE truth - the watcher's Add/GOTO and the tests
# share it (drift-pinned by test_toolchain).
TOOL_VAR_MAP = {
    'range': {'start': 'range_start', 'end': 'range_end',
              'floor': 'range_floor', 'top': 'range_top',
              'brim': 'range_brim', 'floor_hole': 'range_floor_hole',
              'top_hole': 'range_top_hole'},
    'scale': {'x': 'scale_x', 'y': 'scale_y',
              'top_x': 'scale_top_x', 'top_y': 'scale_top_y',
              'mid_x': 'scale_xy_mid_x', 'mid_y': 'scale_xy_mid_y',
              'mid_pos': 'scale_xy_mid_pos',
              'mid_curve': 'scale_xy_mid_curve'},
    'texture': {'pattern': 'texture_pattern', 'scale_mm': 'texture_scale',
                'zsize_mm': 'texture_zsize', 'depth_mm': 'texture_amp',
                'delta_mm': 'texture_delta',
                'direction': 'texture_dir', 'seed': 'texture_seed',
                'mode':'texture_mode', 'fuzzy_thick':'texture_fuzzy_thick',
                'fuzzy_density':'texture_fuzzy_density', 'tilt':'texture_tilt',
                'blur':'texture_blur', 'top_surface':'texture_top', 'map_mode':'texture_map_mode', 'map_pos':'texture_map_pos',
                'preset_tag':'texture_preset_name'},
    'twist': {'deg': 'twist_deg'},
    'mirror': {'axis': 'mirror_axis'},
}

for _side in ('floor','top'):
    for _field in ('hole_kind','hole_sides','shape','fill'):
        TOOL_VAR_MAP['range'][_side+'_'+_field]='range_'+_side+'_'+_field
for _i in (2,3,4):
    for _field in ('on','x','y','pos','curve'):
        TOOL_VAR_MAP['scale']['p%d_%s'%(_i,_field)]='scale_xy_point%d_%s'%(_i,_field)
TOOL_VAR_MAP['scale']['top_curve']='scale_xy_top_curve'

TOOL_VAR_MAP.update({
    'filefix':{'what':'filefix_kind','cap':'flowcap_limit','speed':'travel_speed','accel':'travelaccel_value'},
    'blocks':{a:'blocks_'+a for a in 'xyz'},
    'cake':{k:'cake_'+v for k,v in {'pitch':'pitch','roll':'roll','zoff':'zoff','part':'part','reorient':'reorient'}.items()},
    'plot':{k:'plot_ov_'+k for k in ('speed','x','y','z')},
    'mold':{k:'mold_'+k for k in TOOL_REGISTRY['mold']['params']},
    'mold_blank':{k:('mold_'+k if k in ('wall','surface','part','plane','sectors') else 'mold_blank_'+{'width':'w','height':'h','length':'len','bar_w':'bw','bar_h':'bh','pocket_t':'pt'}.get(k,k)) for k in TOOL_REGISTRY['mold_blank']['params']}})

# Display- und Maschinen-Form duerfen alles ausser den SAVE_VARIABLE-
# Schaeden ('"', Backslash, Zeilenumbruch) tragen - der Watcher schreibt
# beide, das LCD liest nur.
_CHAIN_SAFE = re.compile(r'[^A-Za-z0-9:=,|._%/+ -]')


def params_from_vars(tool, rv, registry=None):
    """Snapshot a tool's CURRENT LCD variable state (the rv dict) as chain
    params. Missing variables fall back to the registry default; params the
    registry does not know are never invented. Type casts follow the
    registry spec (int/number/enum-string)."""
    if registry is None:
        registry = TOOL_REGISTRY
    if tool not in registry:
        raise ValueError('unbekanntes Werkzeug %r' % (tool,))
    params = {}
    spec = registry[tool]['params']
    for name, var in TOOL_VAR_MAP.get(tool, {}).items():
        if name not in spec:
            continue
        pspec = spec[name]
        raw = rv.get(var)
        # Preserve compact legacy presets when the additional controls have
        # never been used. Engine defaults supply the missing optional fields.
        if tool == 'scale' and (name.startswith(('p2_','p3_','p4_')) or name == 'top_curve') and raw is None:
            continue
        if raw is None or (isinstance(raw, str) and raw.strip() == ''):
            if 'default' in pspec:
                params[name] = pspec['default']
            continue
        try:
            if pspec['type'] == 'int':
                params[name] = int(float(raw))
            elif pspec['type'] == 'number':
                params[name] = float(raw)
            elif pspec['type'] == 'tag':
                from r2_output_names import tex_marker
                params[name] = tex_marker(str(raw))[3:][:48]
            else:                                   # enum: plain string
                params[name] = str(raw).strip()
        except (TypeError, ValueError):
            if 'default' in pspec:
                params[name] = pspec['default']
    return params


def params_to_vars(tool, params, registry=None):
    """Reverse of params_from_vars (GOTO 'Zum Tool'): the job's params as
    save_variable assignments {var: value}. String values (enums) stay
    strings - the caller quotes them for the SAVE_VARIABLE line."""
    if registry is None:
        registry = TOOL_REGISTRY
    out = {}
    spec = registry.get(tool, {}).get('params', {})
    for name, var in TOOL_VAR_MAP.get(tool, {}).items():
        if name not in params or name not in spec:
            continue
        pspec = spec[name]
        val = params[name]
        if pspec['type'] == 'int':
            out[var] = int(float(val))
        elif pspec['type'] == 'number':
            out[var] = float(val)
        else:
            out[var] = str(val)
    if tool == 'texture' and 'preset_tag' not in params:
        out['texture_preset_name'] = ''
    return out


def chain_to_string(jobs):
    """jobs [{'tool','params'}] -> 'scale:x=110,y=110|twist:deg=45'.
    Deterministic: params in registry order (TOOLS first, then alpha for
    strays - there are no strays after validation, this is defence)."""
    segs = []
    for job in jobs:
        tool = str(job.get('tool', ''))
        spec = TOOL_REGISTRY.get(tool, {}).get('params', {})
        params = job.get('params') or {}
        keys = [k for k in spec if k in params]
        keys += sorted(k for k in params if k not in spec)
        parts = []
        for key in keys:
            val = params[key]
            if isinstance(val, float) and val == int(val):
                val = int(val)                      # 45.0 -> 45 (kuerzer)
            parts.append('%s=%s' % (key, val))
        segs.append('%s:%s' % (tool, ','.join(parts)))
    return '|'.join(segs)


def chain_from_string(text):
    """Parse the machine form back into jobs. Returns (jobs, error) -
    error is None on success, jobs is [] on error. Empty string = empty
    list (NOT an error: the fresh state)."""
    text = (text or '').strip()
    if not text:
        return [], None
    jobs = []
    for seg in text.split('|'):
        if ':' not in seg:
            return [], 'Ketten-Segment ohne Werkzeug: %r' % seg
        tool, _, rest = seg.partition(':')
        tool = tool.strip()
        params = {}
        for part in rest.split(','):
            if not part:
                continue
            if '=' not in part:
                return [], 'Ketten-Parameter ohne Wert: %r' % part
            key, _, val = part.partition('=')
            key = key.strip()
            val = val.strip()
            pspec = TOOL_REGISTRY.get(tool, {}).get('params', {}).get(key)
            try:
                if pspec is not None and pspec['type'] in ('enum', 'tag'):
                    params[key] = val                # enum: keep the word
                elif '.' in val or 'e' in val.lower():
                    params[key] = float(val)
                else:
                    params[key] = int(val)
            except ValueError:
                try:
                    params[key] = float(val)
                except ValueError:
                    params[key] = val
        jobs.append({'tool': tool, 'params': params})
    return jobs, None


def _num(value):
    """Display-Zahl: int-like floats ohne Komma (10.0 -> '10')."""
    if isinstance(value, float) and value == int(value):
        return int(value)
    return value


def _display_seg(job):
    """One LCD row segment, <=24 chars: 'Scale 110/110%', 'Tex GRID 10/12/0.4'."""
    tool = job.get('tool', '?')
    p = {k: _num(v) for k, v in (job.get('params') or {}).items()}
    if tool == 'range':
        seg = 'Range %s-%s' % (p.get('start', '?'), p.get('end', '?'))
        extras = []
        if p.get('floor'):
            extras.append('f%d' % p['floor'])
        if p.get('top'):
            extras.append('t%d' % p['top'])
        if p.get('brim'):
            extras.append('b%d' % p['brim'])
        if extras:
            seg += ' ' + ' '.join(extras)
    elif tool == 'scale':
        seg = 'Scale %s/%s%%' % (p.get('x', '?'), p.get('y', '?'))
        if p.get('top_x') or p.get('top_y'):
            seg += '>%s/%s' % (p.get('top_x', 0), p.get('top_y', 0))
    elif tool == 'texture':
        seg = 'Tex %s %s/%s/%s' % (p.get('pattern', '?'), p.get('scale_mm', '?'),
                                   p.get('zsize_mm', '?'), p.get('depth_mm', '?'))
    elif tool == 'twist':
        seg = 'Twist %s' % (p.get('deg', '?'),)
    elif tool == 'mirror':
        seg = 'Mirror %s' % str(p.get('axis', '?')).upper()
    else:
        seg = tool.capitalize()
    return _CHAIN_SAFE.sub(' ', seg)[:24].strip()


def chain_display(jobs, registry=None):
    """The LCD form: ' | '-joined, numbered 1-based ('1:Scale 110/110%')."""
    return ' | '.join('%d:%s' % (i, _display_seg(job))
                      for i, job in enumerate(jobs, start=1))


def chain_apply_op(jobs, op, idx=0):
    """One edit on the job list. Returns (new_jobs, error) - exactly one of
    them is not None. The FIRST job is protected against DEL (user rule);
    CLEAR empties everything (the escape hatch). GOTO changes nothing -
    the watcher reads the job at idx itself."""
    op = str(op or '').upper()
    jobs = [dict(j, params=dict(j.get('params') or {})) for j in jobs]
    n = len(jobs)
    if op == 'CLEAR':
        return [], None
    if not (0 <= idx < n):
        return None, 'Job %d gibt es nicht (die Kette hat %d)' % (idx + 1, n)
    if op == 'DEL':
        if idx == 0:
            return None, ('Job 1 ist geschuetzt - erst die anderen loeschen '
                          'oder "Liste leeren" nutzen')
        del jobs[idx]
        return jobs, None
    if op == 'UP':
        if idx == 0:
            return None, 'Job 1 ist schon ganz oben'
        jobs[idx - 1], jobs[idx] = jobs[idx], jobs[idx - 1]
        return jobs, None
    if op == 'DOWN':
        if idx >= n - 1:
            return None, 'Job %d ist schon ganz unten' % (idx + 1)
        jobs[idx + 1], jobs[idx] = jobs[idx], jobs[idx + 1]
        return jobs, None
    return None, 'unbekannte Ketten-Operation %r' % op


def validate_chain(jobs, registry=None):
    """Validate a bare job list against the chain contract. A job list IS a
    preset without a name - this wraps it and reuses validate_preset so the
    rules can never drift apart. Returns (ok, errors)."""
    if not isinstance(jobs, list) or not jobs:
        return False, ['die Kette ist leer - erst Werkzeuge hinzufuegen '
                       '(Tools > <Werkzeug> > Add to chain)']
    return validate_preset(
        {'schema': SCHEMA, 'name': 'LCD chain', 'steps': jobs}, registry)


def preset_from_jobs(jobs, name, description=''):
    """Job list -> preset dict (for TOOLCHAIN_SAVE and the apply path)."""
    return {'schema': SCHEMA, 'name': name, 'description': description,
            'steps': [{'tool': j['tool'],
                       'params': dict(j.get('params') or {})}
                      for j in jobs]}


def jobs_from_preset(preset):
    """Preset dict -> bare job list (for TOOLCHAIN_LOAD)."""
    return [{'tool': s['tool'], 'params': dict(s.get('params') or {})}
            for s in preset.get('steps') or []]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description='Toolchain-Preset validieren, planen und die Registry '
                    'gegen die Menüdaten pruefen (keine Ausfuehrung)')
    parser.add_argument('preset', nargs='?', default=None,
                        help='Pfad zur Preset-JSON-Datei')
    parser.add_argument('--input', default=None,
                        help='ausgewaehlte .gcode-Datei (nur fuer den Plan; '
                             'gehoert NIEMALS ins Preset selbst, §20.2)')
    parser.add_argument('--registry-report', action='store_true',
                        help='Registry aus den Menüdaten ableiten und den '
                             'Drift gegen die Anker ausgeben')
    args = parser.parse_args(argv)

    result = {}
    if args.registry_report:
        menu_data = load_menu_data()
        menu_registry = build_registry(menu_data)
        result['menu_registry'] = registry_report(menu_registry)
        result['drift'] = registry_drift(menu_data=menu_data)
        result['drift_ok'] = not result['drift']
    if args.preset:
        with open(args.preset, 'r', encoding='utf-8') as handle:
            preset = json.load(handle)
        ok, errors = validate_preset(preset)
        result.update({'schema': SCHEMA, 'ok': ok, 'errors': errors})
        if ok and args.input:
            plan, plan_errors = plan_chain(preset, args.input)
            result['plan'] = plan
            result['errors'] = list(result['errors']) + list(plan_errors)
            result['ok'] = plan is not None
    if not result:
        parser.error('preset oder --registry-report angeben')
    json.dump(result, sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write('\n')
    if 'ok' in result:
        return 0 if result['ok'] else 1
    return 0 if result.get('drift_ok') else 1


if __name__ == '__main__':
    sys.exit(main())
