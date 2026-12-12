import sys,json,math,collections
from pathlib import Path
sys.path.insert(0,'tools')
from verify_bricks_sets import LocalLibrary
from lego_rebrickable_ldraw_catalog import part_mesh
from r2_bricks_mesh_seams import repair
from r2_bricks_vertex_seams import repair as corner

def chains(mesh,limit=.01):
 balance=collections.Counter()
 for tri in mesh:
  for a,b in zip(tri,tri[1:]+tri[:1]):
   a,b=tuple(a),tuple(b)
   if a!=b:balance[tuple(sorted((a,b)))]+=1 if a<b else -1
 edges=[(a,b)if v==1 else(b,a)for(a,b),v in balance.items()if abs(v)==1]
 adjacency=collections.defaultdict(list)
 for a,b in edges:adjacency[a].append(b)
 candidates=[];work=0
 for a,b in edges:
  u=tuple(y-x for x,y in zip(a,b));ll=sum(x*x for x in u)
  def project(p):
   t=sum((v-x)*w for v,x,w in zip(p,a,u))/ll;q=tuple(x+t*w for x,w in zip(a,u));return t,q,math.dist(p,q)
  paths=[];todo=[(b,[b],1.)]
  while todo:
   p,path,t=todo.pop()
   for q in adjacency[p]:
    work+=1
    if work>2000000:raise RuntimeError('budget')
    s,proj,gap=project(q)
    if gap>limit or not 0<=s<t:continue
    new=path+[q]
    if q==a:paths.append(new)
    elif len(new)<128:todo.append((q,new,s))
    if len(paths)>1:break
   if len(paths)>1:break
  if len(paths)==1 and len(paths[0])>2:
   nodes=[dict(p=p,t=project(p)[0],to=project(p)[1],gap=project(p)[2])for p in paths[0][1:-1]]
   if any(n['gap']>1e-12 for n in nodes):candidates.append(dict(edge=[a,b],path=paths[0],nodes=nodes))
 return candidates,work,len(edges)

for part in sys.argv[1:]or['32607','93061']:
 raw,_=part_mesh(LocalLibrary('.cache/ldraw-current54','.cache/ldraw-unofficial55'),dict(part_num=part));m,r=repair(raw,part_num=part);m,v=corner(m,original=raw)
 cs,work,n=chains(m);print(part,'edges',n,'candidates',len(cs),'work',work)
 for c in cs:print(json.dumps(c))
 Path('releases/probe72-chains-'+part+'.json').write_text(json.dumps(cs,indent=2)+'\n')
