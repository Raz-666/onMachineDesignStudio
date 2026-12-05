import sys,json,math
from pathlib import Path
sys.path.insert(0,'tools')
from shapely import wkb
from shapely.geometry import LineString
import shapely
from r2_bricks_support_hatch import paths
from r2_bricks_support_model import _model_start
from r2_bricks_support import paths_for
from r2_bricks_gcode import lines
p=json.loads(Path('releases/probe73-mask/failure.json').read_text());mask=wkb.loads(p['mask_wkb'],hex=True);previous=wkb.loads(p['previous_wkb'],hex=True);base=wkb.loads(p['base_wkb'],hex=True);w=p['width'];walls,fill=paths_for(mask,w,p['vertical']);core=mask.buffer(-w*1.35,join_style=2);center=mask.buffer(-w/2,join_style=2)
print('Shapely',shapely.__version__,'mask',mask.area,mask.is_valid,'core',core.area,core.is_valid,'center',center.area,center.is_valid,'core outside center',core.difference(center).area,'fill',len(fill))
for i,path in enumerate(fill):
 line=LineString(path);missing=line.difference(center.buffer(1e-8))
 if missing.length>1e-8:print('BAD fill',i,path,'outside center',missing.length,missing.wkt,'outside source bead',line.buffer(w/2).difference(mask.buffer(.0001)).area)
try:
 result=paths(mask,w,p['vertical'],previous,base,p['h'],p['n'],lambda:None,_model_start);print('PASS',result[2:])
except Exception as e:print('FAIL',type(e).__name__,str(e))
