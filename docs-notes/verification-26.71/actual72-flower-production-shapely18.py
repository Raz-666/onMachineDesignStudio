import sys,json,hashlib
from pathlib import Path
sys.path[:0]=['tools']
import r2_bricks_gcode as gc
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from test_release49_bricks_gcode import settings
from r2_bricks_source_check import verify_plate
source=json.load(open('releases/set-proof69-orchid/6569161-1/6569161-1-proof.json'))
rows=[r for r in source['requested']if r['id']=='24866']
http=LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55')
options=dict(settings(),nozzle=.3,orientation='ORIGINAL',support_mode='MODEL',color_mode='MANUAL')
files=gc.build(http,rows,'releases/actual72-production-shapely18/original-24866',**options)
manifest=json.load(open(files[-1]));assert manifest['quantity_check']['generated_instances']==4
raw,_=part_mesh(http,rows[0]['data'])
proofs=[]
for path,plate in zip(files[:-1],manifest['plates']):
 assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==plate['gcode_sha256']
 proof=verify_plate(path,plate,manifest['parts'],{0:raw});assert json.loads(json.dumps(proof))==plate['independent_original_source_check'];proofs.append(proof)
result=dict(prototype_only=False,production_integrated=True,actual_gcode=True,complete_set=False,physical_print=False,source='6569161-1 original inventory, 24866 color25 quantity4; NOT a complete set',quantity_check=manifest['quantity_check'],parts=manifest['parts'],plates=manifest['plates'],sources=http.loaded,actual_published_bytes_rechecked=True,independent_proofs=proofs)
Path('releases/actual72-flower-production-shapely18-proof.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS PRODUCTION actual original 24866:',sum(p['checked_body_centerline_segments']for p in proofs),'whole body centerlines,',sum(p['outside_segments']for p in proofs),'outside. NOT A COMPLETE SET; INDEPENDENT STAGED GATE.',flush=True)
