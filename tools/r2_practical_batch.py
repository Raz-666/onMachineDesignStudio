#!/usr/bin/env python3
"""Resume actual practical set production from an explicit frozen BOM snapshot.

No printer connection. Every generated set has a complete quantity-correct job;
missing inventories/sources remain explicitly incomplete. Outputs are local.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
from r2_catalog import atomic, identifier
from r2_nozzle import print_profile
from r2_practical import build, PRODUCER_SHA
from verify_bricks_sets import LocalLibrary


def rows_key(rows):
    return Counter((r['id'],str(r['color']),r['quantity']) for r in rows)


def run(snapshot,library,output,settings,unofficial=None):
    snapshot=Path(snapshot);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    if snapshot.stat().st_size>16*1024**2:raise ValueError('Snapshot byte budget')
    raw=snapshot.read_bytes();data=json.loads(raw);results=[]
    if not isinstance(data['requested'],dict) or len(data['requested'])>1000:raise ValueError('Snapshot set budget')
    for set_num,rows in sorted(data['requested'].items(),key=lambda p:(sum(r['quantity'] for r in p[1]),p[0])):
        identifier(set_num);start=time.monotonic()
        result=dict(set_num=set_num,requested_rows=len(rows),requested_instances=sum(r['quantity'] for r in rows))
        if not rows:result['status']='MISSING_INVENTORY'
        else:
            try:
                path=None
                for candidate in sorted((output/set_num).glob('BricksPractical/Praxis-*/manifest.json'),reverse=True):
                    j=json.loads(candidate.read_text())
                    if j.get('producer_sha256')!=PRODUCER_SHA:continue
                    if not j.get('complete_requested_bom') or rows_key(j['rows'])!=rows_key(rows):continue
                    if any(j['settings'].get(k)!=v for k,v in settings.items()):continue
                    valid=True
                    for plate in j['plates']:
                        name=plate['file']
                        if Path(name).name!=name:valid=False;break
                        p=candidate.parent/name
                        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=plate['actual_gcode']['sha256']:
                            valid=False;break
                    if valid:path=candidate;break
                if path is None:
                    paths=build(LocalLibrary(library,unofficial),rows,output/set_num,**settings)
                    path=Path(paths[-1]);j=json.loads(path.read_text())
                result.update(status='GENERATED',manifest=str(path),plates=len(j['plates']),generated_instances=j['generated_instances'])
            except Exception as exc:result.update(status='INCOMPLETE',error=str(exc)[:1000])
        result['seconds']=round(time.monotonic()-start,2);results.append(result)
        receipt=dict(schema='r2-practical-set-production/1',snapshot_sha256=hashlib.sha256(raw).hexdigest(),
            actual_gcode=True,physical_fit_verified=False,complete_scope=len(results)==len(data['requested']),
            all_sets_generated=all(r['status']=='GENERATED' for r in results) and len(results)==len(data['requested']),results=results)
        atomic(output/'progress.json',(json.dumps(receipt,indent=2)+'\n').encode())
        print(set_num,result['status'],result.get('error',''),flush=True)
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,required=True);parser.add_argument('--library',type=Path,required=True)
    parser.add_argument('--unofficial',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--nozzle',type=float,required=True);parser.add_argument('--layer',type=float)
    parser.add_argument('--bed',type=float,nargs=4,required=True);parser.add_argument('--max-z',type=float,required=True)
    args=parser.parse_args();profile=print_profile(args.nozzle,args.layer)
    results=run(args.snapshot,args.library,args.output,dict(bed=args.bed,nozzle=args.nozzle,
                layer_h=profile['layer_h'],max_z=args.max_z,orientation='AUTO'),args.unofficial)
    return 0 if all(r['status']=='GENERATED' for r in results) else 2


if __name__=='__main__':raise SystemExit(main())
