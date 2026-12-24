"""Inventory-only dependency query; never infer print readiness from part presence."""
import argparse
import hashlib
import json
from pathlib import Path


def dependencies(path, part_ids):
    path=Path(path)
    if path.stat().st_size>16*1024*1024:raise ValueError('Inventory snapshot budget')
    raw=path.read_bytes();snapshot=json.loads(raw)
    names=snapshot['names'];requested=snapshot['requested']
    if not part_ids or len(part_ids)!=len(set(part_ids)):raise ValueError('Choose distinct part IDs')
    hits=[]
    for set_num,rows in requested.items():
        quantities={p:sum(r['quantity'] for r in rows if r['id']==p) for p in part_ids}
        if any(quantities.values()):hits.append(dict(set_num=set_num,name=names[set_num],quantities=quantities))
    return dict(schema='r2-inventory-dependencies/1',snapshot_sha256=hashlib.sha256(raw).hexdigest(),
                catalogue_sets=len(names),inventories_available=sum(bool(v) for v in requested.values()),
                inventory_missing=[s for s in names if not requested.get(s)],
                part_ids=part_ids,dependent_set_count=len(hits),sets=hits,
                per_part={p:dict(sets=sum(r['quantities'][p]>0 for r in hits),instances=sum(r['quantities'][p] for r in hits)) for p in part_ids},
                print_readiness_inferred=False,missing_inventory_dependency_unknown=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('snapshot');parser.add_argument('part_ids',nargs='+');a=parser.parse_args()
    print(json.dumps(dependencies(a.snapshot,a.part_ids),ensure_ascii=False,indent=2))
