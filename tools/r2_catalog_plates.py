"""Quantity-correct original-source Bricks plates. Model output, never G-code.

3MF keeps mesh objects/instances and source face colors. Every BOM instance is placed at source scale. No invented assembly transforms,
no resizing/clutch alteration, no automatic watertightness/printability claim.
"""
from copy import deepcopy
import json
import math
from pathlib import Path
import shutil
from r2_catalog import CatalogError, atomic, version_dir
from r2_plate_layout import pack_rectangles
from r2_brick_mesh_audit import audit_mesh
from r2_bricks_3mf import write_plate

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
        if provenance.get('texture_mapping_present') and not provenance.get('texture_mapping_supported'):
            raise CatalogError('Textured LDraw part needs a texture-aware exporter - no decoration discarded')
        if not mesh or len(mesh)>MAX_PLATE_TRIANGLES:raise CatalogError('Invalid or oversized part mesh')
        total_triangles+=len(mesh)*int(row['quantity']);source_triangles+=len(mesh)
        if total_triangles>MAX_INSTANCE_TRIANGLES or source_triangles>MAX_SOURCE_TRIANGLES:raise CatalogError('Instance mesh budget exceeded')
        points=[p for tri in mesh for p in tri]
        lo=tuple(min(p[i] for p in points) for i in range(3))
        hi=tuple(max(p[i] for p in points) for i in range(3))
        if any(not math.isfinite(v) for v in (*lo,*hi)) or any(hi[i]-lo[i]<=0 for i in range(3)):
            raise CatalogError('Part has no three-dimensional extent')
        diagnostic=audit_mesh(mesh,tick)
        row.update(geometry=provenance,source_bounds_mm=[lo,hi],surface_audit=diagnostic)
        meshes.append(mesh)
        for copy in range(int(row['quantity'])):
            instances.append(dict(row=index,copy=copy+1,width=hi[0]-lo[0]+4,height=hi[1]-lo[1]+4))
    from r2_ldraw_texture import prepare
    texture_assets=prepare(http,rows,tick)
    # Pack as many whole instances as fit per plate; never drop a quantity.
    plates=[]
    for instance in sorted(instances,key=lambda i:(-i['width']*i['height'],i['row'],i['copy'])):
        tick()
        for plate in plates:
            if str(rows[plate[0]['row']]['color'])!=str(rows[instance['row']]['color']):continue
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
                      separate_target_colors=True,mesh_repairs_applied=False,
                      texture_appearance_retained=bool(texture_assets),
                      texture_is_physical_material_assignment=False,
                      color_namespace='Rebrickable IDs (not LDraw color codes)',
                      print_strategy_verified=False,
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
            model=target/('Plate-%03d.3mf'%number)
            package=write_plate(model,rows,meshes,plate,placed,tick,texture_assets);files.append(str(model))
            manifest['plates'].append(dict(file=path.name,model_3mf=package,
                target_color=str(rows[plate[0]['row']]['color']),instances=entries,triangles=len(triangles)))
        warnings=sum(not r['surface_audit']['single_positive_shell_candidate'] for r in rows)
        manifest['topology_summary']=dict(unique_part_color_rows=len(rows),rows_needing_surface_review=warnings,
            caution='Exact edge diagnostics can also flag unmerged source T-junctions. Even zero warnings is not print certification.')
        text=['R2 BRICKS: ORIGINAL-SOURCE PLATES / MODEL ONLY',
              'Open each Plate-NNN.3mf as a project with all build instances, at 100 percent / millimeters.',
              'Do not auto-center/scale each part separately. Compare placements, counts and bounds against manifest.json.',
              'OBJ is a flattened geometry fallback only; it does not retain per-instance or per-face colors.',
              'Each plate groups one requested Rebrickable color. Fixed LDraw face colors can still require multiple materials.',
              'Unknown RGB is unassigned, never guessed. RGB is a preview color, not a filament identity.',
              'PLANAR PNG decoration is 3MF appearance, NOT filament/tool assignment or a multicolor print plan.',
              'Your importer must support the 3MF Materials extension. Check decoration orientation and colors visually.',
              'Inspect/repair in a separate copy if needed, choose part-specific orientation/supports, then slice with the printer profile.',
              'Reserve 1-2mm contacting brim and slow first layer; manifest clearance alone is NOT an extruded brim.',
              'Surface diagnostic rows needing review: %d / %d. Self-intersections and vertex manifoldness are NOT checked.'%(warnings,len(rows)),
              'Original assembly, clutch fit and print readiness are NOT verified. No G-code or automatic print start.','']
        for number,plate in enumerate(manifest['plates'],1):
            text.append('Plate %03d: target RB color %s, %d instances, %d triangles; import %s'%(number,plate['target_color'],len(plate['instances']),plate['triangles'],plate['model_3mf']['file']))
        readme=target/'README.txt';atomic(readme,('\n'.join(text)+'\n').encode());files.append(str(readme))
        atomic(target/'manifest.json',(json.dumps(manifest,indent=2)+'\n').encode())
        files.append(str(target/'manifest.json'))
        return files
    except BaseException:
        shutil.rmtree(target)
        raise
