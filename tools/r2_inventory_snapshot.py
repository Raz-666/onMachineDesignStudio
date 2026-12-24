#!/usr/bin/env python3
"""Fill missing frozen BOMs from explicit local Rebrickable CSV ZIPs.

Keeps every existing BOM unchanged. Expands real inventory_sets relationships,
not a guessed bundle. Empty/unpublished inventories remain missing. No network.
"""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import io
import json
import lzma
from pathlib import Path
import zipfile
from r2_catalog import identifier
from r2_practical_batch import read_snapshot

MAX_CSV=180*1024**2


def supplement(base,directory,output,source=None):
    _,data=read_snapshot(base);directory=Path(directory);inputs=[]
    def records(stem):
        path=directory/(stem+'.csv.zip')
        if path.stat().st_size>32*1024**2:raise ValueError('CSV ZIP byte budget')
        compressed=path.read_bytes()
        with zipfile.ZipFile(io.BytesIO(compressed)) as archive:
            infos=archive.infolist()
            if len(infos)!=1 or infos[0].filename!=stem+'.csv' or infos[0].file_size>MAX_CSV:raise ValueError('CSV ZIP member budget')
            digest=hashlib.sha256();count=0
            # Hash uncompressed bytes while streaming, no complete parts table in RAM.
            with archive.open(infos[0]) as stream:
                for chunk in iter(lambda:stream.read(1024**2),b''):digest.update(chunk)
            inputs.append(dict(file=path.name,compressed_sha256=hashlib.sha256(compressed).hexdigest(),
                               csv_bytes=infos[0].file_size,csv_sha256=digest.hexdigest()))
            with archive.open(infos[0]) as stream,io.TextIOWrapper(stream,encoding='utf-8-sig',newline='') as text:
                csv.field_size_limit(65536)
                for row in csv.DictReader(text):
                    count+=1
                    if count>6000000:raise ValueError('CSV row budget')
                    yield row
    selected={}
    for row in records('inventories'):
        number=row['set_num'];version=int(row['version'])
        if number not in selected or version>int(selected[number]['version']):selected[number]=row
    children=defaultdict(list)
    for row in records('inventory_sets'):
        quantity=int(row['quantity'])
        if not 1<=quantity<=100000:raise ValueError('Bundle quantity')
        children[row['inventory_id']].append((identifier(row['set_num']),quantity))
    roots=[number for number,rows in data['requested'].items()if not rows]
    needed=set();failures={};visited=set()
    def closure(number,stack=()):
        if number in stack or len(stack)>=8:raise ValueError('Cyclic/deep bundle')
        if number not in selected:raise ValueError('No inventory record')
        if number in visited:return
        visited.add(number)
        if len(visited)>4096:raise ValueError('Bundle node budget')
        inventory=selected[number]['id'];needed.add(inventory)
        for child,_ in children[inventory]:closure(child,stack+(number,))
    for number in roots:
        try:closure(number)
        except ValueError as exc:failures[number]=str(exc)
    palette={row['id']:row for row in records('colors')};parts=defaultdict(list);has_figures=set()
    for row in records('inventory_minifigs'):
        if row['inventory_id'] in needed and int(row['quantity'])>0:has_figures.add(row['inventory_id'])
    for row in records('inventory_parts'):
        inventory=row['inventory_id']
        if inventory not in needed:continue
        if row['is_spare'] not in ('True','False'):raise ValueError('Invalid spare flag')
        if row['is_spare']=='True':continue
        quantity=int(row['quantity']);ident=identifier(row['part_num']);color=row['color_id']
        if not 1<=quantity<=100000 or color not in palette:raise ValueError('Invalid part row')
        parts[inventory].append((ident,color,quantity))
    expanded={}
    def expand(number,stack=()):
        if number in stack or len(stack)>=8:raise ValueError('Cyclic/deep bundle')
        if number not in selected:raise ValueError('No inventory record')
        if number in expanded:return expanded[number]
        inventory=selected[number]['id']
        if inventory in has_figures:raise ValueError('Minifig inventory needs separate expansion')
        direct=parts[inventory];nested=children[inventory]
        if not direct and not nested:raise ValueError('Inventory has no published parts or child sets')
        result=Counter()
        for ident,color,quantity in direct:result[ident,color]+=quantity
        for child,count in nested:
            for key,quantity in expand(child,stack+(number,)).items():result[key]+=quantity*count
        if sum(result.values())>100000:raise ValueError('Expanded bundle quantity budget')
        expanded[number]=result
        return result
    added=[]
    for number in roots:
        if number in failures:continue
        try:counts=expand(number)
        except ValueError as exc:failures[number]=str(exc);continue
        rows=[]
        for (ident,color),quantity in sorted(counts.items()):
            c=palette[color]
            if c['is_trans'] not in ('True','False'):raise ValueError('Invalid palette transparency')
            rows.append(dict(id=ident,color=color,quantity=quantity,data=dict(part_num=ident,color_id=int(color),
                        color_rgb=c['rgb'],color_is_trans=c['is_trans']=='True',contributions={'set:'+number:quantity})))
        data['requested'][number]=rows;data.setdefault('inventories',{})[number]=selected[number]
        added.append(dict(set_num=number,inventory=selected[number],rows=len(rows),instances=sum(counts.values()),
                          children=[dict(set_num=c,quantity=q,inventory=selected.get(c))for c,q in children[selected[number]['id']]]))
    receipt=dict(schema='r2-inventory-supplement/1',source=source,inputs=inputs,
                 base_sha256=hashlib.sha256(Path(base).read_bytes()).hexdigest(),existing_boms_unchanged=True,added=added,
                 missing={number:failures.get(number,'No inventory')for number in roots if not data['requested'][number]})
    data['supplement']=receipt
    raw=(json.dumps(data,sort_keys=True,indent=2)+'\n').encode();Path(output).parent.mkdir(parents=True,exist_ok=True)
    Path(output).write_bytes(lzma.compress(raw,preset=9)if str(output).endswith('.xz')else raw)
    return receipt


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',type=Path,required=True)
    parser.add_argument('--csv-dir',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source',help='Factual origin, e.g. repository@revision')
    args=parser.parse_args();print(json.dumps(supplement(args.base,args.csv_dir,args.output,args.source),indent=2))


if __name__=='__main__':main()
