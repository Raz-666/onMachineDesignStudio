"""Bound native GEOS support-mask arrangements before expensive overlays.

Resource rejection is a failed candidate, never truncated support/source ink.
No simplification, snapping, clipping away fragments or geometry tolerance.
"""
from r2_catalog import CatalogError

MAX_PAIR_COORDINATES=2000000
MAX_OVERLAY_WORK=50000000
MAX_RESULT_COORDINATES=65536
MAX_STORED_COORDINATES=250000
MAX_COMPONENTS=4096
MAX_COMPONENT_QUERIES=32768
MAX_COMPONENT_PAIRS=32768


def coordinates(shape):
    if shape.is_empty:return 0
    if shape.geom_type=='Polygon':return len(shape.exterior.coords)+sum(len(r.coords)for r in shape.interiors)
    if shape.geom_type in ('Point','LineString','LinearRing'):return len(shape.coords)
    if hasattr(shape,'geoms'):return sum(coordinates(g)for g in shape.geoms)
    raise CatalogError('Bricks: unbekannte Stuetzmasken-Knotengeometrie')


class SupportOverlays:
    def __init__(self,tick=lambda:None):
        self.tick=tick;self.work=0;self.calls=0;self.stored=0;self.sizes={}
        self.offset_fallbacks=[]
        self.partitions=0;self.queries=0;self.pairs=0;self.hole_partitions=0;self.disjoint_unions=0

    def apply(self,method,left,right):
        self.tick()
        if method not in ('intersection','union'):raise ValueError('Unsupported support overlay')
        a,b=coordinates(left),coordinates(right);cost=max(1,a)*max(1,b)
        if cost>MAX_PAIR_COORDINATES or self.work+cost>MAX_OVERLAY_WORK:
            # Only partition an otherwise rejected intersection of valid,
            # already-disjoint polygon components. Never split/simplify a ring
            # or relax the native per-pair or cumulative work limits.
            kinds=(left.geom_type,right.geom_type)
            if method=='intersection' and 'MultiPolygon' in kinds and all(k in ('Polygon','MultiPolygon')for k in kinds):
                return self._partition(left,right,a+b)
            if method=='union' and all(k in ('Polygon','MultiPolygon')for k in kinds):
                separate=self._disjoint_union(left,right,a+b)
                if separate is not None:return separate
        return self._native(method,left,right)

    def _disjoint_union(self,left,right,input_size):
        """Reassemble proven disjoint polygons, without a native arrangement.

        A prepared exact predicate must prove the WHOLE input geometries are
        disjoint, including their boundaries. Envelope separation alone is
        insufficient (a polygon may sit inside the other's hole). Touching or
        overlapping inputs still pay the unchanged native pair/work limits.
        No ring is split, simplified, snapped, filled or discarded.
        """
        from shapely.geometry import MultiPolygon
        from shapely.prepared import prep
        self.tick()
        if input_size>MAX_STORED_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Index-Knotenbudget ueberschritten')
        self._charge(input_size)
        if not left.is_valid or not right.is_valid:
            raise CatalogError('Bricks: ungueltige Stuetzmasken-Komponenten')
        # As with factored-hole containment, this is an indexed predicate,
        # not a quadratic native arrangement. Charge its bounded input once.
        if not prep(left).disjoint(right):return None
        if input_size>MAX_RESULT_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Overlay-Knotenbudget ueberschritten')
        parts=[]
        for shape in (left,right):
            for polygon in (shape.geoms if shape.geom_type=='MultiPolygon' else (shape,)):
                self.tick()
                if not polygon.is_empty:parts.append(polygon)
                if len(parts)>MAX_COMPONENTS:
                    raise CatalogError('Bricks: Stuetzmasken-Komponentenbudget ueberschritten')
        self._charge(input_size);self.tick()
        result=MultiPolygon(parts)
        if coordinates(result)>MAX_RESULT_COORDINATES or not result.is_valid:
            raise CatalogError('Bricks: ungueltige oder zu grosse Stuetzmasken-Vereinigung')
        self.disjoint_unions+=1
        return result

    def _native(self,method,left,right):
        self.tick()
        cost=max(1,coordinates(left))*max(1,coordinates(right))
        if cost>MAX_PAIR_COORDINATES:
            if method=='intersection':
                factored=self._factor_holes(left,right)
                if factored is not None:return factored
            raise CatalogError('Bricks: Stuetzmasken-Overlay-Arbeitsbudget ueberschritten')
        self._charge(cost)
        self.calls+=1
        result=getattr(left,method)(right)
        if coordinates(result)>MAX_RESULT_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Overlay-Knotenbudget ueberschritten')
        return result

    def _factor_holes(self,left,right):
        """A & (outer - holes) == (A & outer) - hole1 - hole2 ...

        Factor ONLY actual complete interior rings of a valid input support
        polygon, never split/simplify a ring or the original source model.
        Each native overlay still has the original pair/result/work bounds.
        Intermediate hole-free areas are private calculation operands, never
        emitted support masks. A failed subtraction rejects the whole candidate.
        """
        from shapely.geometry import Polygon,LineString
        choices=[(shape,other)for shape,other in ((left,right),(right,left))
                 if shape.geom_type=='Polygon' and len(shape.interiors)]
        if not choices:return None
        polygon,other=min(choices,key=lambda pair:len(pair[0].exterior.coords)/coordinates(pair[0]))
        size=coordinates(polygon)+coordinates(other)
        if size>MAX_STORED_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Index-Knotenbudget ueberschritten')
        if not polygon.is_valid or not other.is_valid:
            raise CatalogError('Bricks: ungueltige Stuetzmasken-Komponenten')
        self.tick();self._charge(size);self.hole_partitions+=1
        result=self._native('intersection',other,Polygon(polygon.exterior))
        for hole in polygon.interiors:
            self.tick()
            if result.is_empty:break
            # Closed-set intersection retains hole boundaries, including a
            # line/point-only contact whose area subtraction would erase it.
            contacts=self._native('intersection',result,LineString(hole.coords))
            result=self._native('difference',result,Polygon(hole))
            if not contacts.is_empty:
                self.tick()
                # Prepared containment is an indexed predicate, not an
                # arrangement-producing overlay. Charge its bounded inputs;
                # an actual union still pays the unchanged native pair cost.
                from shapely.prepared import prep
                self._charge(coordinates(result)+coordinates(contacts))
                if not prep(result).covers(contacts):result=self._native('union',result,contacts)
        return result

    def _charge(self,work):
        if self.work+work>MAX_OVERLAY_WORK:
            raise CatalogError('Bricks: Stuetzmasken-Overlay-Arbeitsbudget ueberschritten')
        self.work+=work

    def _partition(self,left,right,input_size):
        import operator
        from shapely.geometry import Polygon
        from shapely.strtree import STRtree
        from shapely.ops import unary_union
        self.tick();self._charge(input_size)
        if input_size>MAX_STORED_COORDINATES:
            raise CatalogError('Bricks: Stuetzmasken-Index-Knotenbudget ueberschritten')
        aa=list(left.geoms)if left.geom_type=='MultiPolygon'else[left]
        bb=list(right.geoms)if right.geom_type=='MultiPolygon'else[right]
        if max(len(aa),len(bb))>MAX_COMPONENTS:
            raise CatalogError('Bricks: Stuetzmasken-Komponentenbudget ueberschritten')
        if not left.is_valid or not right.is_valid:
            raise CatalogError('Bricks: ungueltige Stuetzmasken-Komponenten')
        # Valid MultiPolygon interiors do not overlap. Their pairwise exact
        # intersections also have disjoint interiors, so reassembly cannot
        # create an all-overlapping mask arrangement. Include boundary-only
        # contacts: STRtree's envelope query is conservative, no area filter.
        tree=STRtree(bb);lookup={id(shape):n for n,shape in enumerate(bb)}
        parts=[];size=0;self.partitions+=1
        for shape in aa:
            self.tick();self.queries+=1;self._charge(1)
            if self.queries>MAX_COMPONENT_QUERIES:
                raise CatalogError('Bricks: Stuetzmasken-Indexabfragebudget ueberschritten')
            selected=set()
            for found in tree.query(shape):
                self.tick()
                try:index=operator.index(found)
                except TypeError:
                    if id(found)not in lookup:raise CatalogError('Bricks: unbekanntes Stuetzmasken-Indexergebnis')
                    index=lookup[id(found)]
                if not 0<=index<len(bb):raise CatalogError('Bricks: ungueltiges Stuetzmasken-Indexergebnis')
                selected.add(index)
            for index in sorted(selected):
                self.pairs+=1
                if self.pairs>MAX_COMPONENT_PAIRS:
                    raise CatalogError('Bricks: Stuetzmasken-Komponentenpaarbudget ueberschritten')
                result=self._native('intersection',shape,bb[index])
                if not result.is_empty:
                    size+=coordinates(result)
                    if size>MAX_RESULT_COORDINATES:
                        raise CatalogError('Bricks: Stuetzmasken-Overlay-Knotenbudget ueberschritten')
                    parts.append(result)
        self.tick();self._charge(size)
        if not parts:return Polygon()
        self.calls+=1
        result=unary_union(parts) # exact set union; no buffer/precision grid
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
        result=dict(overlay_calls=self.calls,coordinate_pair_work=self.work,stored_coordinates=self.stored,
                    max_pair_coordinates=MAX_PAIR_COORDINATES,max_overlay_work=MAX_OVERLAY_WORK,
                    max_result_coordinates=MAX_RESULT_COORDINATES,max_stored_coordinates=MAX_STORED_COORDINATES,
                    partitioned_intersections=self.partitions,component_index_queries=self.queries,
                    component_candidate_pairs=self.pairs,max_components=MAX_COMPONENTS,
                    max_component_queries=MAX_COMPONENT_QUERIES,max_component_pairs=MAX_COMPONENT_PAIRS,
                    geometry_simplified=False,fragments_deleted=False)
        if self.hole_partitions:result['factored_hole_intersections']=self.hole_partitions
        if self.disjoint_unions:result['disjoint_polygon_unions']=self.disjoint_unions
        if self.offset_fallbacks:
            result['factored_inward_offsets']=len(self.offset_fallbacks)
            result['inward_offset_fallbacks']=self.offset_fallbacks
        return result
