"""Quantity-correct original-source Bricks plates. Model output, never G-code.

Every BOM instance is placed at source scale. No invented assembly transforms,
no resizing/clutch alteration, no automatic watertightness/printability claim.
"""
from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
from r2_catalog import CatalogError, atomic, version_dir
from r2_plate_layout import pack_rectangles

MAX_INSTANCES=512
MAX_PLATE_TRIANGLES=50000
MAX_SOURCE_TRIANGLES=60000
MAX_INSTANCE_TRIANGLES=300000


def build_plates(http, basket, output, bed, tick=lambda:None):
    from lego_rebrickable_ldraw_catalog import part_mesh, write_obj
    rows=deepcopy(basket)
    if not rows or sum(int(r['quantity']) for r in rows)>MAX_INSTANCES:
        raise CatalogError('Empty list or more than 512 instances')
    meshes=[];instances=[];total_triangles=0;source_triangles=0
    for index,row in enumerate(rows):
        tick()
        if isinstance(row['quantity'],bool) or int(row['quantity'])!=row['quantity'] or int(row['quantity'])<1:
            raise CatalogError('Invalid part quantity')
        mesh,provenance=part_mesh(http,row['data'],tick)
        if not mesh or len(mesh)>MAX_PLATE_TRIANGLES:raise CatalogError('Invalid or oversized part mesh')
        total_triangles+=len(mesh)*int(row['quantity']);source_triangles+=len(mesh)
        if total_triangles>MAX_INSTANCE_TRIANGLES or source_triangles>MAX_SOURCE_TRIANGLES:raise CatalogError('Instance mesh budget exceeded')
        points=[p for tri in mesh for p in tri]
        lo=tuple(min(p[i] for p in points) for i in range(3))
        hi=tuple(max(p[i] for p in points) for i in range(3))
        if any(not math.isfinite(v) for v in (*lo,*hi)) or any(hi[i]-lo[i]<=0 for i in range(3)):
            raise CatalogError('Part has no three-dimensional extent')
        row.update(geometry=provenance,source_bounds_mm=[lo,hi])
        meshes.append(mesh)
        for copy in range(int(row['quantity'])):
            instances.append(dict(row=index,copy=copy+1,width=hi[0]-lo[0]+4,height=hi[1]-lo[1]+4))
    # Pack as many whole instances as fit per plate; never drop a quantity.
    plates=[]
    for instance in sorted(instances,key=lambda i:(-i['width']*i['height'],i['row'],i['copy'])):
        tick()
        for plate in plates:
            if sum(len(meshes[i['row']]) for i in plate)+len(meshes[instance['row']])>MAX_PLATE_TRIANGLES:continue
            try:pack_rectangles([(i['width'],i['height']) for i in plate+[instance]],bed)
            except ValueError:continue
            plate.append(instance);break
        else:
            pack_rectangles([(instance['width'],instance['height'])],bed) # oversized part rejects, never scale
            plates.append([instance])
    target=version_dir(output,'BricksPlates')
    try:
        manifest=dict(schema='r2-bricks-plates/1',parts=rows,bed_mm=list(bed),
                      model_only=True,print_ready=False,assembly_verified=False,
                      adhesion_reservation_mm=2,gap_mm=2,plates=[],instances=len(instances),
                      warning='Original surfaces at source scale; orient/check watertightness/support/slice separately. Not an assembled set.')
        files=[]
        for number,plate in enumerate(plates,1):
            tick();placed=pack_rectangles([(i['width'],i['height']) for i in plate],bed)
            triangles=[];entries=[]
            for instance,pos in zip(plate,placed):
                tick();row=rows[instance['row']];lo,hi=row['source_bounds_mm']
                for tri_index,tri in enumerate(meshes[instance['row']]):
                    if tri_index%2048==0:tick()
                    transformed=[]
                    for x,y,z in tri:
                        x-=lo[0];y-=lo[1];z-=lo[2]
                        if pos['rotated']:x,y=hi[1]-lo[1]-y,x
                        transformed.append((x+pos['x']+2,y+pos['y']+2,z))
                    triangles.append(transformed)
                entries.append(dict(part=row['id'],color=row['color'],copy=instance['copy'],placement=pos))
            path=target/('Plate-%03d.obj'%number);write_obj(path,triangles);files.append(str(path))
            manifest['plates'].append(dict(file=path.name,instances=entries,triangles=len(triangles)))
        atomic(target/'manifest.json',(json.dumps(manifest,indent=2)+'\n').encode())
        files.append(str(target/'manifest.json'))
        return files
    except BaseException:
        shutil.rmtree(target)
        raise
