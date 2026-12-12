"""Build immutable full-source UPDATE ZIP; separately delivered print data isn't nested."""
import hashlib,json,lzma,subprocess,sys
from pathlib import Path
E=Path('docs-notes/verification-26.106');L=Path('releases/practical106')
BASE='ad32fb61c54165119163ad205e62bc996acd32d8'
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],text=True),'Commit source first'
with (L/'package.txt').open('w') as stream:
    subprocess.run([sys.executable,'tools/build_release_zip.py','2026-11-30.106','--ref',ref],stdout=stream,stderr=subprocess.STDOUT,check=True)
name='klipper-e3-r2d2-UPDATE-R2-2026-11-30.106.zip'
subprocess.run([sys.executable,'docs-notes/verification-26.87/validate-archive.py',ref,name,str(E/'archive-validation.json')],check=True)
(E/'package.txt.xz').write_bytes(lzma.compress((L/'package.txt').read_bytes(),preset=9))
history=[]
for path in subprocess.check_output(['git','ls-tree','--name-only',BASE],text=True).splitlines():
    if path.endswith(('.zip','.zip.sha256')):
        assert subprocess.check_output(['git','hash-object',path],text=True).strip()==subprocess.check_output(['git','rev-parse',BASE+':'+path],text=True).strip()
        history.append(path)
print_data=json.loads((E/'print-archive.json').read_text());p=Path(print_data['workspace_path'])
assert hashlib.sha256(p.read_bytes()).hexdigest()==print_data['sha256']
summary=dict(source_ref=ref,software_archive=json.loads((E/'archive-validation.json').read_text()),
    print_archive=print_data,production=json.loads((E/'actual-production.json').read_text()),
    historical_archives_unchanged=history,full_ci='pending, follow exact delivery HEAD',
    physical_fit_or_assembly_verified=False,all_tasks_complete=False)
(E/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
(E/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(E.iterdir())if p.is_file()and p.name!='SHA256SUMS'))
print('Immutable full-source ZIP / blobs / modes / CRC / SHA / preserved history PASS')
