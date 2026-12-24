"""Exact 2-D union interfaces of overlapping LDraw primitives.

An open primitive can terminate INSIDE an existing source section edge. Its
rim is not a free-space numerical gap: the source already supplies the entire
interface interval. Suppress that interval only in the derived UNION, only
when the opposite unit ends have mutually unique exact incidence, and only
when a balanced positive-winding source boundary proves material on both
sides of the interval. Endpoint contacts with the exterior are allowed; no
positive-length part of the interval may be an exterior/hole boundary.

No mesh edits, new coordinates, new closing edges, projection, epsilon buffer,
endpoint snapping or guessed cap. Unproved/ambiguous interfaces remain failed.
"""
from collections import defaultdict,deque
from r2_bricks_seams import MAX_OPEN_ENDS


def resolve(points,directed,log,join,_allow_chains=True):
    from shapely.geometry import LineString,Point
    from r2_bricks_sections import oriented_union
    balance=[0]*len(points)
    for a,b in directed:balance[a]+=1;balance[b]-=1
    ends=[i for i,v in enumerate(balance)if v]
    if not ends or len(ends)>MAX_OPEN_ENDS or any(abs(balance[i])!=1 for i in ends):return None
    candidates=[];uses=defaultdict(list)
    for number,(a,b)in enumerate(directed):
        log.tick();line=LineString([points[a],points[b]])
        u=tuple(y-x for x,y in zip(points[a],points[b]));length2=sum(v*v for v in u)
        if not length2:continue
        inside=[]
        for k in ends:
            log.work('pair')
            if k in (a,b)or not line.covers(Point(points[k])):continue
            t=sum((p-q)*v for p,q,v in zip(points[k],points[a],u))/length2
            if 0<t<1:inside.append((t,k))
        inside.sort()
        for (_,i),(_,j)in zip(inside,inside[1:]):
            if balance[i]!=1 or balance[j]!=-1:continue
            n=len(candidates);candidates.append((number,i,j));uses[i].append(n);uses[j].append(n)
    # All currently unbalanced ends must be explained without moving any end.
    # Multiple coincident source segments are distinct and therefore ambiguous.
    if any(len(uses[k])!=1 for k in ends):
        if not _allow_chains:return None
        merged,chains=_collinear_chains(points,directed,log)
        if not chains:return None
        result=resolve(points,merged,log,join,_allow_chains=False)
        if result is None:return None
        shape,records=result
        for record in records:
            key=tuple(map(tuple,record['source_edge_mm']))
            if key in chains:record['source_edge_chain_mm']=chains[key]
        return shape,records
    byedge=defaultdict(list)
    for n in sorted({uses[k][0]for k in ends}):
        number,i,j=candidates[n];byedge[number].append((i,j))
    derived=[];records=[];intervals=[]
    for number,(a,b)in enumerate(directed):
        cursor=a
        for i,j in byedge.get(number,[]):
            derived.append((cursor,i));cursor=j
            intervals.append(LineString([points[i],points[j]]))
            records.append(dict(source_edge_mm=[points[a],points[b]],
                                internal_interval_mm=[points[i],points[j]],
                                matching='mutually_unique_exact_source_edge_incidence',
                                endpoint_shift_mm=0.,new_closing_edges=0))
        derived.append((cursor,b))
    # oriented_union also enforces winding, dangles, budgets and source-backed
    # boundary. Any failure escapes: this fallback cannot approve a bad union.
    result=oriented_union(points,derived,log.tick,join)
    for interval in intervals:
        log.tick()
        if not result.covers(interval)or interval.intersection(result.boundary).length>0:return None
    return result,records


def _collinear_chains(points,directed,log):
    """Coalesce only exact unbranched source segments; preserve their evidence.

    No new line geometry: GEOS must cover each intermediate point exactly,
    with the point strictly between the two endpoints. Any branching,
    duplicate incidence, turn or backtrack prevents a merge. The independent
    actual-byte source gate still sees the ORIGINAL unmerged triangles.
    """
    from shapely.geometry import LineString,Point
    incoming=defaultdict(set);outgoing=defaultdict(set)
    edges={i:(a,b,[(a,b)])for i,(a,b)in enumerate(directed)}
    for i,(a,b)in enumerate(directed):outgoing[a].add(i);incoming[b].add(i)
    queue=deque(range(len(points)));next_id=len(directed)
    while queue:
        log.work('pair');v=queue.popleft()
        if len(incoming[v])!=1 or len(outgoing[v])!=1:continue
        i=next(iter(incoming[v]));j=next(iter(outgoing[v]))
        if i==j:continue
        a,_,left=edges[i];_,b,right=edges[j]
        if a==b or points[v]in(points[a],points[b]):continue
        if not LineString([points[a],points[b]]).covers(Point(points[v])):continue
        outgoing[a].remove(i);incoming[v].remove(i)
        outgoing[v].remove(j);incoming[b].remove(j)
        del edges[i];del edges[j]
        edges[next_id]=(a,b,left+right)
        outgoing[a].add(next_id);incoming[b].add(next_id);next_id+=1
        queue.extend((a,b))
    merged=[];chains={}
    for a,b,path in edges.values():
        merged.append((a,b))
        if len(path)>1:chains[(tuple(points[a]),tuple(points[b]))]=[[points[x],points[y]]for x,y in path]
    return merged,chains
