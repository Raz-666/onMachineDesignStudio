"""Bounded production fallback for locally source-backed material cells.

Used ONLY after a rejected legacy source plan, with a separately charged retry
and mandatory independent ORIGINAL-source/actual-byte publication gate. No
reference checker is imported. No missing cap, edge or triangle is invented.
"""
import math
from r2_catalog import CatalogError
from r2_bricks_edge_index import EdgeIndex
MAX_EDGES=2048
MAX_ARRANGEMENT=2000000
MAX_FACE_EDGE_TESTS=20000
MAX_NODE_TESTS=1000000


def section(mesh,z,tick,log,phase):
    from shapely.geometry import LineString,Polygon,Point
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union,polygonize_full
    from r2_bricks_seams import stitch
    edges=[]
    for i,tri in enumerate(mesh):
        if i%128==0:tick()
        hits=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            if (a[2]<=z<b[2])or(b[2]<=z<a[2]):
                a,b=sorted((tuple(a),tuple(b)));f=(z-a[2])/(b[2]-a[2])
                hits.append(tuple(a[k]+f*(b[k]-a[k])for k in(0,1)))
        if len(hits)!=2 or hits[0]==hits[1]:continue
        u=[tri[1][k]-tri[0][k]for k in range(3)];v=[tri[2][k]-tri[0][k]for k in range(3)]
        nx=u[1]*v[2]-u[2]*v[1];ny=u[2]*v[0]-u[0]*v[2]
        if nx==ny==0:continue
        a,b=hits
        if (b[0]-a[0])*(-ny)+(b[1]-a[1])*nx<0:a,b=b,a
        edges.append((a,b))
    if not edges:return Polygon()
    if len(edges)>MAX_EDGES or len(edges)**2>MAX_ARRANGEMENT:
        raise CatalogError('Bricks: lokale Quellzellen-Knotenbudget ueberschritten')
    scale=max(abs(v)for e in edges for p in e for v in p)
    eps=64*math.ulp(max(1.,scale))
    points=list(dict.fromkeys(p for e in edges for p in e));ids={p:i for i,p in enumerate(points)}
    directed=[(ids[a],ids[b])for a,b in edges]
    corrected=stitch(points,directed,log,allow_partial=True,gap_limit=eps)
    corrections=[]
    if corrected:
        pp,ee,corrections=corrected;edges=[(pp[a],pp[b])for a,b in ee]
    lines=[LineString(e)for e in edges];noded=unary_union(lines)
    faces,cuts,dangles,invalid=polygonize_full(noded)
    if not invalid.is_empty:raise CatalogError('Bricks: ungueltige lokale Quellzellen')
    if len(faces.geoms)*len(edges)>MAX_FACE_EDGE_TESTS:
        raise CatalogError('Bricks: lokale Quellzellen-Flaechenbudget ueberschritten')
    index=EdgeIndex(edges,tick);work=0;incidences={}
    def incidence(a,b):
        nonlocal work
        a,b=tuple(a),tuple(b);key=(a,b)
        if key in incidences:return incidences[key]
        net=0;aa=Point(a);bb=Point(b)
        for i in index.bounds((min(a[0],b[0])-eps,min(a[1],b[1])-eps,
                               max(a[0],b[0])+eps,max(a[1],b[1])+eps)):
            work+=1
            if work>MAX_NODE_TESTS:raise CatalogError('Bricks: lokale Quellzellen-Arbeitsbudget ueberschritten')
            if work%128==0:tick()
            p,q=edges[i]
            if max(lines[i].distance(aa),lines[i].distance(bb))>eps:continue
            dot=(q[0]-p[0])*(b[0]-a[0])+(q[1]-p[1])*(b[1]-a[1])
            if dot:net+=1 if dot>0 else -1
        incidences[key]=net;incidences[(b,a)]=-net
        return net
    def boundary(polygon):
        for ring in(polygon.exterior,*polygon.interiors):yield from zip(ring.coords,ring.coords[1:])
    selected=[]
    for face in faces.geoms:
        tick();face=orient(face,1.)
        if any(incidence(a,b)>0 for a,b in boundary(face)):selected.append(face)
    result=unary_union(selected)
    for face in([result]if result.geom_type=='Polygon'else result.geoms):
        if face.is_empty:continue
        if any(incidence(a,b)<=0 for a,b in boundary(orient(face,1.))):
            raise CatalogError('Bricks: lokale Kontur ohne positive Quellkante')
    # Internal traces may remain internal; no free/outside trace is discarded.
    if not result.covers(noded):
        from r2_bricks_diagnostics import SourceTraceError
        raise SourceTraceError('Bricks: freie Kante ausserhalb lokaler Quellzellen',
            stage='source_cell_free_trace',z_mm=z,phase=phase,trace=noded,material=result)
    if not result.is_valid:raise CatalogError('Bricks: ungueltige lokale Materialflaeche')
    if corrections:log.add(z,phase,corrections)
    return result
