""".96 qualification reuses immutable .94 runners; all adaptations SHA-recorded."""
from common import *
import subprocess,sys,re
phase=sys.argv[1];assert phase in ('prepare','dual','workflow','package','review','watch-ci','final-source')
p=ROOT/'docs-notes/verification-26.94'/(phase+'.py');raw=p.read_bytes();assert raw==subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(ROOT))]);code=raw.decode();changes={}
def prior(name):
 spec=importlib.util.spec_from_file_location('prior_evidence',ROOT/'docs-notes/verification-26.95/evidence.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return json.loads(lzma.decompress(m.read(name+'.json.meta.xz')))
if phase=='prepare':
 for name in ('pdf-stamps','producer-menu-equality'):
  a="json.loads((ROOT/'docs-notes/verification-26.93/"+name+".json').read_text())";b="prior('"+name+"')";assert a in code;code=code.replace(a,b);changes[a]=b
 a=" f=row['file'];b=";b=" f=row['file']\n if f in ('menus/lcd_menues.cfg','web/menu_structure.json','web/index.html'):continue\n b=";assert a in code;code=code.replace(a,b);changes[a]=b
 edits={'.93':'.95','.94':'.96','SD guard for saved clear is macro-only.':'Per-key LIVE retraction priority is macro-only.',"'first-attempt.txt'":"'live-first.txt'"}
 code=re.sub('|'.join(re.escape(k)for k in edits),lambda m:edits[m[0]],code);changes.update(edits)
elif phase=='dual':
 changes={"suites={'clear'":"suites={'priority':('98_retraction_priority',21),'material':('97_material_profiles',14),'clear'",'==265':'==300','==36':'==40','265 methods':'300 methods','36 full logs':'40 full logs'}
 for a,b in changes.items():assert a in code,a;code=code.replace(a,b)
elif phase=='final-source':
 changes={'tools/test_release96_clear_overrides.py':'tools/test_release98_retraction_priority.py','clear-final-':'priority-final-','clear-suite-final-source.json':'priority-suite-final-source.json','Ran 14 tests':'Ran 21 tests','methods=14':'methods=21','14/14':'21/21'}
 for a,b in changes.items():assert a in code,a;code=code.replace(a,b)
jsonfile('reuse-'+phase+'.json',dict(previous_ref=BASE,source=str(p.relative_to(ROOT)),source_sha256=sha(raw),explicit_adaptations=changes,executed_sha256=sha(code.encode())))
exec(compile(code,str(p),'exec'),globals())
if phase=='prepare':
 for name in ('second.txt','third.txt'):store(name)
owned={'prepare':['golden-stamp-proof','pdf-build-results','pdf-stamps','producer-menu-equality','macro-scope-fidelity'],'dual':['dual-environment-results','native-dual-logs-index'],'workflow':['workflow-results'],'package':['archive-validation','historical-archives-unchanged','reproducible-archive'],'review':['complete-review-proof'],'watch-ci':['github-source-ci'],'final-source':['priority-suite-final-source']}[phase]+['reuse-'+phase]
for name in owned:
 p=E/(name+'.json')
 if p.exists():
  raw=p.read_bytes();target=E/(name+'.json.meta.xz');target.write_bytes(lzma.compress(raw,preset=9));assert lzma.decompress(target.read_bytes())==raw;p.unlink()
# Immediately consolidate every completed phase; originals are byte-reconstructed.
from evidence import pack
pack()
