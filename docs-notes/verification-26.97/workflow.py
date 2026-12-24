"""Execute all eight shipped CI blocks locally; preserve every output byte."""
from common import *
import subprocess,os,time,sys
s=(ROOT/'.github/workflows/tests.yml').read_text();blocks=[];name=None;collect=False;cmd=[]
for line in s.splitlines():
 if line.startswith('      - '):
  if collect:blocks.append((name,'\n'.join(cmd)));collect=False;cmd=[]
  name=line.split('name:',1)[1].strip()if 'name:'in line else None
 if line.startswith('        run: '):
  value=line[len('        run: '):]
  if value=='|':collect=True;cmd=[]
  elif value.startswith(('python3 ','bash ')):blocks.append((name,value))
 elif collect:
  if not line.strip():cmd.append('')
  elif line.startswith('          '):cmd.append(line[10:])
  else:blocks.append((name,'\n'.join(cmd)));collect=False;cmd=[]
if collect:blocks.append((name,'\n'.join(cmd)))
blocks=[(n,c)for n,c in blocks if n!='Install the external dependencies'];assert len(blocks)==8
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();env=dict(os.environ);env['PATH']=str(ROOT/'.venv/bin')+':'+env['PATH'];rows=[]
for i,(name,cmd)in enumerate(blocks,1):
 path=L/('workflow-%02d.txt'%i);start=time.time();print('START',i,name,flush=True)
 with path.open('w')as f:r=subprocess.run(['bash','-e','-o','pipefail','-c',cmd],stdout=f,stderr=subprocess.STDOUT,env=env)
 # Isolate the LZMA archiver: its high-water RSS must not be inherited by tests.
 encoded=subprocess.check_output([sys.executable,'-c','from common import *; import json; print(json.dumps(delta('+str(i)+')))'],env=dict(env,PYTHONPATH=str(E)),text=True)
 rows.append(dict(name=name,exit_code=r.returncode,seconds=round(time.time()-start,3),**json.loads(encoded)));jsonfile('workflow-results.json',dict(source_ref=ref,steps=rows));print('DONE',i,r.returncode,flush=True);assert r.returncode==0,(name,r.returncode)
print('All eight full workflow blocks PASS; all log deltas byte-roundtripped',flush=True)
