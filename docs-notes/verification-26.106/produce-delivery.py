"""Produce deliverable jobs from supplied sources on explicitly stated sample bed."""
import json,sys
from pathlib import Path
sys.path.insert(0,'tools')
from r2_practical import build,minifig_rows,SOURCES
from verify_bricks_sets import LocalLibrary
out=Path('releases/practical106/delivery');out.mkdir(parents=True,exist_ok=True)
summary=[]
for n in (.2,.4,.6):
 rows=[dict(id=k,color='2',quantity=1,data=dict(part_num=k))for k in SOURCES]
 files=build(None,rows,out/('SuppliedParts-Nozzle-'+str(n)),bed=[0,0,220,220],nozzle=n,
             layer_h=.12 if n==.2 else .2,max_z=250)
 summary.append(dict(name='supplied-parts',nozzle=n,manifest=files[-1]))
 print(files[-1],flush=True)
files=build(None,minifig_rows(),out/'Minifig-LP-Nozzle-0.2',bed=[0,0,220,220],nozzle=.2,layer_h=.12,max_z=250)
summary.append(dict(name='minifig',nozzle=.2,manifest=files[-1]));print(files[-1],flush=True)
rows=json.load(open('docs-notes/verification-26.63-work/all-61-inventory-requests.json'))['requested']['6569161-1']
files=build(LocalLibrary('.cache/practical106/ldraw/ldraw','.cache/practical106/unofficial'),rows,
             out/'MicroOrchid-6569161-1-Nozzle-0.2',bed=[0,0,220,220],nozzle=.2,layer_h=.12,max_z=250,orientation='AUTO')
summary.append(dict(name='Micro Orchid 6569161-1',nozzle=.2,manifest=files[-1]));print(files[-1],flush=True)
(out/'jobs.json').write_text(json.dumps(summary,indent=2)+'\n')
