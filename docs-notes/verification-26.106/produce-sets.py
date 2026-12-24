"""Actual practical production of all available frozen BOMs; no success by audit.
Untracked output retained for printing. Resume only hash-complete published jobs.
"""
import json,sys,time,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from r2_practical import build
from verify_bricks_sets import LocalLibrary
snapshot=Path('docs-notes/verification-26.63-work/all-61-inventory-requests.json')
data=json.loads(snapshot.read_text());out=Path('releases/practical106/sets');out.mkdir(parents=True,exist_ok=True)
results=[]
for set_num,rows in sorted(data['requested'].items(),key=lambda p:(sum(r['quantity'] for r in p[1]),p[0])):
    result=dict(set_num=set_num,requested_rows=len(rows),requested_instances=sum(r['quantity'] for r in rows))
    started=time.monotonic()
    if not rows:result['status']='MISSING_INVENTORY'
    else:
        try:
            manifests=sorted((out/set_num).glob('BricksPractical/Praxis-*/manifest.json'))
            if manifests:
                path=manifests[-1];j=json.loads(path.read_text())
                assert j['complete_requested_bom'] and j['requested_instances']==sum(r['quantity'] for r in rows)
                for plate in j['plates']:
                    assert hashlib.sha256((path.parent/plate['file']).read_bytes()).hexdigest()==plate['actual_gcode']['sha256']
            else:
                files=build(LocalLibrary('.cache/practical106/ldraw/ldraw','.cache/practical106/unofficial'),rows,out/set_num,
                    bed=[0,0,220,220],nozzle=.2,layer_h=.12,max_z=250,orientation='AUTO')
                path=Path(files[-1]);j=json.loads(path.read_text())
            result.update(status='GENERATED',manifest=str(path),plates=len(j['plates']),generated_instances=j['generated_instances'])
        except Exception as exc:result.update(status='INCOMPLETE',error=str(exc)[:1000])
    result['seconds']=round(time.monotonic()-started,2);results.append(result)
    report=dict(schema='r2-practical-set-production/1',snapshot_sha256=hashlib.sha256(snapshot.read_bytes()).hexdigest(),
        actual_gcode=True,physical_fit_verified=False,complete_scope=len(results)==len(data['requested']),results=results)
    (out/'progress.json').write_text(json.dumps(report,indent=2)+'\n')
    print(set_num,result['status'],result.get('error',''),flush=True)
