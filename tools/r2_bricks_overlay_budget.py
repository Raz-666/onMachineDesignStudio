"""Bound native GEOS support-mask arrangements before expensive overlays.

Resource rejection is a failed candidate, never truncated support/source ink.
No simplification, snapping, clipping away fragments or geometry tolerance.
"""
from r2_catalog import CatalogError

MAX_PAIR_COORDINATES=2000000
MAX_OVERLAY_WORK=50000000
MAX_RESULT_COORDINATES=65536
MAX_STORED_COORDINATES=250000


def coordinates(shape):
    if shape.is_empty:return 0
    if shape.geom_type=='Polygon':return len(shape.exterior.coords)+sum(len(r.coords)for r in shape.interiors)
    if shape.geom_type in ('Point','LineString','LinearRing'):return len(shape.coords)
    if hasattr(shape,'geoms'):return sum(coordinates(g)for g in shape.geoms)
    raise CatalogError('Bricks: unbekannte Stuetzmasken-Knotengeometrie')


class SupportOverlays:
    def __init__(self,tick=lambda:None):
        self.tick=tick;self.work=0;self.calls=0;self.stored=0;self.sizes={}

    def apply(self,method,left,right):
        self.tick()
        if method not in ('intersection','union'):raise ValueError('Unsupported support overlay')
        a,b=coordinates(left),coordinates(right);cost=max(1,a)*max(1,b)
        if cost>MAX_PAIR_COORDINATES or self.work+cost>MAX_OVERLAY_WORK:
            raise CatalogError('Bricks: Stuetzmasken-Overlay-Arbeitsbudget ueberschritten')
        self.work+=cost;self.calls+=1
        result=getattr(left,method)(right)
        if coordinates(result)>MAX_RESULT_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Overlay-Knotenbudget ueberschritten')
        return result

    def store(self,index,mask):
        self.tick();size=coordinates(mask)
        total=self.stored-self.sizes.get(index,0)+size
        if total>MAX_STORED_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Speicherbudget ueberschritten')
        self.stored=total;self.sizes[index]=size
        return mask

    def receipt(self):
        return dict(overlay_calls=self.calls,coordinate_pair_work=self.work,stored_coordinates=self.stored,
                    max_pair_coordinates=MAX_PAIR_COORDINATES,max_overlay_work=MAX_OVERLAY_WORK,
                    max_result_coordinates=MAX_RESULT_COORDINATES,max_stored_coordinates=MAX_STORED_COORDINATES,
                    geometry_simplified=False,fragments_deleted=False)
