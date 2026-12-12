"""Independent BFC material-side reference for original-source sections.

Does NOT call the producer section, interface resolver, winding union, mesh
repair or path planner. Canonically cut original triangles (after separately
AUDITED numerical seam certificates), node EXISTING edges, and select bounded
cells with actual material-left source incidence. Recheck EVERY final boundary
against net positive directed source incidence. Every input trace must remain
covered; no free outside rim or invented closure is accepted.

One-direction winding is not a solid classifier for non-balanced internal
source sheets: a distant internal edge can change its answer. This reference
uses local face incidence, not a more permissive winding threshold.
"""
import math,operator,collections
from r2_catalog import CatalogError
MAX_TRIANGLES=20000
MAX_EDGES=2048
MAX_ARRANGEMENT=2000000
MAX_ENDS=128
MAX_FACES=2048
MAX_WORK=2000000

from shapely.geometry import LineString,Point,Polygon,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union,polygonize_full
from shapely.strtree import STRtree

def field(mesh,z,tick=lambda:None):
 work=0
 def charge(n=1):
  nonlocal work
  work+=n
  if work>MAX_WORK:raise CatalogError('Bricks: Quellenreferenz-Arbeitsbudget ueberschritten')
  if work%128==0:tick()
 tick()
 if not math.isfinite(z)or abs(z)>10000:raise CatalogError('Bricks: ungueltige Referenz-Schichtebene')
 if len(mesh)>MAX_TRIANGLES:raise CatalogError('Bricks: Quellenreferenz-Dreiecksbudget ueberschritten')
 segments=[]
 for tri in mesh:
  charge()
  if len(tri)!=3 or any(len(p)!=3 or any(not math.isfinite(v)or abs(v)>10000 for v in p)for p in tri):
   raise CatalogError('Bricks: ungueltige Referenz-Dreieckskoordinaten')
  hits=[]
  for a,b in zip(tri,tri[1:]+tri[:1]):
   if (a[2]<=z<b[2])or(b[2]<=z<a[2]):
    if tuple(a)>tuple(b):a,b=b,a
    t=(z-a[2])/(b[2]-a[2]);hits.append(tuple(a[k]+t*(b[k]-a[k])for k in(0,1)))
  if len(hits)!=2 or hits[0]==hits[1]:continue
  u=[tri[1][i]-tri[0][i]for i in range(3)];v=[tri[2][i]-tri[0][i]for i in range(3)]
  nx=u[1]*v[2]-u[2]*v[1];ny=u[2]*v[0]-u[0]*v[2];a,b=hits
  if nx==ny==0:continue # Zero-area source sheets cannot establish solid material.
  if (b[0]-a[0])*(-ny)+(b[1]-a[1])*nx<0:a,b=b,a
  segments.append((a,b))
 if len(segments)>MAX_EDGES or len(segments)**2>MAX_ARRANGEMENT:
  raise CatalogError('Bricks: Quellenreferenz-Knotenbudget ueberschritten')
 if not segments:return Polygon(),dict(segments=0,faces=0,arithmetic=[],work=work)
 scale=max((abs(v)for e in segments for p in e for v in p),default=1);eps=64*math.ulp(max(1.,scale))
 balance=collections.Counter()
 for a,b in segments:balance[a]+=1;balance[b]-=1
 ends=[p for p,v in balance.items()if abs(v)==1]
 if len(ends)>MAX_ENDS:raise CatalogError('Bricks: Quellenreferenz-Endenbudget ueberschritten')
 charge(len(ends)**2)
 choices={p:[q for q in ends if balance[q]==-balance[p]and 0<math.dist(p,q)<=eps]for p in ends}
 mapping={};arithmetic=[]
 for p in ends:
  if p in mapping or len(choices[p])!=1:continue
  q=choices[p][0]
  if choices[q]!=[p]:continue
  if (p,q)in segments or(q,p)in segments:raise CatalogError('Bricks: Referenznaht wuerde Quellkante loeschen')
  mid=tuple((x+y)/2 for x,y in zip(p,q));mapping[p]=mid;mapping[q]=mid;arithmetic.append((p,q,mid))
 old_segments=segments
 segments=[(mapping.get(a,a),mapping.get(b,b))for a,b in segments]
 if any(a!=b and c==d for(a,b),(c,d)in zip(old_segments,segments)):
  raise CatalogError('Bricks: Referenznaht wuerde Quellkante loeschen')
 for i,(old,new)in enumerate(zip(old_segments,segments)):
  if old==new:continue
  for j,(other_old,other_new)in enumerate(zip(old_segments,segments)):
   charge()
   if i==j or set(new)&set(other_new):continue
   if LineString(new).intersects(LineString(other_new))and not LineString(old).intersects(LineString(other_old)):
    raise CatalogError('Bricks: Referenznaht erzeugt fremde Kreuzung')
 lines=[LineString(e)for e in segments];noded=unary_union(lines);faces,cuts,dangles,invalid=polygonize_full(noded)
 if not invalid.is_empty:raise CatalogError('Bricks: ungueltige Referenz-Quellkanten')
 tree=STRtree(lines);lookup={id(s):i for i,s in enumerate(lines)}
 def sign(a,b):
  count=0
  tick()
  for hit in tree.query(box(min(a[0],b[0])-eps,min(a[1],b[1])-eps,max(a[0],b[0])+eps,max(a[1],b[1])+eps)):
   charge()
   try:i=operator.index(hit)
   except TypeError:
    if id(hit)not in lookup:raise CatalogError('Bricks: unbekannte Referenz-Indexgeometrie')
    i=lookup[id(hit)]
   if not 0<=i<len(lines):raise CatalogError('Bricks: ungueltiger Referenz-Index')
   p,q=segments[i];line=lines[i]
   if max(line.distance(Point(a)),line.distance(Point(b)))>eps:continue
   dot=(q[0]-p[0])*(b[0]-a[0])+(q[1]-p[1])*(b[1]-a[1])
   if dot:count+=1 if dot>0 else -1
  return count
 if len(faces.geoms)>MAX_FACES:raise CatalogError('Bricks: Quellenreferenz-Flaechenbudget ueberschritten')
 positive=[]
 for face in faces.geoms:
  face=orient(face,1.);signs=[sign(a,b)for ring in(face.exterior,*face.interiors)for a,b in zip(ring.coords,ring.coords[1:])]
  if any(s>0 for s in signs):positive.append(face)
 result=unary_union(positive)
 for face in ([result]if result.geom_type=='Polygon'else result.geoms):
  if face.is_empty:continue
  face=orient(face,1.)
  for ring in(face.exterior,*face.interiors):
   for a,b in zip(ring.coords,ring.coords[1:]):
    if sign(a,b)<=0:raise CatalogError('Bricks: Referenzgrenze ohne positive Quellkante')
 if not result.covers(noded):
  from r2_bricks_diagnostics import SourceTraceError
  raise SourceTraceError('Bricks: freie Quellkante ausserhalb bewiesenen Materials',
      stage='independent_source_free_trace',z_mm=z,phase='independent-source',trace=noded,material=result)
 return result,dict(segments=len(segments),faces=len(faces.geoms),arithmetic=arithmetic,work=work,cuts=cuts.length,dangles=dangles.length,eps=eps)

