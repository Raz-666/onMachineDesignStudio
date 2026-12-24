"""Build exact immutable full-source UPDATE; print data is a separate deliverable."""
import hashlib
import json
import lzma
from pathlib import Path
import subprocess
import sys

E=Path('docs-notes/verification-26.107');L=Path('releases/practical107')
BASE='63d9755734e89ccbe933e0d53075b03f1675c2bd'
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],text=True),'Commit source first'
with (L/'package.txt').open('w')as stream:
    subprocess.run([sys.executable,'tools/build_release_zip.py','2026-11-30.107','--ref',ref],stdout=stream,stderr=subprocess.STDOUT,check=True)
name='klipper-e3-r2d2-UPDATE-R2-2026-11-30.107.zip'
subprocess.run([sys.executable,'docs-notes/verification-26.87/validate-archive.py',ref,name,str(E/'archive-validation.json')],check=True)
(E/'package.txt.xz').write_bytes(lzma.compress((L/'package.txt').read_bytes(),preset=9))
history=[]
for path in subprocess.check_output(['git','ls-tree','--name-only',BASE],text=True).splitlines():
    if path.endswith(('.zip','.zip.sha256')):
        assert subprocess.check_output(['git','hash-object',path],text=True).strip()==subprocess.check_output(['git','rev-parse',BASE+':'+path],text=True).strip()
        history.append(path)
print_data=json.loads((E/'print-archive.json').read_text());archive=Path(print_data['workspace_path'])
assert hashlib.sha256(archive.read_bytes()).hexdigest()==print_data['sha256']
production=json.loads((E/'actual-production.json').read_text())
summary=dict(source_ref=ref,software_archive=json.loads((E/'archive-validation.json').read_text()),print_archive=print_data,
    complete_generated_jobs=production['complete_generated_jobs'],actual_gcode_files=production['actual_gcode_files'],
    available_inventories=56,catalogue_entries=61,production_evidence='actual-production.json',
    historical_archives_unchanged=history,full_ci='pending, follow exact delivery HEAD',
    previous_ci=dict(run=48997194097,conclusion='failure',step='Host voice and imported generator contracts',
                     root_cause='not established; full logs blocked by network',diagnostic_annotation_added=True),
    physical_fit_or_assembly_verified=False,all_tasks_complete=False)
(E/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(E/'SHA256SUMS').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n'for path in sorted(E.iterdir())if path.is_file()and path.name!='SHA256SUMS'))
print('Immutable source / Git blobs / modes / CRC / SHA / historical releases PASS',flush=True)
