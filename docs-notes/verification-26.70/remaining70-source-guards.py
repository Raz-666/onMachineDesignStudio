import sys,json,hashlib,math
from pathlib import Path
sys.path[:0]=['tools']
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from r2_bricks_mesh_seams import repair
from r2_bricks_source_check import audit_mesh
from r2_bricks_source_field import field
from r2_catalog import CatalogError
records=[]
for part,z in [('32607',-1.199999),('93061',-12.040000999999998)]:
 http=LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55')
 raw,_=part_mesh(http,dict(part_num=part));proposed,certificate=repair(raw,part_num=part)
 authenticated,proof=audit_mesh(raw,certificate,part_num=part)
 delta=max(math.dist(p,q)for a,b in zip(authenticated,proposed)for p,q in zip(a,b));assert delta<=1e-12
 try:field(authenticated,z)
 except CatalogError as error:
  assert 'freie Quellkante ausserhalb' in str(error)
  records.append(dict(part_num=part,z_mm=z,independently_authenticated_source_mesh=True,producer_unlogged_roundoff_max_mm=delta,reference_rejected=True,reference_error=str(error),mesh_audit=proof,sources=http.loaded,triangles=len(raw),source_triangles_added=0,source_triangles_deleted=0,all_source_limits_unchanged=True,not_a_physical_missing_face_diagnosis=True))
 else:raise AssertionError('Previously blocked source no longer rejects; investigate before reporting')
Path('releases/remaining70-source-guards.json').write_text(json.dumps(dict(status='BLOCKED source witnesses; NOT print output',records=records,reference_calls_producer_geometry_algorithms=False,candidate_certificate_created_by_producer_then_independently_authenticated=True,substitution_or_filling_allowed=False,all_botanicals_complete=False),indent=2)+'\n')
print('PASS independently authenticated source guard replay: 32607 and 93061 remain rejected; no filling or extra tolerance')
