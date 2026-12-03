"""Independent reconstruction of certified open-rim corner/source-edge joins.

No production repair or source-edge index is called. Rebuild rim incidence from
already independently audited original edge joins, enumerate all geometrically
possible counterpart edges, and authenticate each actual corner certificate.
The caller shares its existing audit-work budget, including previous work.
"""
import bisect
import math
from collections import defaultdict
from r2_catalog import CatalogError


def audit(raw,base,receipt,tick=lambda:None,part_num=None,work=0,budget=2000000):
    limit=.01
    original_limit=.0065 if part_num=='53451' else limit
    def fail():raise CatalogError('Bricks: ungueltiger unabhaengiger Ecknahtnachweis')
    def charge(n=1):
        nonlocal work
        tick();work+=n
        if work>budget:raise CatalogError('Bricks: Referenz-Nahtauditbudget ueberschritten')
    if (receipt.get('matching')!='mutually_unique_coplanar_open_rim_corner_edge'
            or receipt.get('limit_mm')!=limit
            or receipt.get('source_files_modified') is not False
            or receipt.get('triangles_added')!=0 or receipt.get('triangles_deleted')!=0
            or receipt.get('triangle_order_preserved') is not True
            or receipt.get('cumulative_original_shift_checked') is not True):fail()
    records=receipt.get('corrections')
    if not isinstance(records,list) or len(records)>4096 or len(raw)!=len(base):fail()
    sub=lambda a,b:tuple(x-y for x,y in zip(a,b))
    dot=lambda a,b:sum(x*y for x,y in zip(a,b))
    def cross(a,b):return(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    incidence=defaultdict(int)
    for tri in base:
        charge()
        for p,q in zip(tri,tri[1:]+tri[:1]):
            p,q=tuple(p),tuple(q)
            if p!=q:incidence[tuple(sorted((p,q)))]+=1 if p<q else -1
    rim=defaultdict(set);ambiguous=set()
    for (a,b),value in incidence.items():
        if abs(value)>1:ambiguous.update((a,b))
        elif abs(value)==1:rim[a].add(b);rim[b].add(a)
    # Independent 1-D interval broad phase; final tests use all three axes.
    edges=list(incidence)
    ordered=sorted((min(a[0],b[0]),i)for i,(a,b)in enumerate(edges))
    min_x=[x for x,i in ordered]
    cache={}
    def options(p):
        if p in cache:return cache[p]
        found=[];cache[p]=found
        if p in ambiguous or len(rim.get(p,()))!=2:return found
        l,r=sorted(rim[p]);normal=cross(sub(l,p),sub(r,p));norm=math.sqrt(dot(normal,normal))
        if norm<1e-12:return found
        normal=tuple(v/norm for v in normal)
        hi=math.nextafter(p[0]+limit,math.inf)
        for j in range(bisect.bisect_right(min_x,hi)):
            charge();a,b=edges[ordered[j][1]]
            if abs(incidence[(a,b)])>1:continue
            if any(p[k]<min(a[k],b[k])-limit or p[k]>max(a[k],b[k])+limit for k in range(3)):continue
            if p in(a,b) or min(math.dist(p,a),math.dist(p,b))<=limit:continue
            if any(abs(dot(sub(v,p),normal))>1e-8 for v in(a,b)):continue
            u=sub(b,a);length2=dot(u,u)
            if length2<1e-16:continue
            t=dot(sub(p,a),u)/length2
            if not 0<t<1:continue
            q=tuple(a[k]+t*u[k]for k in range(3));gap=math.dist(p,q)
            if not 1e-8<gap<=limit:continue
            sides=[dot(cross(u,sub(v,a)),normal)for v in(p,l,r)]
            if sides[0]*sides[1]>=0 or sides[0]*sides[2]>=0:continue
            found.append(((a,b),q,gap))
        return found
    vertices=sorted(rim);xs=[p[0]for p in vertices];moved={}
    for record in records:
        charge()
        try:
            p,q=tuple(record['from_mm']),tuple(record['to_mm'])
            edge=tuple(map(tuple,record['source_edge_mm']))
            neighbors=list(map(tuple,record['open_rim_neighbors_mm']))
        except (KeyError,TypeError):fail()
        if len(p)!=3 or len(q)!=3 or any(not math.isfinite(x)for x in(*p,*q)) or p in moved:fail()
        possible=options(p)
        if len(possible)!=1 or possible[0]!=(edge,q,record.get('shift_mm')):fail()
        if neighbors!=sorted(rim[p]):fail()
        # A second mutually eligible corner whose projection is too close
        # makes the target ambiguous, even if omitted from the certificate.
        reach=3*limit
        lo=bisect.bisect_left(xs,math.nextafter(q[0]-reach,-math.inf))
        hi=bisect.bisect_right(xs,math.nextafter(q[0]+reach,math.inf))
        for other in vertices[lo:hi]:
            charge()
            if other==p or math.dist(other,q)>reach:continue
            candidates=options(other)
            if len(candidates)==1 and candidates[0][0]==edge and math.dist(candidates[0][1],q)<=2*limit:fail()
        moved[p]=q
    result=[];affected=[];maximum=0.
    for n,(original,tri)in enumerate(zip(raw,base)):
        charge();new=[moved.get(tuple(p),tuple(p))for p in tri]
        if new!=list(map(tuple,tri)):affected.append(n)
        for p,q in zip(original,new):
            shift=math.dist(p,q);maximum=max(maximum,shift)
            if shift>original_limit:fail()
        for before in (original,tri):
            a=cross(sub(before[1],before[0]),sub(before[2],before[0]))
            b=cross(sub(new[1],new[0]),sub(new[2],new[0]))
            if dot(a,a)>1e-22 and dot(a,b)<=0:fail()
        result.append(new)
    if receipt.get('affected_triangles')!=affected or receipt.get('max_original_vertex_shift_mm')!=maximum:fail()
    return result,dict(audited_corner_corrections=len(records),affected_triangles=affected,
                       max_original_vertex_shift_mm=maximum,limit_mm=limit,
                       original_shift_limit_mm=original_limit,source_files_modified=False,
                       triangles_added=0,triangles_deleted=0,work=work)
