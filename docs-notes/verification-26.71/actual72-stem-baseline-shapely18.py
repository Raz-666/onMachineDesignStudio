import sys,json,hashlib
from pathlib import Path
sys.path[:0]=['releases/mesh72-baseline','tools']
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from test_release49_bricks_gcode import settings
from r2_bricks_gcode import build
from r2_bricks_source_check import verify_plate
source=json.load(open('releases/set-proof69-orchid/6569161-1/6569161-1-proof.json'))
rows=[r for r in source['requested']if r['id']=='30093']
http=LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55')
options=dict(settings(),nozzle=.3,orientation='ORIGINAL',support_mode='MODEL',color_mode='MANUAL')
files=build(http,rows,'releases/actual72-production-baseline-shapely18/original-30093',**options)
manifest=json.load(open(files[-1]));assert manifest['quantity_check']['generated_instances']==1
raw,_=part_mesh(http,rows[0]['data'])
for path,plate in zip(files[:-1],manifest['plates']):
 assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==plate['gcode_sha256']
 proof=verify_plate(path,plate,manifest['parts'],{0:raw})
 if 'independent_original_source_check'in plate:assert json.loads(json.dumps(proof))==plate['independent_original_source_check']
result=dict(actual_gcode=True,complete_set=False,physical_print=False,source='6569161-1 original inventory, 30093 color288 quantity1; NOT a complete set',quantity_check=manifest['quantity_check'],parts=manifest['parts'],plates=manifest['plates'],sources=http.loaded,actual_published_bytes_rechecked=True,independent_proof=proof)
Path('releases/actual72-stem-baseline-shapely18-proof.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS actual original 30093:',proof['checked_body_centerline_segments'],'whole body centerlines,',proof['outside_segments'],'outside,',len(proof['source_fields']),'source fields. NOT A COMPLETE SET.',flush=True)
