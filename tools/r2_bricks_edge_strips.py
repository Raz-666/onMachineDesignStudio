"""Numerical strips between mutually unique source edge portions.

Handles one-long / several-short LDraw primitive interfaces, including an
open primitive rim meeting an already occupied source edge. No missing-face
fill: each admitted ruled strip is bounded by TWO existing source edge
portions, at least one open rim, everywhere at most 0.01mm apart. Open rims
must be opposite; occupied edges already have incident source on both sides. Ambiguous overlaps are excluded.
Original triangles are not moved or reordered. Explicit patches are evidence
for event caps only; they do not bypass section/detail/support validation.
"""
import math
from collections import defaultdict
from r2_catalog import CatalogError
from r2_bricks_seams import MAX_GAP_MM
MAX_TESTS=2000000
MAX_STRIPS=4096
MAX_CANDIDATES=16384


def strips(mesh,tick=lambda:None):
    balance=defaultdict(int)
    for n,tri in enumerate(mesh):
        if n%128==0:tick()
        for a,b in zip(tri,tri[1:]+tri[:1]):
            a,b=tuple(a),tuple(b)
            if a!=b:balance[tuple(sorted((a,b)))]+=1 if a<b else -1
    edges=[];open_flags=[]
    for (a,b),v in balance.items():
        if abs(v)>1:continue
        edges.append((a,b) if v>=0 else (b,a));open_flags.append(v!=0)
    pairs=[];intervals=defaultdict(list);work=0
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    def sub(a,b):return tuple(x-y for x,y in zip(a,b))
    def at(p,u,t):return tuple(x+t*y for x,y in zip(p,u))
    def candidate(i,j):
        if not (open_flags[i] or open_flags[j]):return
        a,b=edges[i];c,d=edges[j]
        if any(max(a[k],b[k])+MAX_GAP_MM<min(c[k],d[k]) or max(c[k],d[k])+MAX_GAP_MM<min(a[k],b[k]) for k in range(3)):return
        u=sub(b,a);v=sub(d,c);ll=dot(u,u);vv=dot(v,v)
        if ll<1e-16 or vv<1e-16:return
        reversed_j=False
        if dot(u,v)>0 and (not open_flags[i] or not open_flags[j]):
            c,d=d,c;v=sub(d,c);reversed_j=True
        if dot(u,v)>-.99*math.sqrt(ll*vv):return
        t0=dot(sub(c,a),u)/ll;t1=dot(sub(d,a),u)/ll
        lo=max(0.,t1);hi=min(1.,t0)
        if (hi-lo)*math.sqrt(ll)<1e-8:return
        p,q=at(a,u,lo),at(a,u,hi)
        s0=max(0.,min(1.,dot(sub(p,c),v)/vv));s1=max(0.,min(1.,dot(sub(q,c),v)/vv))
        pp,qq=at(c,v,s0),at(c,v,s1)
        if max(math.dist(p,pp),math.dist(q,qq))>MAX_GAP_MM:return
        # affine correspondence: the maximum gap is attained at an endpoint.
        if len(pairs)>=MAX_CANDIDATES:raise CatalogError('Bricks: Randstreifen-Kandidatenbudget ueberschritten')
        jlo,jhi=(1-s0,1-s1) if reversed_j else (s1,s0)
        k=len(pairs);pairs.append((i,j,lo,hi,jlo,jhi,p,q,pp,qq))
        intervals[i].append((lo,hi,k));intervals[j].append((jlo,jhi,k))
    from r2_bricks_edge_index import EdgeIndex
    index=EdgeIndex(edges,tick)
    for i,is_open in enumerate(open_flags):
        if i%128==0:tick()
        if not is_open:continue
        a,b=edges[i]
        bounds=(min(a[0],b[0])-MAX_GAP_MM,min(a[1],b[1])-MAX_GAP_MM,
                max(a[0],b[0])+MAX_GAP_MM,max(a[1],b[1])+MAX_GAP_MM)
        for j in index.bounds(bounds):
            if i==j or (open_flags[j] and j>=i):continue
            work+=1
            if work>MAX_TESTS:raise CatalogError('Bricks: Randstreifen-Arbeitsbudget ueberschritten')
            if work%128==0:tick()
            candidate(i,j)
    records=[];patches=[]
    def ambiguous(interval_list,lo,hi,k):
        nonlocal work
        for l,h,other in interval_list:
            work+=1
            if work>MAX_TESTS:raise CatalogError('Bricks: Randstreifen-Arbeitsbudget ueberschritten')
            if work%128==0:tick()
            if other!=k and min(hi,h)-max(lo,l)>1e-9:return True
        return False
    for k,(i,j,lo,hi,slo,shi,p,q,pp,qq) in enumerate(pairs):
        tick()
        # Conservative whole-overlap uniqueness in both directions. Shared
        # endpoints are fine; any positive-length competing match rejects it.
        if ambiguous(intervals[i],lo,hi,k):continue
        if ambiguous(intervals[j],slo,shi,k):continue
        gap=max(math.dist(p,pp),math.dist(q,qq))
        if gap<1e-12:continue
        if len(records)>=MAX_STRIPS:raise CatalogError('Bricks: Randstreifen-Nachweisbudget ueberschritten')
        records.append(dict(source_edges=[edges[i],edges[j]],source_intervals=[[lo,hi],[slo,shi]],open_edge_flags=[open_flags[i],open_flags[j]],
                            corners_mm=[p,q,qq,pp],max_gap_mm=gap))
        patches.extend([[p,q,qq],[p,qq,pp]])
    return patches,dict(matching='mutually_unique_open_rim_source_edge_portions',limit_mm=MAX_GAP_MM,
                        source_files_modified=False,source_triangles_modified=False,
                        candidate_tests=work,indexed_source_edges=len(edges),index_queries=index.queries,corrections=records)
