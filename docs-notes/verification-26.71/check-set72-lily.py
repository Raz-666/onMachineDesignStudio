import sys,json,hashlib,re,csv,collections
from pathlib import Path
sys.path[:0]=['tools']
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from r2_bricks_source_check import verify_plate
from r2_bricks_job import verify_plate as check_objects
root=Path('releases/set-proof72-lily/6614217-1');source=json.load(open(root/'6614217-1-proof.json'))
assert source['status']=='GENERATED'
manifest_path=next(root.rglob('manifest.json'));m=json.load(manifest_path.open());assert m['settings']['nozzle']==.3
assert m['quantity_check']['exact'] and m['quantity_check']['requested_instances']==46 and m['quantity_check']['generated_instances']==46
expected={(r['id'],str(r['color'])):r['quantity']for r in source['requested']}
assert {(r['id'],str(r['color'])):r['quantity']for r in m['parts']}==expected
http=LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55');raws={i:part_mesh(http,p['data'])[0]for i,p in enumerate(m['parts'])}
for name,entry in source['sources'].items():assert http.loaded[name]['sha256']==entry['sha256']
counts=collections.Counter();body=support=brim=objects=0;proofs=[]
for n,plate in enumerate(m['plates'],1):
 path=manifest_path.parent/plate['file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==plate['gcode_sha256']
 text=path.read_text();assert re.search(r'\bNOZZLE=0\.3(?:\s|$)',text)
 check_objects(path,plate)
 proof=verify_plate(path,plate,m['parts'],raws)
 assert json.loads(json.dumps(proof))==plate['independent_original_source_check']
 for item in plate['instances']:counts[(item['part'],str(item['color']))]+=1
 body+=proof['checked_body_centerline_segments'];support+=proof['support_segments_observed'];brim+=proof['brim_segments_observed'];objects+=proof['checked_objects']
 proofs.append(dict(file=plate['file'],gcode_sha256=plate['gcode_sha256'],**proof))
 print('PASS final actual plate',n,'/',len(m['plates']),plate['file'],proof['checked_objects'],'original objects',flush=True)
assert dict(counts)==expected and objects==46
out=dict(set_num='6614217-1',name='Micro Peace Lily',complete_original_inventory_gcode=True,original_inventory_rows=16,original_instances=46,original_ids_colors_quantities_exact=True,plates=len(m['plates']),physical_nozzle_mm=.3,nozzle_hardware_user_confirmed_possible=True,source_files_unchanged_and_hashes_rechecked=True,source_code_implementation='e0e4b5946fb2019536797b3c2e46986a70fd8c99 geometry plus .71 release stamps; final source freeze recorded with package',new_reference_proofs_match_staged_proofs=True,all_final_actual_gcode_hashes_match=True,actual_original_objects=objects,actual_whole_body_centerlines=body,actual_support_segments=support,actual_brim_segments=brim,outside_body_centerlines=0,centerline_tolerance_mm=0.,physical_print_verified=False,physical_fit_verified=False,assembly_verified=False,all_botanicals_complete=False,approved_exception=dict(part_num='53451',max_opposite_edge_gap_mm=.013,max_original_vertex_shift_mm=.0065,all_other_parts_limit_mm=.01),proofs=proofs)
Path('releases/set72-lily-independent-check.json').write_text(json.dumps(out,indent=2)+'\n');print('PASS COMPLETE INVENTORY G-CODE:',objects,'objects',body,'full body centerlines inside original reference; NOT PHYSICAL/ASSEMBLY APPROVAL',flush=True)
