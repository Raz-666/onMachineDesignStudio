#!/usr/bin/env python3
"""Build the Klipper-stdlib-readable snapshot of the botanical draft BOM."""
import json
from pathlib import Path
from r2_botanical_reference import catalogue_audit

COLORS={'Schwarz':0,'Blau':1,'Grün':2,'Rot':4,'Gelb':14,'Weiß':15,
        'Beige':19,'Orange':25,'Dunkelbraun':308,'Violett':24,
        'Rosa':13,'Hellrosa':105}


def build():
    audit=catalogue_audit();variants={}
    for record in audit['records']:
        rows=[]
        for part in record['catalogue_bom']:
            ident=str(part['part_id']);label=part['color']
            rows.append(dict(id=ident,color=str(COLORS[label]),quantity=part['count'],
                             data=dict(part_num=ident,catalogue_color_name=label)))
        variants[record['plant']+'/'+record['posture']]=rows
    source=dict(record['source']);source.pop('catalogue_calls_plant_adapted',None)
    return dict(schema='r2-botanical-draft-bom/1',variants=variants,
                provenance=dict(source=source,original_inventory_verified=False,
                                notice='Draft catalogue, not an official original-set inventory'))


if __name__=='__main__':
    path=Path(__file__).resolve().with_name('r2_botanical_catalog_data.json')
    path.write_text(json.dumps(build(),ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n',encoding='utf8')
    print(path)
