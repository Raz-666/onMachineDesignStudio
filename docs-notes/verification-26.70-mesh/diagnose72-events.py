import sys,json,math,collections
from pathlib import Path
sys.path.insert(0,'tools')
from shapely.geometry import LineString
from shapely.ops import unary_union,polygonize_full
out=[]
for label in ['32607-ORIGINAL','93061-ORIGINAL','93061-Z_NEG']:
 d=json.loads(Path('releases/probe72',label+'.json').read_text());mesh=d['mesh'];z=d['z_mm'];all_edges=[]
 for ti,tri in enumerate(mesh):
  hits=[]
  for a,b in zip(tri,tri[1:]+tri[:1]):
   if(a[2]<=z<b[2])or(b[2]<=z<a[2]):
    a,b=sorted((tuple(a),tuple(b)));t=(z-a[2])/(b[2]-a[2]);p=tuple(a[k]+t*(b[k]-a[k])for k in(0,1));hits.append((p,a,b,t))
  if len(hits)==2 and hits[0][0]!=hits[1][0]:all_edges.append((ti,hits))
 counts=collections.Counter(p for _,hits in all_edges for p,a,b,t in hits)
 ends=[p for p,n in counts.items()if n%2]
 print('\nLABEL',label,'z',z,'ENDS',len(ends))
 for p in ends:
  print('POINT',p)
  for ti,hits in all_edges:
   for q,a,b,t in hits:
    if q==p:print(' TRI',ti,mesh[ti],'INTERSECT_EDGE',a,b,'t',t)
 out.append(dict(label=label,z_mm=z,unpaired_cut_endpoints=[dict(point=p,source=[dict(triangle=ti,mesh=mesh[ti],source_edge=[a,b],parameter=t)for ti,hits in all_edges for q,a,b,t in hits if q==p])for p in ends]))
Path('releases/diagnose72-events.json').write_text(json.dumps(out,indent=2)+'\n')
