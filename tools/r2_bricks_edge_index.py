"""Conservative XY broad phase for exact 3-D source-edge seam tests.

No snapping, approximation, or geometry changes. Every old 3-D AABB candidate
must appear in this superset; callers retain ALL original narrow-phase guards.
Works with Shapely 1.8 geometry results and Shapely 2 integer-index results.
"""
import operator
from r2_catalog import CatalogError

MAX_EDGES=100000
MAX_QUERIES=50000


class EdgeIndex:
    def __init__(self,edges,tick=lambda:None):
        from shapely.geometry import LineString,Point
        from shapely.strtree import STRtree
        if len(edges)>MAX_EDGES:raise CatalogError('Bricks: Randkanten-Indexbudget ueberschritten')
        self.tick=tick;self.queries=0;self.shapes=[]
        for n,(a,b) in enumerate(edges):
            if n%128==0:tick()
            self.shapes.append(LineString([a[:2],b[:2]]) if tuple(a[:2])!=tuple(b[:2]) else Point(a[:2]))
        self.lookup={id(g):n for n,g in enumerate(self.shapes)}
        self.tree=STRtree(self.shapes)

    def nearby(self,p,gap):
        return self.bounds((p[0]-gap,p[1]-gap,p[0]+gap,p[1]+gap))

    def bounds(self,bounds):
        from shapely.geometry import box
        self.tick();self.queries+=1
        if self.queries>MAX_QUERIES:raise CatalogError('Bricks: Randkanten-Indexabfragebudget ueberschritten')
        selected=[]
        for result in self.tree.query(box(*bounds)):
            try:index=operator.index(result)
            except TypeError:
                if id(result) not in self.lookup:raise CatalogError('Bricks: unbekanntes Randkanten-Indexergebnis')
                index=self.lookup[id(result)]
            if not 0<=index<len(self.shapes):raise CatalogError('Bricks: ungueltiges Randkanten-Indexergebnis')
            selected.append(index)
        return sorted(set(selected))
