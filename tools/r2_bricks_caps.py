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
