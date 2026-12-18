#!/usr/bin/env python3
"""Read-only, reproducible file catalog for a handover; never executes project files.

Output is JSON Lines on stdout. Only Git-tracked files are enumerated (including
staged additions); binary archives are not unpacked. Description/origin labels
are heuristics, not proof of authorship, completeness, safety or current status.
Use git history and cited source documents to establish provenance.
"""
import argparse
import ast
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def classify(p):
    parts = p.parts
    name = p.name
    if parts[0] == 'tools':
        if name.startswith('test_') or name.endswith('_test.py'): return 'developer test'
        if name.startswith('make_') and name.endswith('.py'): return 'documentation or asset generator'
        if name.startswith('r2_'): return 'runtime or developer module; inspect imports'
        if name.endswith('.py'): return 'developer or runtime tool; inspect docstring and imports'
        return 'tool asset, fixture or reference'
    if parts[0] == 'analyse':
        if len(parts)>1 and parts[1]=='uebergabe-quellen': return 'preserved briefing or supplied research source'
        if len(parts)>1 and parts[1]=='klipper-referenz': return 'pinned upstream firmware reference'
        if len(parts)>1 and parts[1]=='testprotokolle': return 'historical test evidence'
        return 'analysis, source index or historical evidence'
    if parts[0]=='docs-notes':
        if any(x.startswith('verification-') for x in parts): return 'historical verification evidence'
        if any(x.startswith('recovery-') for x in parts): return 'historical recovery source or evidence'
        if any(x.startswith('imported-') for x in parts): return 'preserved imported source; inspect license and context'
        return 'project notes, requirements or historical status'
    return {'macros':'Klipper macro configuration', 'menus':'Klipper LCD menu configuration',
            'web':'web interface or generated menu export', 'docs':'documentation and historical reports',
            'releases':'packaged release or checksum', 'slicer':'slicer integration',
            'testfixtures':'test fixture or reference data', 'reference-models':'reference models; inspect license',
            'backups':'historical backup; not live implementation', '.github':'GitHub automation'}.get(parts[0],
            'user-facing PDF' if p.suffix.lower()=='.pdf' else
            'historical package or source archive' if p.suffix.lower()=='.zip' else
            'root project file; inspect description and history')


def description(path):
    if path.suffix.lower() not in ('.py','.md','.txt','.cfg','.sh'): return ''
    try:
        with path.open('r',encoding='utf-8') as f: text=f.read(131072)
    except (OSError,UnicodeError): return ''
    if path.suffix=='.py':
        try:
            node=ast.parse(text)
            doc=ast.get_docstring(node)
            if doc:return ' '.join(doc.split())[:300]
        except (SyntaxError,ValueError): pass
    for line in text.splitlines():
        line=line.strip()
        if line.startswith('#!') or not line:continue
        if line.startswith(('#',';')):return re.sub(r'^[#;]+\s*','',line)[:300]
        if path.suffix in ('.md','.txt'):return line[:300]
        break
    return ''


def records(root=ROOT):
    raw=subprocess.check_output(['git','ls-files','-s','-z'],cwd=root)
    seen=set()
    for entry in raw.split(b'\0'):
        if not entry: continue
        head,rawpath=entry.split(b'\t',1)
        mode,blob,stage=head.decode('ascii').split()
        name=rawpath.decode('utf-8',errors='surrogateescape')
        if name in seen: continue
        seen.add(name)
        rel=Path(name);path=root/rel
        exists=path.exists() and not path.is_symlink()
        yield {'path':name,'category':classify(rel),'description_hint':description(path) if exists else '',
               'git_blob':blob,'git_stage':int(stage),'mode':mode,
               'working_bytes':path.stat().st_size if exists else None,
               'provenance':'tracked Git content; authorship/origin not inferred; inspect git log and source notes'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--match',default='',help='case-insensitive substring of path, category or description')
    args=parser.parse_args(); term=args.match.casefold()
    for record in records():
        if not term or term in json.dumps(record,ensure_ascii=True).casefold():
            print(json.dumps(record,ensure_ascii=True,sort_keys=True))

if __name__=='__main__':main()
