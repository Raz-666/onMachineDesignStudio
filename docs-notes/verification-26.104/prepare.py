""".104 stamp-only golden proof, all PDF builders and scope fidelity."""
from common import *
import sys,subprocess,tempfile,re
sys.path.insert(0,str(ROOT/'tools'))
def run(args,name):
 with (L/name).open('w')as f:r=subprocess.run([sys.executable,*args],stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0,name
import r81_golden_check as g
spec=importlib.util.spec_from_file_location('proof_postproc',ROOT/'tools/r2_postproc.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.POSTPROC_RELEASE='R2-2026-11-30.103'
with tempfile.TemporaryDirectory()as d:
 g.build_fixtures(d);res=g.run_battery(m,d)
 for k,(md,summ)in res.items():
  assert md==g.REF_MD5[k],k
  assert {a:b for a,b in summ.items()if a in g.REF_SUMMARY[k]}==g.REF_SUMMARY[k],k
old=lambda f:subprocess.check_output(['git','show',BASE+':'+f])
for f in ('tools/r2_postproc.py','tools/r2_postproc_next.py'):assert old(f).replace(b'R2-2026-11-30.103',b'R2-2026-11-30.104')==(ROOT/f).read_bytes()
jsonfile('golden-stamp-proof.json',dict(old_stamp='R2-2026-11-30.103',cases=len(res),all_bytes_and_summaries_equal=True,legacy_engines_stamp_only=True,geometry_oracle_relaxed=False))
run(['tools/r81_golden_check.py','--update'],'golden-update.txt');run(['tools/r81_golden_check.py'],'golden-after.txt')
p=ROOT/'tools/r81_golden_check.py';s=p.read_text();i=s.index('RE-FREEZE HISTORY (R2-2026-11-30.103):');p.write_text(s[:i]+'''RE-FREEZE HISTORY (R2-2026-11-30.104): Profile-writer SD boundary is macro-only.
All 23 .103 fixtures passed before bump and with in-memory old stamp; 23/23
after intentional stamp-only re-freeze. No geometry/summary relaxation.

'''+s[i:])
rows=[]
for p in sorted((ROOT/'tools').glob('make_*_pdf.py')):
 run([str(p.relative_to(ROOT))],p.stem+'.txt');rows.append(dict(script=p.name,exit_code=0))
assert len(rows)==28;jsonfile('pdf-build-results.json',rows)
from pypdf import PdfReader
rows=[]
for p in sorted(ROOT.glob('*.pdf')):
 reader=PdfReader(p);text='\n'.join(pg.extract_text()or''for pg in reader.pages);assert 'R2-2026-11-30.104'in text,p
 rows.append(dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes()),pages=len(reader.pages),stamp='R2-2026-11-30.104'))
assert len(rows)==28;jsonfile('pdf-stamps.json',rows)
run(['tools/r265_manual_check.py'],'manual.txt');run(['tools/config_validator.py'],'config.txt')
for p in (ROOT/'macros').glob('*.cfg'):
 if p.name not in ('01_state.cfg','05_materials.cfg'):assert p.read_bytes()==old(str(p.relative_to(ROOT)))
assert old('macros/01_state.cfg').replace(b'R2-2026-11-30.103',b'R2-2026-11-30.104')==(ROOT/'macros/01_state.cfg').read_bytes()
f='macros/05_materials.cfg'
def blocks(raw):return dict(re.findall(r'(?ms)^\[([^\]]+)\]\n(.*?)(?=^\[|\Z)',raw.decode()))
a=blocks(old(f));b=blocks((ROOT/f).read_bytes());allowed={'gcode_macro '+x for x in ('SAVE_DEFAULT_PRESET','DELETE_DEFAULT_PRESET','SAVE_DEPOT_PRESET','DELETE_DEPOT_PRESET','SAVE_FILE_PROFILE','FILE_PROFILE_DELETE','_PROFILE_SAVE','_PROFILE_WRITE','_OPT_RESTORE_BASELINE','_OPT_PROMPT_RESOLVE','_OPT_PROMPT_NO','_OPT_PROMPT_YES','_OPT_SAVE_LATER','_OPT_QUEUE_JOB','_PROF_ARM')}
assert set(b)==set(a)
for key in a:
 if key not in allowed:assert a[key]==b[key],key
 else:
  oldbody=a[key].split('gcode:\n',1)[1];newbody=b[key].split('gcode:\n',1)[1];start=newbody.index('    {% else %}\n')+len('    {% else %}\n');stop=newbody.rindex('    {% endif %}\n');inside=newbody[start:stop];restored=''.join(line[4:]if line.strip()else line for line in inside.splitlines(keepends=True))+newbody[stop+len('    {% endif %}\n'):];assert restored==oldbody,key
paths=['menus/lcd_menues.cfg','web/menu_structure.json']+[str(p.relative_to(ROOT))for p in (ROOT/'tools').glob('r2_*_sd.py')]
for f in paths:assert (ROOT/f).read_bytes()==old(f),f
assert old('web/index.html').replace(b'R2-2026-11-30.103',b'R2-2026-11-30.104')==(ROOT/'web/index.html').read_bytes()
jsonfile('scope-fidelity.json',dict(previous_ref=BASE,allowed_sections=sorted(allowed),all_other_macro_bodies_equal=True,other_macro_files_equal_except_stamp=True,lcd_web_equal_except_stamp=True,producer_paths_equal=paths))
print('23 old-stamp cases, 28 PDFs/stamps, manual/config and bounded macro/UI fidelity PASS',flush=True)
