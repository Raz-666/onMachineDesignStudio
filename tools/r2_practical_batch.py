#!/usr/bin/env python3
"""Resume actual practical set production from an explicit frozen BOM snapshot.

No printer connection. Every generated set has a complete quantity-correct job;
missing inventories/sources remain explicitly incomplete. Outputs are local.
"""
import argparse
from collections import Counter
import hashlib
import fcntl
import lzma
import signal
import json
from pathlib import Path
import time
from r2_catalog import atomic, identifier
from r2_nozzle import print_profile
from r2_practical import build, PRODUCER_SHA, PACKAGE_SHA, cura_settings
from verify_bricks_sets import LocalLibrary


def rows_key(rows):
    return Counter((r['id'],str(r['color']),r['quantity']) for r in rows)


class ProductionStopped(InterruptedError):
    pass


def read_snapshot(path):
    path=Path(path)
    if path.stat().st_size>16*1024**2:raise ValueError('Snapshot byte budget')
    raw=path.read_bytes()
    if path.suffix=='.xz':
        decoder=lzma.LZMADecompressor(memlimit=128*1024**2);plain=decoder.decompress(raw,max_length=16*1024**2+1)
        if not decoder.eof or decoder.unused_data or len(plain)>16*1024**2:raise ValueError('Snapshot expanded budget')
    else:plain=raw
    data=json.loads(plain)
    if not isinstance(data['requested'],dict) or len(data['requested'])>1000:raise ValueError('Snapshot set budget')
    return raw,data


def reusable_job(candidate,rows,settings):
    """Reuse complete published jobs across wrapper-only releases, not blind code hashes.

    Bind engine+ALL actual slicer settings, BOM multiset, each numbered copy and
    every G-code byte. Older jobs need their retained per-plate engine requests.
    No mutation or reslicing of a verified old job; record producer separately.
    """
    try:
        if candidate.stat().st_size>16*1024**2:return None
        j=json.loads(candidate.read_text())
        if j.get('schema')!='r2-practical-production/1' or not j.get('complete_requested_bom'):return None
        if j['slicer']['package_sha256']!=PACKAGE_SHA or rows_key(j['rows'])!=rows_key(rows):return None
        if any(j['settings'].get(k)!=v for k,v in settings.items()):return None
        profile=cura_settings(j['settings'])
        fingerprint=hashlib.sha256(json.dumps(profile,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        expected=Counter((i,r['id'],str(r['color']))for i,r in enumerate(j['rows'])for _ in range(r['quantity']))
        actual=Counter();copies=set()
        for plate in j['plates']:
            name=plate['file'];file=candidate.parent/name
            if Path(name).name!=name or not file.resolve().is_relative_to(candidate.parent.resolve()):return None
            if not file.is_file() or file.stat().st_size>128*1024**2:return None
            if hashlib.sha256(file.read_bytes()).hexdigest()!=plate['actual_gcode']['sha256']:return None
            if j['slicer'].get('settings_sha256')!=fingerprint:
                request=json.loads(file.with_suffix('.request.json').read_text())
                if request.get('package_sha256')!=PACKAGE_SHA or request['settings']!=profile:return None
            for item in plate['instances']:
                row=item['row'];copy=item['row_copy'];record=j['rows'][row]
                if (type(row)is not int or row<0 or type(copy)is not int or not 1<=copy<=record['quantity'] or
                    item['part']!=record['id'] or str(item['color'])!=str(record['color']) or
                    str(item['color'])!=str(plate['requested_color']) or (row,copy)in copies):return None
                copies.add((row,copy));actual[(row,item['part'],str(item['color']))]+=1
        if actual!=expected or j['generated_instances']!=sum(expected.values()):return None
        return j
    except (OSError,ValueError,KeyError,TypeError,IndexError):return None


def run(snapshot,library,output,settings,unofficial=None,tick=lambda:None):
    snapshot=Path(snapshot);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with (output/'.production.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        return _run(snapshot,library,output,settings,unofficial,tick)


def _run(snapshot,library,output,settings,unofficial,tick):
    raw,data=read_snapshot(snapshot);results=[];stopped=False
    for set_num,rows in sorted(data['requested'].items(),key=lambda p:(sum(r['quantity'] for r in p[1]),p[0])):
        try:tick()
        except ProductionStopped:stopped=True;break
        identifier(set_num);start=time.monotonic()
        result=dict(set_num=set_num,requested_rows=len(rows),requested_instances=sum(r['quantity'] for r in rows))
        if not rows:result['status']='MISSING_INVENTORY'
        else:
            try:
                path=None
                for candidate in sorted((output/set_num).glob('BricksPractical/Praxis-*/manifest.json'),reverse=True):
                    j=reusable_job(candidate,rows,settings)
                    if j is not None:path=candidate;break
                resumed=path is not None
                if path is None:
                    paths=build(LocalLibrary(library,unofficial),rows,output/set_num,tick=tick,**settings)
                    path=Path(paths[-1]);j=json.loads(path.read_text())
                result.update(status='GENERATED',manifest=str(path),plates=len(j['plates']),generated_instances=j['generated_instances'],
                              resumed=resumed,producer_sha256=j.get('producer_sha256'),current_producer_sha256=PRODUCER_SHA)
            except ProductionStopped:stopped=True;break
            except Exception as exc:result.update(status='INCOMPLETE',error=str(exc)[:1000])
        result['seconds']=round(time.monotonic()-start,2);results.append(result)
        receipt=dict(schema='r2-practical-set-production/1',snapshot_sha256=hashlib.sha256(raw).hexdigest(),
            actual_gcode=True,physical_fit_verified=False,complete_scope=len(results)==len(data['requested']),stopped=False,
            all_sets_generated=all(r['status']=='GENERATED' for r in results) and len(results)==len(data['requested']),results=results)
        atomic(output/'progress.json',(json.dumps(receipt,indent=2)+'\n').encode())
        print(set_num,result['status'],('(reused)' if result.get('resumed')else result.get('error','')),flush=True)
    if stopped:
        receipt=dict(schema='r2-practical-set-production/1',snapshot_sha256=hashlib.sha256(raw).hexdigest(),actual_gcode=True,
                     complete_scope=False,all_sets_generated=False,stopped=True,physical_fit_verified=False,results=results)
        atomic(output/'progress.json',(json.dumps(receipt,indent=2)+'\n').encode())
        raise ProductionStopped('Set production stopped safely; completed jobs retained')
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot',type=Path,required=True);parser.add_argument('--library',type=Path,required=True)
    parser.add_argument('--unofficial',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--nozzle',type=float,required=True);parser.add_argument('--layer',type=float)
    parser.add_argument('--bed',type=float,nargs=4,required=True);parser.add_argument('--max-z',type=float,required=True)
    parser.add_argument('--stop-file',type=Path,help='Stop safely; remove this file to resume later')
    args=parser.parse_args();profile=print_profile(args.nozzle,args.layer);state={'stop':False}
    def stop_signal(signum,frame):state['stop']=True
    signal.signal(signal.SIGINT,stop_signal);signal.signal(signal.SIGTERM,stop_signal)
    def tick():
        if state['stop'] or args.stop_file and args.stop_file.exists():raise ProductionStopped('Production stop requested')
    try:
        results=run(args.snapshot,args.library,args.output,dict(bed=args.bed,nozzle=args.nozzle,
                    layer_h=profile['layer_h'],max_z=args.max_z,orientation='AUTO'),args.unofficial,tick)
    except ProductionStopped:return 130
    return 0 if all(r['status']=='GENERATED' for r in results) else 2


if __name__=='__main__':raise SystemExit(main())
