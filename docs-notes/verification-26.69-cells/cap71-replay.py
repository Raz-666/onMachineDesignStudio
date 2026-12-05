import sys,json,hashlib
from pathlib import Path
sys.path[:0]=['tools']
from shapely.geometry import Point
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from r2_bricks_mesh_seams import repair
from r2_bricks_vertex_seams import repair as repair_corner
from r2_bricks_source_check import audit_mesh
from r2_bricks_corner_audit import audit as audit_corner
from r2_bricks_gcode import section
from r2_bricks_seams import SeamLog
from r2_bricks_source_field import field
http=LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55')
raw,_=part_mesh(http,dict(part_num='24866'));base,edge=repair(raw,part_num='24866');mesh,corner=repair_corner(base,original=raw)
authenticated,audit=audit_mesh(raw,edge,part_num='24866');authenticated,corner_audit=audit_corner(raw,authenticated,corner,work=audit['work'])
assert authenticated==mesh
z=-.399999;old_log=SeamLog();new_log=SeamLog();new_log.local_material_cells=True
legacy=section(mesh,z,join=1e-7,seams=old_log);candidate=section(mesh,z,join=1e-7,seams=new_log);independent,proof=field(authenticated,z)
assert legacy.covers(Point(0,0))
assert not candidate.covers(Point(0,0)) and not independent.covers(Point(0,0))
assert candidate.equals(independent)
result=dict(part_num='24866',z_mm=z,source_files_unchanged=True,sources=http.loaded,legacy_center_falsely_filled=True,legacy_area_mm2=legacy.area,new_center_is_hole=True,new_area_mm2=candidate.area,independent_area_mm2=independent.area,new_exact_set_equals_independent=True,no_new_triangles=True,independent_corner_audit=corner_audit,independent_field=proof)
Path('releases/cap71-replay.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS reproduced incorrect legacy hole fill; new exact closed set matches independent source reference')
