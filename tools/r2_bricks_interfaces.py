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
from collections import defaultdict
from r2_bricks_seams import MAX_OPEN_ENDS


def resolve(points,directed,log,join):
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
    if any(len(uses[k])!=1 for k in ends):return None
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
