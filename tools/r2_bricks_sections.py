"""Exact oriented 2-D union of closed source section paths.

LDraw may contain touching/overlapping closed primitives and T-junctions.
Node their EXISTING section edges, polygonize, and select positive winding
material. Never close an open path, buffer(0), invent a cap, voxelize or scale.
The strict old contour path remains first choice and byte compatible.
"""
from r2_catalog import CatalogError

MAX_WINDING_TESTS=20000
MAX_NODE_TESTS=1000000


def oriented_union(points,directed,tick,join):
    from shapely.geometry import LineString,Polygon
    from shapely.ops import unary_union,polygonize_full
    balance=[0]*len(points)
    for a,b in directed:balance[a]+=1;balance[b]-=1
    if any(balance):raise CatalogError('Bricks: offener/orientierungswidriger Quellschnitt - keine Luecke geschlossen')
    if len(directed)>2048:raise CatalogError('Bricks: Quellschnitt-Kantenbudget ueberschritten')
    tick()
    edges=[LineString([points[a],points[b]]) for a,b in directed]
    noded=unary_union(edges);removed=[]
    faces,cuts,dangles,invalid=polygonize_full(noded)
    original_face_count=len(faces.geoms)
    if not cuts.is_empty or not dangles.is_empty:
        # A closed, balanced source may retrace an internal sheet in both
        # directions. GEOS sees that zero-area sheet as a dangle, even though
        # its signed contribution is exactly zero. Cancel ONLY noded segments
        # covered in opposite directions by existing source segments. This
        # never closes a free end and leaves the source winding unchanged.
        noded,removed=cancel_retraced(noded,points,directed,tick,join)
        if noded.is_empty and original_face_count==0:
            return Polygon()  # only retraced zero-area intersections, no missing solid
        faces,cuts,dangles,invalid=polygonize_full(noded)
    if not cuts.is_empty or not dangles.is_empty or not invalid.is_empty:
        raise CatalogError('Bricks: offene/ungueltige Quellschnittkanten - keine Reparatur')
    if len(faces.geoms)*len(directed)>MAX_WINDING_TESTS:raise CatalogError('Bricks: orientiertes Quellschnitt-Arbeitsbudget ueberschritten')
    material=[]
    for face in faces.geoms:
        tick();sample=face.representative_point();x,y=sample.x,sample.y;winding=0
        for i,(a,b) in enumerate(directed):
            if i%128==0:tick()
            ax,ay=points[a];bx,by=points[b]
            side=(bx-ax)*(y-ay)-(x-ax)*(by-ay)
            if ay<=y<by and side>0:winding+=1
            elif by<=y<ay and side<0:winding-=1
        if winding<0:raise CatalogError('Bricks: negative/mehrdeutige Materialorientierung')
        if winding>0:material.append(face)
    result=unary_union(material)
    if result.is_empty or not result.is_valid:raise CatalogError('Bricks: keine gueltige orientierte Quellflaeche')
    if removed:
        parts=[result] if result.geom_type=='Polygon' else list(result.geoms)
        shell=unary_union([Polygon(p.exterior) for p in parts])
        if unary_union(removed).difference(shell.buffer(join)).length>join:
            raise CatalogError('Bricks: null-dicke Quellkante ausserhalb geschlossener Quellhuelle')
    if result.boundary.difference(noded.buffer(join*2)).length>join:
        raise CatalogError('Bricks: abgeleitete Kontur ohne Quellkante')
    return result


def cancel_retraced(noded,points,directed,tick,join):
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    from r2_bricks_gcode import lines
    eps=min(1e-9,join/1000);keep=[];removed=[];work=0
    source=[]
    for a,b in directed:
        p,q=points[a],points[b]
        source.append((p,q,min(p[0],q[0])-eps,min(p[1],q[1])-eps,max(p[0],q[0])+eps,max(p[1],q[1])+eps))
    for line in lines(noded):
        coords=list(line.coords)
        for a,b in zip(coords,coords[1:]):
            tick();count=0;matched=0
            for p,q,x0,y0,x1,y1 in source:
                work+=1
                if work>MAX_NODE_TESTS:raise CatalogError('Bricks: Schnittknoten-Arbeitsbudget ueberschritten')
                if work%128==0:tick()
                if not (x0<=a[0]<=x1 and y0<=a[1]<=y1 and x0<=b[0]<=x1 and y0<=b[1]<=y1):continue
                dx,dy=q[0]-p[0],q[1]-p[1];length=(dx*dx+dy*dy)**.5
                if length<=eps:continue
                if any(abs(dx*(v[1]-p[1])-dy*(v[0]-p[0]))/length>eps for v in (a,b)):continue
                matched+=1;count+=1 if dx*(b[0]-a[0])+dy*(b[1]-a[1])>0 else -1
            if not matched:raise CatalogError('Bricks: genodete Kante ohne belegte Quelle')
            if count:keep.append(LineString([a,b]))
            else:removed.append(LineString([a,b]))
    return unary_union(keep),removed
