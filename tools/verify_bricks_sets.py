#!/usr/bin/env python3
"""Offline developer verification of COMPLETE CSV set inventories -> real G-code.

Explicit local inputs only; no printer access, no network or guessed LDraw
aliases. Not a runtime catalogue replacement. A mirror CSV is not a live API
acceptance. Missing exact-number geometry remains BLOCKED, never substituted.
Foreign source files/print files stay in the caller's untracked output/cache.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from r2_catalog import CatalogError,identifier,atomic
import r2_bricks_gcode as g
from r2_bricks_job import BricksJobError

MAX_CSV_BYTES=200*1024*1024
MAX_CSV_ROWS=3000000


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def read_inventories(inventories,colors,part_files,set_nums):
    paths=[Path(inventories),Path(colors)]+[Path(p) for p in part_files]
    if len({p.resolve() for p in paths})!=len(paths):raise CatalogError('Repeated CSV input file')
    if sum(p.stat().st_size for p in paths)>MAX_CSV_BYTES:raise CatalogError('CSV byte budget exceeded')
    csv.field_size_limit(65536);selected={};palette={};rows={s:[] for s in set_nums};seen=0
    def records(path):
        nonlocal seen
        with Path(path).open(newline='',encoding='utf-8-sig') as stream:
            for row in csv.DictReader(stream):
                seen+=1
                if seen>MAX_CSV_ROWS:raise CatalogError('CSV row budget exceeded')
                yield row
    for row in records(inventories):
        s=row['set_num']
        if s in rows and (s not in selected or int(row['version'])>int(selected[s]['version'])):selected[s]=row
    for row in records(colors):palette[row['id']]=row
    ids={row['id']:s for s,row in selected.items()};part_keys=set()
    if len(ids)!=len(selected):raise CatalogError('Inventory ID assigned to multiple sets')
    for path in part_files:
        for row in records(path):
            s=ids.get(row['inventory_id'])
            if s is None:continue
            if row['is_spare'] not in ('True','False'):raise CatalogError('Unknown spare flag')
            if row['is_spare']=='True':continue
            key=(row['inventory_id'],row['part_num'],row['color_id'])
            if key in part_keys:raise CatalogError('Duplicate inventory part/color row')
            part_keys.add(key)
            ident=identifier(row['part_num']);color=row['color_id'];c=palette[color];quantity=int(row['quantity'])
            if quantity<1 or quantity>100000 or not color.isascii() or not color.isdecimal():raise CatalogError('Invalid original quantity/color')
            if c['is_trans'] not in ('True','False'):raise CatalogError('Unknown transparency flag')
            rows[s].append(dict(id=ident,color=color,quantity=quantity,data=dict(part_num=ident,color_id=int(color),
                color_rgb=c['rgb'],color_is_trans=c['is_trans']=='True',contributions={'set:'+s:quantity})))
    return selected,rows,[dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in paths]


class LocalLibrary:
    def __init__(self,root,unofficial=None):
        self.root=Path(root).resolve();self.unofficial=Path(unofficial).resolve() if unofficial else None
        self.loaded={};self.tick=lambda:None
    def json(self,url,force=False):return {} # normal exact-number fallback, NOT an invented API mapping
    def get(self,url,force=False,missing=False):
        base='https://library.ldraw.org/library/official/'
        root=self.root;tier='official'
        if url.startswith('https://library.ldraw.org/library/unofficial/'):
            base='https://library.ldraw.org/library/unofficial/';root=self.unofficial;tier='unofficial'
            if root is None:
                if missing:return None
                raise CatalogError('No unofficial source directory provided')
        if not url.startswith(base):raise CatalogError('Unexpected source host')
        rel=url[len(base):];p=(root/rel).resolve()
        if not p.is_relative_to(root):raise CatalogError('Source path escapes library')
        if not p.is_file():
            if missing:return None
            raise CatalogError('Original source absent: '+rel)
        data=p.read_bytes();self.loaded[(tier+'/' if tier=='unofficial' else '')+rel]=dict(sha256=hashlib.sha256(data).hexdigest(),bytes=len(data))
        return data


def verify(set_nums,inventories,colors,part_files,library,output,settings,revision='unspecified',unofficial=None):
    out=Path(output)
    if out.exists():raise CatalogError('Verification output exists - use a NEW directory')
    set_nums=[identifier(s) for s in set_nums]
    if not 1<=len(set_nums)<=256 or len(set_nums)!=len(set(set_nums)):raise CatalogError('Invalid set selection')
    selected,rows,inputs=read_inventories(inventories,colors,part_files,set_nums)
    out.mkdir(parents=True);proofs=[]
    for s in set_nums:
        http=LocalLibrary(library,unofficial);basket=rows[s]
        result=dict(set_num=s,inventory=selected.get(s),requested=basket,
            requested_instances=sum(r['quantity'] for r in basket),requested_rows=len(basket),
            physical_print=False,live_api_acceptance=False,exact_number_ldraw_lookup=True,
            library_revision_supplied_by_verifier=revision,local_source_hashes_verified_only=True,csv_inputs=inputs)
        if not basket:result.update(status='MISSING_INVENTORY',actual_gcode=False)
        else:
            try:
                # This developer verifier certifies complete original inventory,
                # not ordinary user-requested partial or empty printing jobs.
                files=g.build(http,basket,out/s,allow_partial=False,**settings)
                result.update(status='GENERATED',actual_gcode=True,manifest=json.loads(Path(files[-1]).read_text()))
            except BricksJobError as error:
                result.update(status='BLOCKED',actual_gcode=False,report=json.loads(Path(error.report).read_text()))
            result['sources']=http.loaded
        (out/(s+'-proof.json')).write_text(json.dumps(result,indent=2)+'\n');proofs.append(result)
        print(s,result['status'],result['requested_rows'],'positions',result['requested_instances'],'instances',flush=True)
    return proofs


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('inventories','colors','library','output'):p.add_argument('--'+name,required=True)
    p.add_argument('--inventory-parts',nargs='+',required=True)
    selection=p.add_mutually_exclusive_group(required=True)
    selection.add_argument('--sets',nargs='+')
    selection.add_argument('--all-botanicals',action='store_true')
    p.add_argument('--sets-csv');p.add_argument('--themes-csv')
    p.add_argument('--scope-only',action='store_true')
    p.add_argument('--library-revision',default='unspecified');p.add_argument('--unofficial-library')
    a=p.parse_args()
    scope=None
    if a.all_botanicals:
        if not a.sets_csv or not a.themes_csv:p.error('--all-botanicals needs --sets-csv and --themes-csv')
        from r2_botanicals_scope import discover
        scope=discover(a.sets_csv,a.themes_csv)
        a.sets=[row['set_num']for row in scope['sets']]
        _,rows,_=read_inventories(a.inventories,a.colors,a.inventory_parts,a.sets)
        for row in scope['sets']:
            basket=rows[row['set_num']]
            row.update(requested_rows=len(basket),requested_instances=sum(r['quantity']for r in basket),
                       status='NOT_VERIFIED' if basket else 'MISSING_INVENTORY')
        scope['sets_with_inventory']=sum(bool(rows[s])for s in a.sets)
        if a.scope_only:
            out=Path(a.output)
            if out.exists():raise CatalogError('Scope output exists - use a NEW path')
            atomic(out,(json.dumps(scope,indent=2)+'\n').encode())
            print(scope['set_count'],'sets,',scope['sets_with_inventory'],'with inventory, 0 verified')
            return 2
    elif a.scope_only:p.error('--scope-only requires --all-botanicals')
    # Developer reference envelope, NOT a printer configuration/test Go.
    settings=dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=250.,max_velocity=120.,max_accel=1500.,
                  filament=1.75,orientation='AUTO',support_mode='MODEL',color_mode='MANUAL')
    results=verify(a.sets,a.inventories,a.colors,a.inventory_parts,a.library,a.output,settings,a.library_revision,a.unofficial_library)
    if scope is not None:
        by_id={r['set_num']:r for r in results}
        for row in scope['sets']:
            result=by_id[row['set_num']]
            row.update(status=result['status'],actual_gcode=result['actual_gcode'])
        scope['fully_verified_sets']=0 # G-code generation alone is NOT full source/assembly/physical approval.
        scope['gcode_generated_sets']=sum(r['status']=='GENERATED'for r in results)
        atomic(Path(a.output)/'botanicals-scope.json',(json.dumps(scope,indent=2)+'\n').encode())
    return 0 if all(r['status']=='GENERATED' for r in results) else 2


if __name__=='__main__':raise SystemExit(main())
