"""Wait for successful GitHub tests on exactly HEAD, not a different source."""
from common import *
import subprocess,time
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();(L/'source-ref').write_text(ref+'\n')
for attempt in range(120):
 p=subprocess.run(['gh','run','list','--branch','arena/c9270225-onmachinedesignstudio','--limit','8','--json','databaseId,headSha,status,conclusion,event,url,workflowName'],capture_output=True,text=True);p.check_returncode();runs=[r for r in json.loads(p.stdout)if r['headSha']==ref and r['workflowName']=='tests'and r['conclusion']!='cancelled'];runs.sort(key=lambda r:(r['event']=='pull_request',r['databaseId']),reverse=True)
 if runs:
  r=runs[0];print(json.dumps(r),flush=True)
  if r['status']=='completed':
   assert r['conclusion']=='success',r
   p=subprocess.run(['gh','api','repos/Raz-666/onMachineDesignStudio/actions/runs/'+str(r['databaseId'])],capture_output=True,text=True);p.check_returncode();data=json.loads(p.stdout);assert data['status']=='completed'and data['conclusion']=='success'and data['head_sha']==ref
   (E/'github-source-ci.json.xz').write_bytes(lzma.compress(p.stdout.encode(),preset=9));jsonfile('github-source-ci.json',dict(source_ref=ref,id=data['id'],head_sha=data['head_sha'],status=data['status'],conclusion=data['conclusion'],html_url=data['html_url'],raw_api_sha256=sha(p.stdout.encode())));print('Source CI completed/success',flush=True);break
 time.sleep(30)
else:raise RuntimeError('Source CI not finished within one hour')
