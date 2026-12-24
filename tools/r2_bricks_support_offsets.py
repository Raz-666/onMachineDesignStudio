"""Fail-closed, ring-factored fallback for invalid native support erosions.

A valid inward offset cannot create material outside its input; a deeper
inset cannot leave the wall-center inset. Some GEOS 3.10 negative buffers of
valid masks with holes violate these invariants. Keep the native path first.
On violation ONLY, compute the same erosion as eroded whole outer shells
minus expanded whole holes. Never clip a bad result, simplify/snap a ring,
change a source/support mask, drop a component, or relax a printing guard.
"""
import hashlib
import math
from r2_catalog import CatalogError
from r2_bricks_overlay_budget import coordinates


def _bounded_buffer(shape,distance,overlay):
    from r2_bricks_overlay_budget import MAX_PAIR_COORDINATES,MAX_RESULT_COORDINATES
    overlay.tick();size=coordinates(shape);cost=max(1,size)**2
    if cost>MAX_PAIR_COORDINATES:
        raise CatalogError('Bricks: Innenkontur-Offset-Arbeitsbudget ueberschritten')
    overlay._charge(cost)
    result=shape.buffer(distance,join_style=2)
    if coordinates(result)>MAX_RESULT_COORDINATES:
        raise CatalogError('Bricks: Innenkontur-Offset-Knotenbudget ueberschritten')
    if not result.is_valid:
        raise CatalogError('Bricks: ungueltige ringweise Innenkontur')
    return result


def _nested(shape,center,core,overlay):
    from shapely.prepared import prep
    overlay.tick()
    overlay._charge(coordinates(shape)+coordinates(center)+coordinates(core))
    return (center.is_valid and core.is_valid
            and (center.is_empty or prep(shape).covers(center))
            and (core.is_empty or prep(center).covers(core)))


def _native_insets(shape,width):
    return shape.buffer(-width/2,join_style=2),shape.buffer(-width*1.35,join_style=2)


def insets(shape,width,overlay):
    from shapely.geometry import Polygon
    from r2_bricks_overlay_budget import MAX_PAIR_COORDINATES,MAX_RESULT_COORDINATES,MAX_COMPONENTS,MAX_STORED_COORDINATES
    overlay.tick()
    if type(width) not in (int,float) or not math.isfinite(width) or not 0<width<=2:
        raise CatalogError('Bricks: ungueltige Innenkontur-Linienbreite')
    if shape.geom_type not in ('Polygon','MultiPolygon') or not shape.is_valid:
        raise CatalogError('Bricks: ungueltige Innenkontur-Ausgangsmaske')
    size=coordinates(shape)
    if size>MAX_STORED_COORDINATES:
        raise CatalogError('Bricks: Innenkontur-Ausgangsknotenbudget ueberschritten')
    center,core=_native_insets(shape,width)
    if max(coordinates(center),coordinates(core))>MAX_RESULT_COORDINATES:
        raise CatalogError('Bricks: Innenkontur-Offset-Knotenbudget ueberschritten')
    if _nested(shape,center,core,overlay):return center,core
    # Charge BOTH rejected whole-mask native attempts as well as every
    # subsequent buffer/overlay. The existing shared 50m budget is not reset.
    cost=max(1,size)**2
    if cost>MAX_PAIR_COORDINATES:
        raise CatalogError('Bricks: Innenkontur-Wiederholungsbudget ueberschritten')
    overlay._charge(2*cost)
    polygons=[shape] if shape.geom_type=='Polygon' else list(shape.geoms)
    if len(polygons)+sum(len(p.interiors) for p in polygons)>MAX_COMPONENTS:
        raise CatalogError('Bricks: Innenkontur-Ringbudget ueberschritten')
    def factored(distance):
        result=Polygon()
        for polygon in polygons:
            overlay.tick()
            part=_bounded_buffer(Polygon(polygon.exterior),-distance,overlay)
            for hole in polygon.interiors:
                overlay.tick()
                if part.is_empty:break # empty minus any original hole is empty
                expanded=_bounded_buffer(Polygon(hole),distance,overlay)
                part=overlay._native('difference',part,expanded)
            result=overlay.apply('union',result,part)
        return result
    new_center=factored(width/2);new_core=factored(width*1.35)
    if not _nested(shape,new_center,new_core,overlay):
        raise CatalogError('Bricks: ringweise Innenkontur ausserhalb Originalmaske - keine Druckausgabe')
    overlay.offset_fallbacks.append(dict(
        algorithm='erode_whole_outer_shells_subtract_expanded_whole_holes_v1',
        source_mask_sha256=hashlib.sha256(shape.wkb).hexdigest(),source_mask_coordinates=size,
        width_mm=width,components=len(polygons),holes=sum(len(p.interiors)for p in polygons),
        native_center_area_mm2=center.area,native_core_area_mm2=core.area,
        factored_center_area_mm2=new_center.area,factored_core_area_mm2=new_core.area,
        exact_nested_containment=True,source_mask_modified=False,geometry_simplified=False,
        discarded_native_result_not_clipped=True,independent_actual_bytes_required=True))
    return new_center,new_core
