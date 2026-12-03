"""Extend existing infill endpoints to their own inset source-wall contour.

No new hatch rays, no dropped/clipped segments, no hole bridging. Each original
path must be contained in exactly one collinear intersection with the unchanged
source inset. The whole bead and both endpoint extensions are checked.
"""
import math

MAX_TAIL_WIDTHS=2.


def extend(shape,paths,width,tick=lambda:None,*,substrate=None,h=0.):
    from r2_bricks_gcode import lines,JOIN_MM
    from shapely.geometry import LineString,Point
    center=shape.buffer(-width/2,join_style=2)
    allowed=shape.buffer(JOIN_MM)
    result=[];changed=0;maximum=0.
    anchors=substrate.buffer(h+JOIN_MM) if substrate is not None else None
    if shape.is_empty:return None
    x0,y0,x1,y1=shape.bounds;reach=math.hypot(x1-x0,y1-y0)+2*width
    eps=1e-8
    for path in paths:
        tick();old=LineString(path);a,b=path[0],path[-1]
        length=math.dist(a,b)
        if length<eps:return None
        dx,dy=(b[0]-a[0])/length,(b[1]-a[1])/length
        # Only genuinely straight hatch paths; no simplification of a bend.
        if old.length-length>eps:return None
        ray=LineString([(a[0]-reach*dx,a[1]-reach*dy),(b[0]+reach*dx,b[1]+reach*dy)])
        candidates=[piece for piece in lines(ray.intersection(center)) if old.difference(piece.buffer(eps)).length<eps]
        if len(candidates)!=1:return None
        coords=list(candidates[0].coords)
        ordered=sorted(coords,key=lambda p:(p[0]-a[0])*dx+(p[1]-a[1])*dy)
        aa,bb=ordered[0],ordered[-1]
        # Do not extend ends that already have their real previous-layer
        # anchor. Their distant wall intersection is irrelevant to this fix.
        if anchors is not None:
            if anchors.distance(Point(a))<=JOIN_MM*2:aa=a
            if anchors.distance(Point(b))<=JOIN_MM*2:bb=b
        shifts=math.dist(a,aa),math.dist(b,bb)
        if max(shifts)>MAX_TAIL_WIDTHS*width+eps:return None
        new=LineString([aa,bb])
        if old.difference(new.buffer(eps)).length>eps:return None
        # Round caps are stronger than the production's flat-cap footprint:
        # even their full sweep must stay in the original material contour.
        if new.buffer(width/2,cap_style=1,join_style=1).difference(allowed).area>1e-6:return None
        result.append([aa,bb]);maximum=max(maximum,*shifts)
        changed+=int(max(shifts)>eps)
    if not changed:return None
    return result,dict(strategy='inset_source_wall_tails',extended_paths=changed,
                       max_tail_mm=maximum,tail_limit_mm=MAX_TAIL_WIDTHS*width)
