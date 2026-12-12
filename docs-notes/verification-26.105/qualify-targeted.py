"""Changed-path regression only; full workflow remains GitHub CI's job."""
from pathlib import Path
import subprocess,sys,time,json,lzma,hashlib
ROOT=Path.cwd();E=ROOT/'docs-notes/verification-26.105';L=ROOT/'releases/nozzle105';env=sys.argv[1];python=ROOT/('.cache/venv18/bin/python' if env=='shapely18' else '.venv/bin/python')
names=['test_release107_nozzle_parts','test_release46_tools','test_release49_bricks_gcode','test_release50_bricks_orientation','test_release51_bricks_support','test_release52_bricks_whole_job','test_release53_bricks_printing','test_release54_bricks_boundaries']
rows=[]
for name in names:
 start=time.monotonic();p=L/(env+'-'+name+'.txt')
 with p.open('w')as f:r=subprocess.run([str(python),'tools/'+name+'.py'],stdout=f,stderr=subprocess.STDOUT)
 raw=p.read_bytes();dest=E/(p.name+'.xz');dest.write_bytes(lzma.compress(raw,preset=9));assert lzma.decompress(dest.read_bytes())==raw
 rows.append(dict(program=name,exit_code=r.returncode,seconds=round(time.monotonic()-start,3),log=dest.name,sha256=hashlib.sha256(raw).hexdigest()));print(env,name,r.returncode,flush=True)
 (E/(env+'-targeted-results.json')).write_text(json.dumps(rows,indent=2)+'\n')
 if r.returncode:sys.exit(r.returncode)
