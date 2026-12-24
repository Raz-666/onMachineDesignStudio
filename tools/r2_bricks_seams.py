"""User-authorized, mutually unique numerical contour seam joins <=0.01 mm.

Original mesh vertices/triangles are never modified. Only derived section ends
with opposite unit imbalance can join. Each end must have exactly one partner;
move both DERIVED endpoints to their midpoint (each <=0.005 mm), retain all
original triangle data, and record every deviation. No general hole filling,
inversion repair, nearest-neighbour guess or new unrelated edge crossing.
"""
import math
from r2_catalog import CatalogError

MAX_GAP_MM=.01
MAX_OPEN_ENDS=128
MAX_PAIR_TESTS=1000000
MAX_CROSS_TESTS=2000000
MAX_SEAMS=8192


class SeamLog:
    def __init__(self,tick=lambda:None):
        self.tick=tick;self.pairs=0;self.crosses=0;self.records=[];self.interfaces=[]
    def work(self,kind):
        name='pairs' if kind=='pair' else 'crosses';value=getattr(self,name)+1;setattr(self,name,value)
        if value>(MAX_PAIR_TESTS if kind=='pair' else MAX_CROSS_TESTS):
            raise CatalogError('Bricks: Nahtpruef-Arbeitsbudget ueberschritten')
        if value%128==0:self.tick()
    def add(self,z,phase,corrections):
        if len(self.records)+len(corrections)>MAX_SEAMS:raise CatalogError('Bricks: Nahtkorrektur-Nachweisbudget ueberschritten')
        for r in corrections:self.records.append(dict(z_mm=z,phase=phase,**r))
    def add_interfaces(self,z,phase,interfaces):
        if len(self.interfaces)+len(interfaces)>MAX_SEAMS:
            raise CatalogError('Bricks: Quellschnitt-Interface-Nachweisbudget ueberschritten')
        for r in interfaces:self.interfaces.append(dict(z_mm=z,phase=phase,**r))
    def envelope(self,start):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        # Only the exact area swept by the two incident source edges. Endpoint
        # disks alone miss long narrow wedges, a gap-radius dilation invents area.
        return unary_union([Polygon(t) for r in self.records[start:] for t in r.get('swept_triangles_mm',[])])
    def receipt(self):
        result=dict(used=bool(self.records),limit_mm=MAX_GAP_MM,coordinate_system='oriented_source_mm',
                    source_mesh_vertices_moved=False,source_triangles_modified=False,
                    matching='mutually_unique_opposite_directed_ends',
                    pairs_joined=len(self.records),max_gap_mm=max((r['gap_mm'] for r in self.records),default=0.),
                    max_endpoint_shift_mm=max((r['endpoint_shift_mm'] for r in self.records),default=0.),
                    pair_tests=self.pairs,cross_tests=self.crosses,corrections=self.records)
        if self.interfaces:result['exact_internal_source_interfaces']=self.interfaces
        return result


def stitch(points,directed,log,*,allow_partial=False,gap_limit=None):
    from shapely.geometry import LineString
    if gap_limit is None:gap_limit=MAX_GAP_MM
    if not math.isfinite(gap_limit) or not 0<gap_limit<=MAX_GAP_MM:
        raise CatalogError('Bricks: ungueltige eingeschraenkte Nahtgrenze')
    if allow_partial:
        scale=max((abs(v)for p in points for v in p),default=1.)
        if gap_limit>64*math.ulp(max(1.,scale)):
            raise CatalogError('Bricks: partielle Naht nur fuer reine Rechenenden')
    balance=[0]*len(points)
    for a,b in directed:balance[a]+=1;balance[b]-=1
    bad=[i for i,v in enumerate(balance) if v]
    if not bad:return None
    if len(bad)>MAX_OPEN_ENDS or any(abs(balance[i])!=1 for i in bad):
        raise CatalogError('Bricks: Nahtenden mehrdeutig oder Nahtendenbudget ueberschritten')
    candidates={i:[] for i in bad}
    for n,a in enumerate(bad):
        for b in bad[:n]:
            log.work('pair')
            if balance[a]==balance[b]:continue
            gap=math.dist(points[a],points[b])
            if (0 if allow_partial else 1e-12)<gap<=gap_limit:
                candidates[a].append(b);candidates[b].append(a)
    if any(len(v)>1 or(not v and not allow_partial) for v in candidates.values()):
        raise CatalogError('Bricks: offene Naht ohne eindeutig beidseitiges Gegenstueck bis 0.01mm')
    updated=list(points);mapping={};corrections=[];original_edges={tuple(sorted(e)) for e in directed}
    for end in bad:
        if balance[end]!=-1 or not candidates[end]:continue
        start=candidates[end][0]
        if candidates[start]!=[end]:raise CatalogError('Bricks: nicht gegenseitig eindeutige Naht')
        if tuple(sorted((end,start))) in original_edges:
            raise CatalogError('Bricks: Nahtkorrektur wuerde vollstaendige Quellkante loeschen')
        a,b=points[end],points[start];mid=tuple((x+y)/2 for x,y in zip(a,b));gap=math.dist(a,b)
        updated[end]=mid;mapping[start]=end
        corrections.append(dict(from_mm=list(a),to_mm=list(b),joined_mm=list(mid),gap_mm=gap,
                                endpoint_shift_mm=max(math.dist(a,mid),math.dist(b,mid))))
    if not corrections:return None
    edges=[(mapping.get(a,a),mapping.get(b,b)) for a,b in directed]
    old=[LineString([points[a],points[b]]) for a,b in directed]
    new=[LineString([updated[a],updated[b]]) for a,b in edges]
    changed=[i for i,((a,b),(c,d)) in enumerate(zip(directed,edges)) if (points[a],points[b])!=(updated[c],updated[d])]
    checked=set()
    for i in changed:
        log.tick()
        for j in range(len(edges)):
            if i==j:continue
            token=tuple(sorted((i,j)))
            if token in checked:continue
            checked.add(token);log.work('cross')
            if set(edges[i])&set(edges[j]):continue # the intended joined incidence
            if new[i].intersects(new[j]) and not old[i].intersects(old[j]):
                raise CatalogError('Bricks: Nahtkorrektur erzeugt neue fremde Kantenkreuzung')
    swept=[]
    for i in changed:
        a,b=directed[i];c,d=edges[i]
        aa,bb=points[a],points[b];cc,dd=updated[c],updated[d]
        for tri in ([aa,bb,dd],[aa,dd,cc]):
            if abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(tri,tri[1:]+tri[:1])))>1e-18:
                swept.append([list(p) for p in tri])
    corrections[0]['swept_triangles_mm']=swept
    return updated,edges,corrections
