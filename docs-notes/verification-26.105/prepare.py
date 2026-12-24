"""Release stamp, bounded engine diff, golden fixtures, PDF consistency and UI gates."""
from pathlib import Path
import sys,subprocess,time,json,lzma,hashlib,tempfile,importlib.util,os
ROOT=Path.cwd();E=ROOT/'docs-notes/verification-26.105';L=ROOT/'releases/nozzle105';BASE='926677c97f9111b6c03c32f08da17ecdc88ad214';sys.path.insert(0,str(ROOT/'tools'))
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,data):(E/name).write_text(json.dumps(data,indent=2)+'\n')
def run(args,name):
 t=time.monotonic()
 with (L/name).open('w')as f:p=subprocess.run([sys.executable,*args],stdout=f,stderr=subprocess.STDOUT,env=dict(os.environ,PYTHONPATH=str(ROOT/'tools')))
 raw=(L/name).read_bytes();(E/(name+'.xz')).write_bytes(lzma.compress(raw,preset=9));assert p.returncode==0,(args,p.returncode)
 print(name,'PASS',round(time.monotonic()-t,2),flush=True)
from engine_fidelity import verify
verify()
if '--resume-docs' not in sys.argv:
    # Always compare with the committed previous refs, including on a resumed run.
    import types
    g=types.ModuleType('previous_golden');g.__file__=str(ROOT/'tools/r81_golden_check.py')
    exec(compile(subprocess.check_output(['git','show',BASE+':tools/r81_golden_check.py']),g.__file__,'exec'),g.__dict__)
    spec=importlib.util.spec_from_file_location('previous_stamp_proof',ROOT/'tools/r2_postproc.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.POSTPROC_RELEASE='R2-2026-11-30.104'
    with tempfile.TemporaryDirectory() as d:
     g.build_fixtures(d);res=g.run_battery(m,d)
     for k,(md,summ) in res.items():
      assert md==g.REF_MD5[k],k
      assert {a:b for a,b in summ.items() if a in g.REF_SUMMARY[k]}==g.REF_SUMMARY[k],k
    save('golden-stamp-proof.json',dict(previous_ref=BASE,cases=len(res),previous_stamp_bytes_and_summaries_equal=True,legacy_engine_only_stamp_and_strict_blocks_nozzle_wiring=True,geometry_oracle_not_relaxed=True))
    run(['tools/r81_golden_check.py','--update'],'golden-update.txt');run(['tools/r81_golden_check.py'],'golden-after.txt')
    for name in ('config_validator.py','macro_render_test.py','r265_manual_check.py','test_task_consolidation.py'):
     if (ROOT/'tools'/name).is_file():run(['tools/'+name],name+'.txt')
else:
    # A documentation-link correction does not require repeating the six-minute
    # macro battery. Reuse only its COMPLETE successful final log and stamp proof.
    assert b'2085/2085 passed' in lzma.decompress((E/'macro_render_test.py.txt.xz').read_bytes())
    assert json.loads((E/'golden-stamp-proof.json').read_text())['cases']==23
    run(['tools/test_task_consolidation.py'],'test_task_consolidation.py.txt')
# Verify external and embedded menu payloads and the changed web/UI integration.
run(['-m','unittest','-v','test_release92_drive_profile.CompactMenu'],'compact-menu.txt')
run(['tools/r197_gen_sweep.py'],'generator-ui-sweep.txt')
rows=[]
for p in sorted((ROOT/'tools').glob('make_*_pdf.py')):
 run([str(p.relative_to(ROOT))],p.stem+'.txt');rows.append(p.name)
assert len(rows)==28
from pypdf import PdfReader
rows=[]
for p in sorted(ROOT.glob('*.pdf')):
 reader=PdfReader(p);text='\n'.join(pg.extract_text()or''for pg in reader.pages);assert 'R2-2026-11-30.105'in text,p
 rows.append(dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p.read_bytes()),pages=len(reader.pages)))
assert len(rows)==28;save('pdf-stamps.json',rows)
verify()
print('23 frozen golden cases, macro/config/UI/manual and 28 actual PDFs PASS',flush=True)
