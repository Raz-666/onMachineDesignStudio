"""Numerical event-plane contact tolerance, never fabricated solid caps."""

def contact_skin(mesh,z,tick):
    from shapely.geometry import Point,LineString
    from shapely.ops import unary_union
    from r2_bricks_gcode import JOIN_MM
    contacts=[]
    for i,tri in enumerate(mesh):
        if i%128==0:tick()
        hits=[]
        for a,b in zip(tri,tri[1:]+tri[:1]):
            # Event heights are rounded to 8 places by the bounded validator.
            aa=abs(a[2]-z)<=1e-8;bb=abs(b[2]-z)<=1e-8
            if aa:hits.append(a[:2])
            if aa and bb:contacts.append(LineString([a[:2],b[:2]]));continue
            if not aa and not bb and (a[2]<z<b[2] or b[2]<z<a[2]):
                t=(z-a[2])/(b[2]-a[2]);hits.append(tuple(a[j]+t*(b[j]-a[j]) for j in (0,1)))
        if len(hits)==1:contacts.append(Point(hits[0]))
        elif len(hits)>=2:
            # Only a source-plane trace, not its enclosed polygon interior.
            contacts.append(LineString(hits))
    tick();return unary_union(contacts).buffer(JOIN_MM)


def surface_slab(mesh,low,high,tick):
    """XY projections of ACTUAL source triangles clipped to this Z slab.

    Shallow/sloped faces can close an event too. Projecting their whole triangle
    would invent coverage outside the slab; requiring a perfectly horizontal
    face instead falsely rejects shallow caps and tiny numeric seam joins.
    """
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    patches=[]
    for i,tri in enumerate(mesh):
        if i%128==0:tick()
        if min(p[2] for p in tri)>high or max(p[2] for p in tri)<low:continue
        clipped=list(tri)
        for z,above in ((low,True),(high,False)):
            if not clipped:break
            result=[]
            for a,b in zip(clipped,clipped[1:]+clipped[:1]):
                ina=a[2]>=z if above else a[2]<=z
                inb=b[2]>=z if above else b[2]<=z
                if ina:result.append(a)
                if ina!=inb:
                    t=(z-a[2])/(b[2]-a[2]);result.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),z))
            clipped=result
        if len(clipped)<3:continue
        xy=[p[:2] for p in clipped]
        area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(xy,xy[1:]+xy[:1])))/2
        if area>1e-14:patches.append(Polygon(xy))
    tick();return unary_union(patches)
