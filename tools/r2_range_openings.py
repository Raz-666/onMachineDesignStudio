"""Range opening contours, expressed as printable nominal inside dimensions.

All contours are counterclockwise convex polygons. The configured diameter
is the inscribed-circle diameter (not the circumscribed diameter or a toolpath
centreline). Coin is a fixed rectangular 2-euro slot with 1 mm clearance per
side: 27.75 x 4.20 mm. No physical dimensional accuracy is implied.
"""
import math

COIN_LENGTH = 27.75  # 25.75 mm diameter + 1 mm each end
COIN_WIDTH = 4.20    # 2.20 mm thickness + 1 mm each side


def _finite(value, label):
    x=float(value)
    if not math.isfinite(x):raise ValueError('non-finite '+label)
    return x


def opening(cx, cy, kind='ROUND', diameter=0, sides=6, coin_axis='X'):
    cx,cy=_finite(cx,'x'),_finite(cy,'y')
    kind=str(kind).strip().upper()
    if kind == 'COIN':
        axis=str(coin_axis).upper()
        if axis not in ('X','Y'):raise ValueError('invalid coin axis')
        x,y=(COIN_LENGTH/2,COIN_WIDTH/2) if axis=='X' else (COIN_WIDTH/2,COIN_LENGTH/2)
        return [(cx-x,cy-y),(cx+x,cy-y),(cx+x,cy+y),(cx-x,cy+y)]
    if kind not in ('ROUND','POLYGON'):raise ValueError('invalid opening type')
    diameter=_finite(diameter,'diameter')
    if diameter <= 0:raise ValueError('opening diameter must be positive')
    if kind=='ROUND':n=96
    else:
        n=int(sides)
        if n != float(sides) or not 3<=n<=64:raise ValueError('polygon sides must be 3..64')
    # Vertices at half a side angle give a face perpendicular to +X. The
    # circumscribed radius is inflated so every straight edge is tangent to
    # the requested circle, including the 96-sided round approximation.
    radius=diameter/(2*math.cos(math.pi/n))
    return [(cx+radius*math.cos((2*i+1)*math.pi/n),
             cy+radius*math.sin((2*i+1)*math.pi/n)) for i in range(n)]


def offset(poly, amount):
    """Exact miter offset of a strictly convex CCW polygon, in millimetres."""
    amount=_finite(amount,'offset')
    lines=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
        if length<=1e-10:raise ValueError('degenerate opening')
        # inward normal; inside satisfies dot(normal, point) >= c
        nx,ny=-dy/length,dx/length
        lines.append((nx,ny,nx*a[0]+ny*a[1]-amount))
    vertices=[]
    for prev,cur in zip(lines[-1:]+lines[:-1],lines):
        a,b,c=prev;d,e,f=cur;det=a*e-b*d
        if abs(det)<1e-10:raise ValueError('parallel opening edges')
        vertices.append(((c*e-b*f)/det,(a*f-c*d)/det))
    return vertices


def outside_segment(p, q, poly):
    """Clip a line against a convex keep-out, returning its outside pieces."""
    lo,hi=0.,1.;dx,dy=q[0]-p[0],q[1]-p[1]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ex,ey=b[0]-a[0],b[1]-a[1]
        v=ex*(p[1]-a[1])-ey*(p[0]-a[0]);change=ex*dy-ey*dx
        if abs(change)<1e-12:
            if v<0:return [(p,q)]
            continue
        t=-v/change
        if change>0:lo=max(lo,t)
        else:hi=min(hi,t)
        if lo>=hi:return [(p,q)]
    lo=max(0.,lo);hi=min(1.,hi)
    if lo>=hi:return [(p,q)]
    point=lambda t:(p[0]+dx*t,p[1]+dy*t)
    result=[]
    if lo>1e-9:result.append((p,point(lo)))
    if hi<1-1e-9:result.append((point(hi),q))
    return result
