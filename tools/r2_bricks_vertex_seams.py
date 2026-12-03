"""Logged <=0.01mm mutually unique open-rim vertex / source-edge junctions.

A coplanar open rim corner may have a tiny numerical spike across an existing
edge, while both its neighbours are on the other side. Project only that corner
onto the interior of its unique counterpart edge. This is not general nearest
vertex welding, simplification, or a missing-face fill. Triangle order retained.
"""
import math
from collections import defaultdict
from r2_catalog import CatalogError
from r2_bricks_seams import MAX_GAP_MM
MAX_TESTS=2000000
MAX_CORRECTIONS=4096


def repair(mesh,tick=lambda:None,original=None):
    balance=defaultdict(int);neighbors=defaultdict(set)
    for n,tri in enumerate(mesh):
        if n%128==0:tick()
        for a,b in zip(tri,tri[1:]+tri[:1]):
            a,b=tuple(a),tuple(b)
            if a!=b:balance[tuple(sorted((a,b)))]+=1 if a<b else -1
    ambiguous_vertices=set(p for edge,v in balance.items() if abs(v)>1 for p in edge)
    for (a,b),v in balance.items():
        if abs(v)==1:neighbors[a].add(b);neighbors[b].add(a)
    def sub(a,b):return tuple(x-y for x,y in zip(a,b))
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    from r2_bricks_edge_index import EdgeIndex
    source_edges=list(balance);index=EdgeIndex(source_edges,tick)
    choices={};reverse=defaultdict(list);work=0
    for p,ns in neighbors.items():
        if len(ns)!=2 or p in ambiguous_vertices:continue
        l,r=sorted(ns);normal=cross(sub(l,p),sub(r,p));nn=math.sqrt(dot(normal,normal))
        if nn<1e-12:continue
        normal=tuple(v/nn for v in normal);possible=[]
        for edge_number in index.nearby(p,MAX_GAP_MM):
            a,b=source_edges[edge_number]
            work+=1
            if work>MAX_TESTS:raise CatalogError('Bricks: Ecknaht-Arbeitsbudget ueberschritten')
            if work%128==0:tick()
            if abs(balance[(a,b)])>1:continue
            if any(p[k]<min(a[k],b[k])-MAX_GAP_MM or p[k]>max(a[k],b[k])+MAX_GAP_MM for k in range(3)):continue
            if p in (a,b) or min(math.dist(p,a),math.dist(p,b))<=MAX_GAP_MM:continue
            if max(abs(dot(sub(v,p),normal)) for v in (a,b))>1e-8:continue
            u=sub(b,a);ll=dot(u,u)
            if ll<1e-16:continue
            t=dot(sub(p,a),u)/ll
            if not 0<t<1:continue
            q=tuple(v+t*w for v,w in zip(a,u));gap=math.dist(p,q)
            if not 1e-8<gap<=MAX_GAP_MM:continue
            signed=[dot(cross(u,sub(v,a)),normal) for v in (p,l,r)]
            if signed[0]*signed[1]>=0 or signed[0]*signed[2]>=0:continue
            possible.append(((a,b),q,gap))
        if len(possible)==1:
            edge,q,gap=possible[0];choices[p]=(edge,q,gap);reverse[edge].append(p)
    if len(choices)>MAX_CORRECTIONS:raise CatalogError('Bricks: Ecknaht-Nachweisbudget ueberschritten')
    ambiguous=set()
    for group in reverse.values():
        tick();ordered=sorted(group,key=lambda p:choices[p][1])
        for a,b in zip(ordered,ordered[1:]):
            if math.dist(choices[a][1],choices[b][1])<=2*MAX_GAP_MM:ambiguous.update((a,b))
    moved={};records=[]
    for p,(edge,q,gap) in choices.items():
        if p in ambiguous:continue
        moved[p]=q;records.append(dict(from_mm=p,to_mm=q,shift_mm=gap,source_edge_mm=edge,
                                      open_rim_neighbors_mm=sorted(neighbors[p])))
    if len(records)>MAX_CORRECTIONS:raise CatalogError('Bricks: Ecknaht-Nachweisbudget ueberschritten')
    result=[];affected=[];max_original_shift=0.
    for n,tri in enumerate(mesh):
        if n%128==0:tick()
        new=[moved.get(tuple(p),p) for p in tri]
        if new!=list(tri):
            a=cross(sub(tri[1],tri[0]),sub(tri[2],tri[0]));b=cross(sub(new[1],new[0]),sub(new[2],new[0]))
            if dot(a,a)>1e-22 and dot(a,b)<=0:raise CatalogError('Bricks: Ecknaht wuerde Quellflaeche loeschen oder umdrehen')
            affected.append(n)
        if original is not None:
            max_original_shift=max(max_original_shift,max(math.dist(p,q) for p,q in zip(original[n],new)))
            if max_original_shift>MAX_GAP_MM:
                raise CatalogError('Bricks: kumulierte Originalpunktverschiebung ueber 0.01mm')
            a=cross(sub(original[n][1],original[n][0]),sub(original[n][2],original[n][0]))
            b=cross(sub(new[1],new[0]),sub(new[2],new[0]))
            if dot(a,a)>1e-22 and dot(a,b)<=0:
                raise CatalogError('Bricks: kumulierte Nahtkorrektur dreht Quellflaeche um')
        result.append(new)
    return result,dict(matching='mutually_unique_coplanar_open_rim_corner_edge',limit_mm=MAX_GAP_MM,
                       source_files_modified=False,triangles_added=0,triangles_deleted=0,
                       triangle_order_preserved=True,cumulative_original_shift_checked=original is not None,
                       max_original_vertex_shift_mm=max_original_shift if original is not None else None,corrections=records,affected_triangles=affected,candidate_tests=work,indexed_source_edges=len(source_edges),index_queries=index.queries)
