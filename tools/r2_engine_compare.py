#!/usr/bin/env python3
"""Vergleich der zwei Feature-Erkennungen auf denselben getaggten Dateien.

Wahrheit: die Slicer-Tags (;TYPE:) jeder Extrusionszeile. Beide Erkennungen
laufen ohne Tags:
  - R2   : tools/r2_postproc.py (Geometrie-Klassifikator, stripped Datei)
  - GF   : tools/gcode_features.py analyze(use_tags=False)
Gemessen wird der Anteil der Extrusionszüge mit Wahrheits-Feature, die exakt
richtig benannt sind (nur die sechs Kernklassen plus SUPPORT).

Aufruf: python3 tools/r2_engine_compare.py [--json out.json] DATEI...
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r2_real_ground_truth as gt
from gcode_features import analyze

# Wahrheits-Vokabular (R2) -> gcode_features-Vokabular
MAP = {
    'WALL-OUTER': {'OUTER_WALL'},
    'WALL-INNER': {'INNER_WALL'},
    'INFILL-SPARSE': {'SPARSE_INFILL'},
    'INFILL-SOLID': {'SOLID_INFILL'},
    'SURFACE-TOP': {'TOP_SURFACE'},
    'SURFACE-BOTTOM': {'BOTTOM_SURFACE'},
    'SUPPORT': {'SUPPORT', 'SUPPORT_INTERFACE', 'SUPPORT_TRANSITION', 'SUPPORT_IRONING'},
}


def truth_moves(raw):
    """[(raw_line_index, r2_label)] der Extrusionszüge in Druckreihenfolge."""
    out, cur, abs_e, e = [], None, False, 0.0
    import re
    for li, ln in enumerate(raw):
        s = ln.strip()
        if s.startswith(';TYPE:'):
            cur = gt.pp._canon_type(s[len(';TYPE:'):])
            continue
        if s.startswith('M82'):
            abs_e = True
        elif s.startswith('M83'):
            abs_e = False
        code = s.split(';')[0].strip()
        if code.startswith('G92') and 'E' in code:
            mm = re.search(r'E(-?[0-9.]+)', code)
            e = float(mm.group(1)) if mm else 0.0
            continue
        if gt._MOVE.match(code) and 'E' in code and re.search(r'[XY]', code):
            v = float(re.search(r'E(-?[0-9.]+)', code).group(1))
            if abs_e:
                d, e = v - e, v
            else:
                d = v
            if d > 0:
                out.append((li, cur))
    return out


def score_gf(raw, moves):
    res = analyze(raw, use_tags=False)
    feats = res.line_features()
    hit = tot = 0
    for li, t in moves:
        if t not in MAP:
            continue
        tot += 1
        if feats[li] in MAP[t]:
            hit += 1
    return hit, tot


def score_one(path):
    rec = gt.score_file(path)
    if not rec.get('scorable'):
        return {'file': os.path.basename(path), 'scorable': False, 'reason': rec.get('reason')}
    raw = gt.read_gcode(path)
    moves = truth_moves(raw)
    hit, tot = score_gf(raw, moves)
    return {'file': os.path.basename(path), 'scorable': True,
            'truth_moves': tot,
            'r2_exact': rec['feature_moves_exact'], 'r2_truth': rec['feature_moves_truth'],
            'gf_exact': hit, 'gf_truth': tot}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--json')
    ap.add_argument('files', nargs='+')
    a = ap.parse_args(argv)
    rows = [score_one(p) for p in a.files]
    print('%-40s %8s %8s' % ('Datei', 'R2 %', 'GF %'))
    tr = tg = tt = 0
    for r in rows:
        if not r['scorable']:
            print('%-40s  nicht auswertbar (%s)' % (r['file'][:40], r.get('reason')))
            continue
        rp = 100.0 * r['r2_exact'] / r['r2_truth'] if r['r2_truth'] else float('nan')
        gp = 100.0 * r['gf_exact'] / r['gf_truth'] if r['gf_truth'] else float('nan')
        print('%-40s %7.1f %7.1f' % (r['file'][:40], rp, gp))
        tr += r['r2_exact']; tg += r['r2_truth']; tt += r['gf_exact']
    if tg:
        print('%-40s %7.1f %7.1f' % ('GESAMT (Züge gewichtet)', 100.0 * tr / tg, 100.0 * tt / tg))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
