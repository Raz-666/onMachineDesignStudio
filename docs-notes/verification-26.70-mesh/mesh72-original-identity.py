import importlib.util,subprocess,sys,json,math
from pathlib import Path
sys.path.insert(0,'tools')
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from r2_bricks_mesh_seams import repair
from r2_bricks_source_check import audit_mesh
oldroot=Path('releases/mesh72-baseline');oldroot.mkdir(exist_ok=True)
mods=[]
for i,name in enumerate(['r2_bricks_mesh_seams','r2_bricks_source_check']):
 path=oldroot/(name+'.py');path.write_bytes(subprocess.check_output(['git','show','dd83f1e:tools/'+name+'.py']))
 spec=importlib.util.spec_from_file_location('baseline_'+name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);mods.append(module)
rows=[]
for part in ['32607','93061','24866','30093','53451']:
 http=LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55');raw,_=part_mesh(http,dict(part_num=part))
 comparisons=[]
 for label,producer,reference in [('26.70',mods[0].repair,mods[1].audit_mesh),('new',repair,audit_mesh)]:
  candidate,certificate=producer(raw,part_num=part);authenticated,proof=reference(raw,certificate,part_num=part)
  mismatches=[dict(triangle=i,vertex=j,candidate=list(p),reference=list(q),distance_mm=math.dist(p,q))for i,(a,b)in enumerate(zip(candidate,authenticated))for j,(p,q)in enumerate(zip(a,b))if tuple(p)!=tuple(q)]
  changed={tuple(p)for a,b in zip(raw,candidate)for p,q in zip(a,b)if tuple(p)!=tuple(q)}
  logged={tuple(r['from_mm'])for r in certificate['vertex_corrections']}
  if label=='new':assert not mismatches and changed==logged
  comparisons.append(dict(version=label,triangles=len(raw),mismatched_triangle_vertices=len(mismatches),maximum_producer_reference_distance_mm=max((r['distance_mm']for r in mismatches),default=0.),changed_source_vertices=len(changed),logged_source_vertices=len(logged),unlogged_changed_source_vertices=len(changed-logged),max_actual_vertex_shift_mm=certificate['max_vertex_shift_mm'],audit=proof,examples=mismatches[:5]))
 rows.append(dict(part_num=part,source_hashes=http.loaded,results=comparisons))
 print(part,[(r['version'],r['mismatched_triangle_vertices'],r['unlogged_changed_source_vertices'])for r in comparisons],flush=True)
Path('releases/mesh72-original-identity.json').write_text(json.dumps(dict(baseline_ref='dd83f1ef8c1533ec545bc6c9c110fd71a2543c85',source_geometry_limits_unchanged=True,triangles_added=0,triangles_deleted=0,physical_print=False,records=rows),indent=2)+'\n')
