#!/usr/bin/env python3
"""Read-only requirements/source index. JSON to stdout, never marks work done.

Historical inherited E/P/G flags are retained as history, not accepted as current
verification. Source records overlap and are NOT a count of distinct tasks.
No machine config contents, logs, binary assets or private data are copied.
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tsv(path):
    return list(csv.DictReader(io.StringIO(path.read_text()), delimiter='\t'))


def build_index(root=ROOT):
    root = Path(root)
    analysis = root / 'analyse'
    files = sorted(p for p in analysis.rglob('*') if p.is_file() and '__pycache__' not in p.parts
                   and p.name != 'gcode.py')
    inventory = [dict(path=str(p.relative_to(root)), bytes=p.stat().st_size, sha256=digest(p),
                      role='source/index/report' if p.suffix.lower() in ('.md', '.txt', '.tsv')
                      and 'testprotokolle' not in p.parts else 'test/tool/asset, not a new task') for p in files]
    records = []
    def add(uid, source, start, end, text, kind, history=None):
        records.append(dict(id=uid, source=source, first_line=start, last_line=end,
                            text=text, kind=kind, historical_assessment=history,
                            current_status='INDIVIDUAL_REVIEW_REQUIRED',
                            code_evidence=[], acceptance_evidence=[],
                            completion_claim=False))
    source = 'analyse/STARTBRIEFING-CROSSWALK.tsv'
    crosswalk = tsv(root / source)
    for i, row in enumerate(crosswalk, 2):
        add(row['quellen_id'], source, i, i, row['text'], 'older-briefing-source-row',
            dict(source_line=row['zeile'], inherited_disposition=row['disposition'],
                 original_review=row['pruefstatus_neu']))
    source = 'analyse/MASTERKONZEPT-ABSCHNITTE.tsv'
    for i, row in enumerate(tsv(root / source), 2):
        add('MK-H' + row['zeile'], source, i, i, row['ueberschrift'], 'master-concept-heading',
            dict(source_line=row['zeile'], original_review=row['status']))
    source = 'analyse/BACKLOG-DISPOSITION.tsv'
    for i, row in enumerate(tsv(root / source), 2):
        add('LEGACY-' + row['ID'], source, i, i, row['Originalforderung'], 'historical-backlog-disposition',
            dict(checkbox=row['Checkbox'], proposed_category=row['Kategorie_Vorschlag'],
                 original_reference=row['Quelle_Zeile'], original_acceptance=row['Akzeptanzkriterium']))
    # Current complete MASTER-TODO, not merely the old 32-ID extract.
    source = 'docs-notes/MASTER-TODO.md'
    lines = (root / source).read_text().splitlines()
    anchors = [(i, re.match(r'^\s*- \[([ xX~])\]\s+(.+)', line)) for i, line in enumerate(lines)]
    anchors = [(i, m) for i, m in anchors if m]
    for n, (i, match) in enumerate(anchors):
        stop = anchors[n + 1][0] if n + 1 < len(anchors) else len(lines)
        # A new heading ends this checkbox's discussion, not the next chapter.
        stop = next((j for j in range(i + 1, stop) if lines[j].startswith('#')), stop)
        text = '\n'.join(lines[i:stop]).strip()
        uid = 'MT-' + hashlib.sha256(match[2].encode()).hexdigest()[:12]
        add(uid, source, i + 1, stop, text, 'current-master-checkbox', dict(checkbox=match[1]))
    # Primary authoritative briefing paragraphs: includes additions 20..31,
    # unlike the old 521-row Gemini crosswalk. No machine config is ingested.
    source = 'analyse/uebergabe-quellen/R2-D2 – Gesamtbriefing für die Coding-GPT.md'
    lines = (root / source).read_text().splitlines()
    start = None
    for i in range(len(lines) + 1):
        line = lines[i] if i < len(lines) else ''
        if line.strip() and not re.fullmatch('=+', line.strip()):
            if start is None:
                start = i
        elif start is not None:
            text = '\n'.join(lines[start:i]).strip()
            add('GB-L' + str(start + 1), source, start + 1, i, text, 'authoritative-briefing-paragraph')
            start = None
    # Report candidates are context for review, not confirmed unfixed bugs.
    candidates = []
    pattern = re.compile(r'offen|fehl(?:t|en|end)|unvollst|nicht (?:abgenommen|verifiziert|nachgewiesen)|zurückgestellt|zurueckgestellt', re.I)
    for path in sorted(analysis.glob('*.md')):
        for line, text in enumerate(path.read_text().splitlines(), 1):
            if pattern.search(text) and not text.lstrip().startswith('#'):
                candidates.append(dict(source=str(path.relative_to(root)), line=line,
                                       context=text, status='HISTORICAL_CANDIDATE_NOT_CURRENT_BUG_PROOF'))
    ids = [r['id'] for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate source record identity')
    counts = {kind: sum(r['kind'] == kind for r in records) for kind in sorted({r['kind'] for r in records})}
    return dict(schema='r2-task-source-index/1',
                warning='Overlapping source units, NOT distinct tasks or completed work. No inherited E flag is current verification.',
                excluded_contents=['machine configs', 'test logs', 'binary/mesh/image/archive contents'],
                source_files=inventory, counts=counts, source_records=records,
                historical_report_candidates=candidates,
                followup='docs-notes/ANALYSE-RESTAUFTRAEGE-26.38.md')


if __name__ == '__main__':
    print(json.dumps(build_index(), ensure_ascii=False, indent=2))
