#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A38-11: ground-truth check of the geometry classifier on REAL slicer output.

Truth source: the slicer's own ';TYPE:' tags in testfixtures/*.gcode.gz.
Method per file:
  1. read the tagged original; label every extruding G0/G1 move with the
     canonical type of the most recent ';TYPE:' (r2_postproc._canon_type);
  2. strip all ';TYPE:' lines into a temp copy and run the real post-processor
     (r2_postproc.process) on it;
  3. label the same moves from the processor output (APPLY_TYPE markers);
  4. compare move by move (the move text sequence must be identical).

Validity gate: a file is only scored if its tags cover the print densely
enough that 'last tag wins' describes the true feature of each move. Vase
prints tag only a few times (e.g. 36 tags for 242 layers) and are reported as
NOT SCORABLE instead of being scored against a wrong truth.

Limits: one slicer style, a handful of files, no physical print quality, no
print safety statement. Truth only covers what the slicer tags; untagged
features are not in the truth at all.

Usage: python3 tools/r2_real_ground_truth.py [--json OUT] [--md OUT]
"""
import argparse
import collections
import gzip
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import r2_postproc as pp  # noqa: E402

FIXTURES = os.path.join(ROOT, 'testfixtures')
# Files with 'Slice Beam' style per-feature tags (checked: tags per layer high)
CANDIDATES = ['MAN_V3', 'bigrose_020mm', 'rose_215c_pla']
# The classifier derives exactly these six (see r2_confidence_eval.FEATS)
FEATS = ('WALL-OUTER', 'WALL-INNER', 'INFILL-SPARSE', 'INFILL-SOLID',
         'SURFACE-BOTTOM', 'SURFACE-TOP', 'SUPPORT')
MIN_TAGS_PER_LAYER = 3.0   # below this 'last tag wins' is not trusted

_MOVE = re.compile(r'^G[01]\s')
_APPLY = re.compile(r'APPLY_TYPE\s+TYPE=(\S+)')


def extruding_moves(lines, tagged):
    """[(move_text, label)] for extruding G0/G1 moves in print order."""
    out = []
    cur = None
    abs_e = False
    e = 0.0
    for ln in lines:
        s = ln.strip()
        if tagged and s.startswith(';TYPE:'):
            cur = pp._canon_type(s[len(';TYPE:'):])
            continue
        m = _APPLY.match(s)
        if m:
            cur = m.group(1)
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
        if _MOVE.match(code) and 'E' in code and re.search(r'[XY]', code):
            v = float(re.search(r'E(-?[0-9.]+)', code).group(1))
            if abs_e:
                d, e = v - e, v
            else:
                d = v
            if d > 0:
                out.append((re.sub(r'\s+', ' ', code), cur))
    return out


def tags_per_layer(lines):
    layers = sum(1 for ln in lines if ln.strip() == ';LAYER_CHANGE')
    tags = sum(1 for ln in lines if ln.strip().startswith(';TYPE:'))
    return layers, tags, (tags / layers if layers else 0.0)


def read_gcode(path):
    if path.endswith('.gz'):
        with gzip.open(path, 'rt', errors='replace') as fh:
            return fh.read().splitlines()
    with open(path, encoding='utf-8', errors='replace') as fh:
        return fh.read().splitlines()


def score_file(name_or_path):
    path = (name_or_path if os.path.isabs(name_or_path)
            else os.path.join(FIXTURES, name_or_path + '.gcode.gz'))
    raw = read_gcode(path)
    name = os.path.basename(path)
    layers, tags, per_layer = tags_per_layer(raw)
    rec = {'file': name, 'layers': layers, 'type_tags': tags,
           'tags_per_layer': round(per_layer, 2)}
    if per_layer < MIN_TAGS_PER_LAYER:
        rec['scorable'] = False
        rec['reason'] = ('tags too sparse (%.2f per layer, need >= %.1f): '
                         'last-tag-wins is not a valid truth here'
                         % (per_layer, MIN_TAGS_PER_LAYER))
        return rec
    truth = extruding_moves(raw, tagged=True)
    stripped = [ln for ln in raw if not ln.strip().startswith(';TYPE:')]
    tmp = tempfile.mkdtemp(prefix='r2gt_')
    try:
        p = os.path.join(tmp, 'x.gcode')
        with open(p, 'w') as fh:
            fh.write('\n'.join(stripped) + '\n')
        pp.process(p)
        with open(p, errors='replace') as fh:
            got = extruding_moves(fh.read().splitlines(), tagged=False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    rec['scorable'] = True
    rec['moves_truth'] = len(truth)
    rec['moves_got'] = len(got)
    if [t for t, _ in truth] != [g for g, _ in got]:
        rec['scorable'] = False
        rec['reason'] = 'move sequence differs between original and processed file'
        return rec
    conf = collections.Counter()
    for (_, t), (_, g) in zip(truth, got):
        conf[(t, g)] += 1
    rec['confusion'] = {'%s -> %s' % k: v for k, v in
                        sorted(conf.items(), key=lambda kv: -kv[1])}
    rec['per_feature'] = per_feature(conf)
    # diagnostic only: SUPPORT is scored as its own class (the untagged path
    # has a narrow SUPPORT rule, R181); this view shows the error without
    # the SUPPORT truth moves (no tuning on this file)
    no_sup = collections.Counter({k: v for k, v in conf.items() if k[0] != 'SUPPORT'})
    rec['per_feature_without_support_truth'] = per_feature(no_sup)
    rec['feature_moves_exact'] = sum(v for (t, g), v in conf.items()
                                     if t in FEATS and t == g)
    rec['feature_moves_truth'] = sum(v for (t, _), v in conf.items() if t in FEATS)
    return rec


def per_feature(conf):
    res = {}
    for f in FEATS:
        tp = conf.get((f, f), 0)
        fn = sum(v for (t, g), v in conf.items() if t == f and g != f)
        fp = sum(v for (t, g), v in conf.items() if g == f and t != f)
        res[f] = {'tp': tp, 'fn': fn, 'fp': fp,
                  'precision': round(tp / (tp + fp), 3) if tp + fp else None,
                  'recall': round(tp / (tp + fn), 3) if tp + fn else None}
    return res


def pool(results):
    tot = collections.Counter()
    for r in results:
        if not r.get('scorable'):
            continue
        for (t, g), v in ((tuple(k.split(' -> ')), v) for k, v in r['confusion'].items()):
            tot[(t, g)] += v
    return per_feature(tot)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--json')
    ap.add_argument('--md')
    ap.add_argument('--corpus', help='directory of .gcode/.gcode.gz files '
                    '(default: the three repo fixtures)')
    a = ap.parse_args(argv)
    if a.corpus:
        paths = sorted(os.path.join(a.corpus, f) for f in os.listdir(a.corpus)
                       if f.endswith(('.gcode', '.gcode.gz')))
        results = [score_file(p) for p in paths]
    else:
        results = [score_file(n) for n in CANDIDATES]
    pooled = pool(results)
    for r in results:
        status = 'SCORED' if r['scorable'] else 'NOT SCORABLE'
        print('%-18s %s  tags/layer=%s  %s' % (r['file'], status,
              r['tags_per_layer'], r.get('reason', '')))
        for f, v in r.get('per_feature', {}).items():
            print('    %-15s recall=%s precision=%s (tp %d fn %d fp %d)'
                  % (f, v['recall'], v['precision'], v['tp'], v['fn'], v['fp']))
    print('POOLED over %d scored file(s):' % sum(1 for r in results if r['scorable']))
    for f, v in pooled.items():
        print('    %-15s recall=%s precision=%s (tp %d fn %d fp %d)'
              % (f, v['recall'], v['precision'], v['tp'], v['fn'], v['fp']))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump({'pooled': pooled, 'files': results}, fh,
                      ensure_ascii=False, indent=1)
    if a.md:
        write_md(results, a.md, pooled)
    return 0


def write_md(results, path, pooled=None):
    L = ['# A38-11: Ground-Truth-Prüfung auf echten Slicer-Dateien', '',
         'Wahrheit: die `;TYPE:`-Tags des Slicers in `testfixtures/*.gcode.gz`.',
         'Werkzeug: `tools/r2_real_ground_truth.py`. Ergebnisse: `REALE-GROUND-TRUTH-A38-11.json`.',
         '', 'Grenzen: ein Slicer-Stil, wenige Dateien, keine Aussage über Druckqualität',
         'oder Sicherheit. Nur was der Slicer taggt, ist Wahrheit.', '']
    for r in results:
        L.append('## %s' % r['file'])
        L.append('')
        L.append('- Schichten %s, Typ-Tags %s, Tags pro Schicht %s'
                 % (r['layers'], r['type_tags'], r['tags_per_layer']))
        if not r['scorable']:
            L.append('- **Nicht auswertbar:** %s' % r['reason'])
            L.append('')
            continue
        L.append('- Extrusionszüge %s (Wahrheit = Ausgabe, Sequenz identisch)'
                 % r['moves_truth'])
        L.append('- Derivierte Feature-Züge richtig: %s von %s'
                 % (r['feature_moves_exact'], r['feature_moves_truth']))
        L.append('')
        L.append('| Feature | Recall | Precision | tp | fn | fp |')
        L.append('|---|---|---|---|---|---|')
        for f, v in r['per_feature'].items():
            L.append('| %s | %s | %s | %d | %d | %d |' % (f, v['recall'],
                     v['precision'], v['tp'], v['fn'], v['fp']))
        L.append('')
        L.append('Diagnose ohne SUPPORT-Wahrheitszüge (nur zur Einordnung, keine Abstimmung):')
        L.append('')
        L.append('| Feature | Recall | Precision |')
        L.append('|---|---|---|')
        for f, v in r['per_feature_without_support_truth'].items():
            L.append('| %s | %s | %s |' % (f, v['recall'], v['precision']))
        L.append('')
        L.append('Häufigste Verwechslungen (Wahrheit -> Ableitung):')
        L.append('')
        for k, v in list(r['confusion'].items())[:12]:
            L.append('- `%s`: %d' % (k, v))
        L.append('')
    if pooled:
        L.insert(len(L) - 1, '## Gepoolt über alle auswertbaren Dateien')
        L.insert(len(L) - 1, '')
        L.insert(len(L) - 1, '| Feature | Recall | Precision | tp | fn | fp |')
        L.insert(len(L) - 1, '|---|---|---|---|---|---|')
        for f, v in pooled.items():
            L.insert(len(L) - 1, '| %s | %s | %s | %d | %d | %d |' % (f, v['recall'],
                     v['precision'], v['tp'], v['fn'], v['fp']))
        L.insert(len(L) - 1, '')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L).rstrip() + '\n')


if __name__ == '__main__':
    sys.exit(main())
