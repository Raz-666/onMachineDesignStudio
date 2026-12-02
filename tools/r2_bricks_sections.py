"""Exact oriented 2-D union of closed source section paths.

LDraw may contain touching/overlapping closed primitives and T-junctions.
Node their EXISTING section edges, polygonize, and select positive winding
material. Never close an open path, buffer(0), invent a cap, voxelize or scale.
The strict old contour path remains first choice and byte compatible.
"""
from r2_catalog import CatalogError

MAX_WINDING_TESTS=20000


def oriented_union(points,directed,tick,join):
    from shapely.geometry import LineString
    from shapely.ops import unary_union,polygonize_full
    balance=[0]*len(points)
    for a,b in directed:balance[a]+=1;balance[b]-=1
    if any(balance):raise CatalogError('Bricks: offener/orientierungswidriger Quellschnitt - keine Luecke geschlossen')
    if len(directed)>2048:raise CatalogError('Bricks: Quellschnitt-Kantenbudget ueberschritten')
    tick()
    edges=[LineString([points[a],points[b]]) for a,b in directed]
    noded=unary_union(edges)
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
    if result.boundary.difference(noded.buffer(join*2)).length>join:
        raise CatalogError('Bricks: abgeleitete Kontur ohne Quellkante')
    return result
