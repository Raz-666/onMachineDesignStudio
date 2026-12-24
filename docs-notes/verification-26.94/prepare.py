"""One-time .94 stamp/PDF preparation, after --prepare and initial probes."""
from common import *
import sys,subprocess,importlib.util,tempfile
sys.path.insert(0,str(ROOT/'tools'))
def run(args,name):
 with (L/name).open('w')as f:r=subprocess.run([sys.executable,*args],stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0,(name,r.returncode)
import r81_golden_check as g
spec=importlib.util.spec_from_file_location('proof_postproc',ROOT/'tools/r2_postproc.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.POSTPROC_RELEASE='R2-2026-11-30.93'
with tempfile.TemporaryDirectory()as d:
 g.build_fixtures(d);res=g.run_battery(m,d)
 for k,(md,summ)in res.items():
  assert md==g.REF_MD5[k],k
  assert {a:b for a,b in summ.items()if a in g.REF_SUMMARY[k]}==g.REF_SUMMARY[k],k
for f in ('tools/r2_postproc.py','tools/r2_postproc_next.py'):
 old=subprocess.check_output(['git','show',BASE+':'+f],text=True);assert old.replace("POSTPROC_RELEASE = 'R2-2026-11-30.93'","POSTPROC_RELEASE = 'R2-2026-11-30.94'")==(ROOT/f).read_text()
jsonfile('golden-stamp-proof.json',dict(old_stamp='R2-2026-11-30.93',cases=len(res),all_bytes_and_summaries_equal=True,legacy_engines_stamp_only=True,geometry_oracle_relaxed=False))
run(['tools/r81_golden_check.py','--update'],'golden-update.txt');run(['tools/r81_golden_check.py'],'golden-after.txt')
p=ROOT/'tools/r81_golden_check.py';s=p.read_text();i=s.index('RE-FREEZE HISTORY (R2-2026-11-30.93):');p.write_text(s[:i]+'''RE-FREEZE HISTORY (R2-2026-11-30.94): SD guard for saved clear is macro-only.
All 23 .93 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

'''+s[i:])
rows=[]
for p in sorted((ROOT/'tools').glob('make_*_pdf.py')):
 run([str(p.relative_to(ROOT))],p.stem+'.txt');rows.append(dict(script=p.name,exit_code=0))
assert len(rows)==28;jsonfile('pdf-build-results.json',rows)
from pypdf import PdfReader
rows=[]
for old in json.loads((ROOT/'docs-notes/verification-26.93/pdf-stamps.json').read_text()):
 p=ROOT/old['file'];reader=PdfReader(p);text='\n'.join(pg.extract_text()or''for pg in reader.pages);assert 'R2-2026-11-30.94'in text,p
 rows.append(dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes()),pages=len(reader.pages),stamp='R2-2026-11-30.94'))
assert len(rows)==28;jsonfile('pdf-stamps.json',rows)
run(['tools/r265_manual_check.py'],'manual.txt');run(['tools/config_validator.py'],'config.txt')
rows=[]
for row in json.loads((ROOT/'docs-notes/verification-26.93/producer-menu-equality.json').read_text())['sources']:
 f=row['file'];b=(ROOT/f).read_bytes();old=subprocess.check_output(['git','show',BASE+':'+f])
 if f=='web/index.html':old=old.replace(b'R2-2026-11-30.93',b'R2-2026-11-30.94')
 assert b==old,f;rows.append(dict(file=f,sha256=sha(b),equal_93_except_release_stamp=True))
jsonfile('producer-menu-equality.json',dict(previous_ref=BASE,sources=rows))
for name in ('before.txt','first-attempt.txt','first.txt','override.txt','golden-before.txt','golden-after.txt','config.txt','manual.txt','stamp-prepare.txt'):store(name)
print('23 old-stamp cases, 28 PDFs/stamps, manual/config and source fidelity PASS',flush=True)
