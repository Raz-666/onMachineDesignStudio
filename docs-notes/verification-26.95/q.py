"""Thin .95 runner: reuse .94 qualification source without copying its payload.
Usage: python docs-notes/verification-26.95/q.py prepare|dual|workflow|package|review|watch-ci|final-source
The exact reused source SHA and explicit textual adaptations are recorded.
"""
from common import *
import subprocess,sys,re
phase=sys.argv[1];allowed=('prepare','dual','workflow','package','review','watch-ci','final-source');assert phase in allowed
p=ROOT/'docs-notes/verification-26.94'/(phase+'.py');raw=p.read_bytes();assert raw==subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(ROOT))]);code=raw.decode();changes={}
if phase=='prepare':
 changes={'equal_93_except_release_stamp':'equal_94_except_release_stamp','.93':'.94','.94':'.95','SD guard for saved clear is macro-only.':'SD guards for material selection/capture are macro-only.',"'first-attempt.txt'":"'harness-first-attempt.txt'"}
 # Simultaneous replacement keeps the old/new stamp proof distinct.
 code=re.sub('|'.join(re.escape(k)for k in changes),lambda m:changes[m[0]],code)
elif phase=='dual':
 changes={"suites={'clear'":"suites={'material':('97_material_profiles',14),'clear'",'==265':'==279','==36':'==38','265 methods':'279 methods','36 full logs':'38 full logs'}
 for a,b in changes.items():assert a in code,a;code=code.replace(a,b)
elif phase=='final-source':
 changes={'tools/test_release96_clear_overrides.py':'tools/test_release97_material_profiles.py','clear-final-':'material-final-','clear-suite-final-source.json':'material-suite-final-source.json'}
 for a,b in changes.items():assert a in code,a;code=code.replace(a,b)
jsonfile('reuse-'+phase+'.json',dict(previous_ref=BASE,source=str(p.relative_to(ROOT)),source_sha256=sha(raw),explicit_adaptations=changes,executed_sha256=sha(code.encode())))
exec(compile(code,str(p),'exec'),globals())
# Only metadata owned by this phase, never a different still-running phase.
owned={'prepare':['golden-stamp-proof','pdf-build-results','pdf-stamps','producer-menu-equality','macro-scope-fidelity'],'dual':['dual-environment-results','native-dual-logs-index'],'workflow':['workflow-results'],'package':['archive-validation','historical-archives-unchanged','reproducible-archive'],'review':['complete-review-proof'],'watch-ci':['github-source-ci'],'final-source':['material-suite-final-source']}[phase]+['reuse-'+phase]
for name in owned:
 p=E/(name+'.json')
 if p.exists():
  raw=p.read_bytes();target=E/(name+'.json.meta.xz');target.write_bytes(lzma.compress(raw,preset=9));assert lzma.decompress(target.read_bytes())==raw;p.unlink()
