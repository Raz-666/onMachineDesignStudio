"""Execute every run block from the committed workflow except dependency setup.
No skipped tests, no shell pipeline masking; each block has bash -e -o pipefail.
"""
import os,sys,subprocess,json,time
from pathlib import Path
lines=Path('.github/workflows/tests.yml').read_text().splitlines();steps=[];name=None;i=0
while i<len(lines):
 line=lines[i]
 if line.startswith('      - name: '):name=line.split(': ',1)[1]
 if name and line.startswith('        run: '):
  value=line.split('run: ',1)[1]
  if value=='|':
   i+=1;body=[]
   while i<len(lines)and(not lines[i].strip()or lines[i].startswith('          ')):
    body.append(lines[i][10:]);i+=1
   command='\n'.join(body)
  else:command=value;i+=1
  if name!='Install the external dependencies':steps.append((name,command))
  name=None;continue
 i+=1
out=Path('releases/full-ci73');out.mkdir(exist_ok=True);rows=[]
env=dict(os.environ,PATH=str(Path('.venv/bin').resolve())+':'+os.environ['PATH'])
for index,(name,command)in enumerate(steps,1):
 path=out/(str(index).zfill(2)+'.txt');start=time.monotonic()
 with path.open('w')as log:r=subprocess.run(['bash','-e','-o','pipefail','-c',command],env=env,stdout=log,stderr=subprocess.STDOUT)
 rows.append(dict(step=name,command=command,exit_code=r.returncode,seconds=round(time.monotonic()-start,2),log=path.name));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(index,name,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
