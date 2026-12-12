"""Opt-in straight bed-only breakaway supports for original-source FDM paths.

Only PLA, one actual layer of top Z separation, no model-on-model support,
no trees, no guessed repairs. Every support column has an unobstructed path
all the way to the bed. Validate against deposited bead footprints, not just
an attractive support mask. No physical adhesion/removal certification.
"""
from r2_catalog import CatalogError

MODES=('OFF','BED','MODEL')
XY_GAP_MM=.4
MAX_SUPPORT_AREA_MM2=1600.
MAX_SUPPORT_LAYER_UPDATES=16000


def paths_for(shape,width,vertical,*,overlays=None):
    from r2_bricks_gcode import polygons,hatch
    from r2_bricks_overlay_budget import SupportOverlays
    from r2_bricks_support_offsets import insets
    if overlays is None:overlays=SupportOverlays()
    center,core=insets(shape,width,overlays)
    if center.is_empty or any(center.intersection(p).is_empty for p in polygons(shape)):
        raise CatalogError('Bricks: Bettstuetze kleiner als druckbare Linienbreite')
    walls=[]
    for p in polygons(center):
        walls.append(list(p.exterior.coords))
        walls.extend(list(r.coords) for r in p.interiors)
    return walls,hatch(core,width,vertical)


def deposited(paths,width):
    from r2_bricks_gcode import geometry_api
    _,LineString,_,_,union=geometry_api()
    # Actual nominal bead sweeps. Rounded corners remain inside our validation
    # tolerances; do not claim all of the ideal polygon was really deposited.
    return union([LineString(p).buffer(width/2,cap_style=2,join_style=1) for p in paths])


def attach(plan,tick=lambda:None):
    from r2_bricks_gcode import geometry_api,polygons,supported,MAX_MOVES,JOIN_MM
    Polygon,LineString,_,box,union=geometry_api()
    layers=plan['layers'];h=plan['layer_h'];width=plan['width']
    if h>.24+1e-9:
        raise CatalogError('Bricks: Bettstuetzen brauchen hoechstens 0.24mm Schichten')
    shapes=[layer['_shape'] for layer in layers]
    masks=[Polygon() for _ in layers]
    low,high=plan['bounds'];footprint=box(low[0],low[1],high[0],high[1])
    gap=max(XY_GAP_MM,width)
    requests=[];shadow=Polygon();updates=0
    for n,layer in enumerate(layers):
        tick()
        if n:shadow=shadow.union(shapes[n-1])
        if not layer['_needs_support']:continue
        if n<2:raise CatalogError('Bricks: kein Platz fuer Bettstuetze mit freiem Z-Abstand')
        # The source material emerging outside the previous layer's 45-degree
        # allowance is what needs a vertical substrate. Extend horizontally
        # for printable columns, but never beyond the source XY bounding box.
        demand=shapes[n].difference(shapes[n-1].buffer(h+JOIN_MM))
        free=footprint.difference(shadow.buffer(gap,join_style=2))
        region=demand.buffer(width,join_style=2).intersection(free)
        if region.is_empty or region.area>MAX_SUPPORT_AREA_MM2:
            raise CatalogError('Bricks: keine begrenzte freie Bettstuetzflaeche')
        # Each column must be removable straight down in the geometric model:
        # its entire footprint stays clear of every preceding part layer.
        if region.intersection(shadow.buffer(gap-JOIN_MM,join_style=2)).area>1e-6:
            raise CatalogError('Bricks: Bettstuetze wuerde auf Quellteil starten')
        top=n-2  # support top=(n-1)*h, part bottom=n*h => one h air gap
        updates+=top+1
        if updates>MAX_SUPPORT_LAYER_UPDATES:raise CatalogError('Bricks: Bettstuetz-Arbeitsbudget ueberschritten')
        for j in range(top+1):
            tick();masks[j]=masks[j].union(region)
        requests.append(dict(part_layer=n+1,support_last_layer=top+1,z_gap_mm=h,area_mm2=region.area))
    if not requests:
        for layer in layers:
            layer.pop('_shape');layer.pop('_needs_support')
        plan['support']=dict(mode='BED',used=False,xy_gap_mm=gap,z_gap_mm=h,requests=[],moves=0)
        return plan
    from r2_bricks_overlay_budget import SupportOverlays
    offsets=SupportOverlays(tick)
    coverage=[];extra=0
    for n,(mask,layer) in enumerate(zip(masks,layers)):
        tick()
        if mask.is_empty:
            walls=[];fill=[];ink=Polygon()
        else:
            if mask.area>MAX_SUPPORT_AREA_MM2:raise CatalogError('Bricks: Bettstuetzflaechen-Budget ueberschritten')
            walls,fill=paths_for(mask,width,bool(n%2),overlays=offsets)
            ink=deposited(walls+fill,width)
            if ink.difference(mask.buffer(JOIN_MM*2)).area>1e-5:
                raise CatalogError('Bricks: Stuetzbahnen verlassen die gepruefte Flaeche')
            if ink.intersection(shapes[n].buffer(gap-JOIN_MM*2,join_style=2)).area>1e-5:
                raise CatalogError('Bricks: Stuetzextrusion verletzt Quellteil-Seitenabstand')
            for piece in polygons(mask):
                if piece.area<4*width**2:raise CatalogError('Bricks: Bettstuetz-Auflage zu klein')
            supported(walls+fill,coverage[n-1] if n else Polygon(),h,first=n==0)
        coverage.append(ink)
        layer['support_walls']=walls;layer['support_fill']=fill
        extra+=sum(len(path)-1 for path in walls+fill)
        if extra+plan['moves']>MAX_MOVES:raise CatalogError('Bricks: Stuetz-/Auftrags-Bahnbudget ueberschritten')
    for n,layer in enumerate(layers):
        tick()
        previous=shapes[n-1] if n else Polygon()
        substrate=coverage[n-2] if n>=2 else Polygon()
        # Only this deliberately separated substrate may be counted across
        # the one-layer air gap; never a future column, mask or model layer.
        if not substrate.is_empty:
            # Top coverage must not touch any source material in the skipped
            # layer; actual support paths were collision-checked above too.
            if substrate.intersection(shapes[n-1].buffer(gap-JOIN_MM*2,join_style=2)).area>1e-5:
                raise CatalogError('Bricks: Stuetzkopf ohne freie Z-/XY-Trennung')
        bridge=supported(layer['walls']+layer['fill'],previous.union(substrate),h,first=n==0)
        layer['bridge_mm']=bridge
        layer['on_support']=bool(layer['_needs_support'])
        if layer['on_support'] and substrate.is_empty:
            raise CatalogError('Bricks: fehlender tatsaechlich extrudierter Stuetzkopf')
        layer.pop('_shape');layer.pop('_needs_support')
    layers[0]['brim_walls']=layers[0]['walls']+layers[0]['support_walls']
    plan['moves']+=extra
    plan['support']=dict(mode='BED',used=True,xy_gap_mm=gap,z_gap_mm=h,requests=requests,
                         moves=extra,dense=True,removal_direction='negative print Z',
                         bounds_within_source_xy=True,physical_removal_verified=False)
    if offsets.offset_fallbacks:plan['support']['support_overlay_budget']=offsets.receipt()
    return plan
