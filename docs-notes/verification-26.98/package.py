"""Two complete immutable-source product ZIPs; never overwrite a destination."""
from common import *
import subprocess,sys
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
for suffix in ('a','b'):
 args=[sys.executable,'tools/build_release_zip.py',VERSION,'--ref',ref]+(['--output-dir',str(L/'independent')]if suffix=='b'else[])
 with (L/('package-'+suffix+'.txt')).open('w')as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
 assert r.returncode==0,('build',suffix);store('package-'+suffix+'.txt')
name='klipper-e3-r2d2-UPDATE-R2-'+VERSION+'.zip';a=ROOT/name;b=L/'independent'/name;assert a.read_bytes()==b.read_bytes();validator=ROOT/'docs-notes/verification-26.87/validate-archive.py'
for path,out in ((a,E/'archive-validation.json'),(b,L/'independent-validation.json')):subprocess.run([sys.executable,str(validator),ref,str(path),str(out)],check=True)
paths=subprocess.check_output(['git','ls-tree','--name-only',BASE],text=True).splitlines();historical=[]
for f in paths:
 if f.endswith(('.zip','.zip.sha256')):
  assert subprocess.check_output(['git','hash-object',f],text=True).strip()==subprocess.check_output(['git','rev-parse',BASE+':'+f],text=True).strip();historical.append(f)
jsonfile('historical-archives-unchanged.json',dict(previous_ref=BASE,files=historical,all_git_blob_equal=True))
jsonfile('reproducible-archive.json',dict(source_ref=ref,independent_complete_builds=2,bytes_identical=True,sha256=sha(a.read_bytes()),committed_blob_mode_crc_sidecar_validation_both=True,committed_all_four_stamps_checked=True,historical_archives_unchanged=True))
print('Two complete immutable-source ZIPs byte-identical; blob/mode/CRC/sidecar and all historical archives PASS',flush=True)
