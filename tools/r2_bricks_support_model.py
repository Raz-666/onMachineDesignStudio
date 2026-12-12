"""Vertical breakaway supports on bed OR existing model, with two air interfaces.

No new source material is invented. Existing source beads, not ideal source
masks, must support each on-model start across exactly one empty layer.
Trapped cavities need either lateral access or a proved whole-support downward
extraction corridor after bed release. Accessibility is a geometric check,
not a physical removal/strength certification or a general tree generator.
"""
from r2_catalog import CatalogError


def attach(plan,tick=lambda:None):
    # Prefer the original footprint. A one-bead exterior margin is a second
    # fully checked support plan, not permission to skip any interface guard.
    from copy import deepcopy
    try:return _attach(deepcopy(plan),tick,False)
    except CatalogError as first:
        if 'budget' in str(first).lower():raise
        try:return _attach(deepcopy(plan),tick,True)
        except CatalogError:raise first


def _model_start(paths,previous,base,h,n):
    """Return (needs_model_base, bridge_mm) after checking every real path.

    Bead area outside the previous layer's 45-degree envelope alone is not
    a new start: a straight, two-anchor bridge can already be supported.
    Combined coverage is still checked first, including every bridge limit.
    """
    from r2_bricks_gcode import supported
    supported(paths,previous.union(base),h,first=n==0)
    if not n:return False,0.
    try:bridge=supported(paths,previous,h)
    except CatalogError:
        if n<2 or base.is_empty:
            raise CatalogError('Bricks: Modellstuetzstart ohne extrudierten Untergrund')
        return True,0.
    return False,bridge


def _attach(plan,tick,expanded):
    from r2_bricks_gcode import geometry_api,polygons,supported,MAX_MOVES,JOIN_MM
    from r2_bricks_support import deposited,XY_GAP_MM,MAX_SUPPORT_AREA_MM2,MAX_SUPPORT_LAYER_UPDATES
    Polygon,_,_,box,union=geometry_api()
    layers=plan['layers'];h=plan['layer_h'];width=plan['width'];gap=max(width,XY_GAP_MM)
    if h>.24+1e-9:raise CatalogError('Bricks: Modellstuetzen brauchen hoechstens 0.24mm Schichten')
    shapes=[layer['_shape'] for layer in layers]
    lo,hi=plan['bounds'];margin=width if expanded else 0.
    footprint=box(lo[0]-margin,lo[1]-margin,hi[0]+margin,hi[1]+margin)
    exterior=footprint.buffer(2*width,join_style=2)
    from r2_bricks_overlay_budget import SupportOverlays
    overlay=SupportOverlays(tick)
    masks=[Polygon() for _ in layers];requests=[];updates=0
    # The first and last actual empty model layer around every support bead
    # are reserved before printing, not merely annotated in a manifest.
    clear=[]
    for j in range(len(layers)):
        tick()
        # Buffer each layer separately, exactly like the subsequent bead
        # clearance check: miter-buffer(union) is not monotonically equivalent.
        obstacle=union([shape.buffer(gap,join_style=2) for shape in shapes[max(0,j-1):min(len(shapes),j+2)]])
        clear.append(footprint.difference(obstacle))
    for n,layer in enumerate(layers):
        tick()
        if not layer['_needs_support']:continue
        if n<2:raise CatalogError('Bricks: kein Platz fuer Modellstuetze mit freier Trennschicht')
        demand=shapes[n].difference(shapes[n-1].buffer(h+JOIN_MM))
        live=demand.buffer(width,join_style=2).intersection(footprint)
        top=n-2;top_area=0.
        for j in range(top,-1,-1):
            tick();updates+=1
            if updates>MAX_SUPPORT_LAYER_UPDATES:raise CatalogError('Bricks: Modellstuetz-Arbeitsbudget ueberschritten')
            live=overlay.apply('intersection',live,clear[j])
            if j==top:top_area=live.area
            if live.is_empty:break
            masks[j]=overlay.store(j,overlay.apply('union',masks[j],live))
            if masks[j].area>MAX_SUPPORT_AREA_MM2:raise CatalogError('Bricks: Modellstuetzflaechen-Budget ueberschritten')
        if top_area<=1e-8:raise CatalogError('Bricks: kein freier Modellstuetzkopf')
        requests.append(dict(part_layer=n+1,support_last_layer=top+1,z_gap_mm=h,area_mm2=top_area))
    if not requests:
        for layer in layers:layer.pop('_shape');layer.pop('_needs_support')
        plan['support']=dict(mode='MODEL',used=False,xy_gap_mm=gap,z_gap_mm=h,requests=[],moves=0,model_base_layers=[])
        return plan
    model_ink=[]
    for layer in layers:
        tick();model_ink.append(deposited(layer['walls']+layer['fill'],width))
    from r2_bricks_support_hatch import paths as support_paths,start as support_start
    coverage=[];extra=0;model_bases=[];pruned=[];axial_needed=False;support_changes=[]
    for n,(mask,layer) in enumerate(zip(masks,layers)):
        tick();previous=coverage[n-1] if n else Polygon()
        base=model_ink[n-2] if n>=2 else Polygon()
        walls=[];fill=[];ink=Polygon();on_model=False;support_bridge=0.;ordered=False
        if not mask.is_empty:
            keep=[]
            for piece in polygons(mask):
                tick()
                if piece.area<4*width**2 or piece.buffer(-width/2,join_style=2).area<=1e-12:
                    pruned.append(dict(layer=n+1,area_mm2=piece.area))
                else:keep.append(piece)
            mask=union(keep)
        if not mask.is_empty:
            # Prefer lateral access. If any mask is enclosed here, the WHOLE
            # actually printed support needs a downward sweep proof below.
            # No mask fragment is silently dropped to manufacture access.
            free=exterior.difference(shapes[n].buffer(gap,join_style=2))
            reachable=union([piece for piece in polygons(free) if piece.boundary.intersects(exterior.boundary)])
            if mask.difference(reachable.buffer(JOIN_MM)).area>1e-6:
                axial_needed=True
            walls,fill,on_model,support_bridge,ordered,change=support_paths(
                mask,width,bool(n%2),previous,base,h,n,tick,_model_start,overlays=overlay)
            ink=deposited(walls+fill,width)
            if change is not None:support_changes.append(dict(layer=n+1,**change))
            if ink.difference(mask.buffer(JOIN_MM*2)).area>1e-5:
                raise CatalogError('Bricks: Modellstuetzbahn verlaesst freigegebene Flaeche')
            # Current AND adjacent source layers must be empty around supports;
            # only the actual source beads TWO layers below may start a base.
            for j in range(max(0,n-1),min(len(shapes),n+2)):
                if ink.intersection(shapes[j].buffer(gap-JOIN_MM*2,join_style=2)).area>1e-5:
                    raise CatalogError('Bricks: Modellstuetze verletzt Seiten-/Trennschichtabstand')
            if any(p.area<4*width**2 for p in polygons(mask)):
                raise CatalogError('Bricks: Modellstuetz-Auflage zu klein')
            if on_model:
                fresh=ink.difference(previous.buffer(h+JOIN_MM))
                model_bases.append(dict(layer=n+1,source_last_layer=n-1,z_gap_mm=h,area_mm2=fresh.area))
        layer['support_walls']=walls;layer['support_fill']=fill;layer['support_on_model']=on_model;layer['support_bridge_mm']=support_bridge;layer['support_wall_anchors']=ordered
        coverage.append(ink);extra+=sum(len(p)-1 for p in walls+fill)
        if extra+plan['moves']>MAX_MOVES:raise CatalogError('Bricks: Modellstuetz-/Bahnbudget ueberschritten')
    # Retry a rejected source hatch only within its unchanged original core.
    # Walls must already be supported; extra angles cannot hide wall failures.
    from r2_bricks_hatch import anchored
    hatch_changes=[]
    for n,layer in enumerate(layers):
        tick();previous=shapes[n-1] if n else Polygon();head=coverage[n-2] if n>=2 else Polygon()
        old=layer['fill']
        if n:
            fill,bridge,angle=anchored(shapes[n],layer['walls'],old,previous.union(head),h,width,tick)
        else:fill,bridge,angle=old,0.,None
        if angle is not None:
            delta=sum(len(p)-1 for p in fill)-sum(len(p)-1 for p in old)
            if plan['moves']+extra+delta>MAX_MOVES:
                raise CatalogError('Bricks: Modellstuetz-/Bahnbudget ueberschritten')
            plan['moves']+=delta;layer['fill']=fill
            model_ink[n]=deposited(layer['walls']+fill,width)
            selection=angle if isinstance(angle,dict) else dict(angle_deg=angle)
            hatch_changes.append(dict(layer=n+1,old_paths=len(old),new_paths=len(fill),**selection))
        layer['bridge_mm']=bridge
        # The final wall/fill proof above already used only REAL head ink.
        # An empty head can no longer be necessary after a successful retry:
        # previous source / already printed walls supplied all actual anchors.
        # Never preserve an obsolete pre-support demand as fictional contact.
        layer['on_support']=bool(layer['_needs_support']) and not head.is_empty
    if hatch_changes:
        # A source hatch may have been a real support BASE for a later layer.
        # Reprove EVERY support start against the FINAL actual source beads,
        # never retain a start justified only by the superseded hatch.
        model_bases=[]
        for n,layer in enumerate(layers):
            tick()
            previous=coverage[n-1] if n else Polygon()
            base=model_ink[n-2] if n>=2 else Polygon()
            on_model,bridge,ordered=support_start(layer['support_walls'],layer['support_fill'],previous,base,h,n,width,_model_start)
            layer['support_on_model']=on_model;layer['support_bridge_mm']=bridge;layer['support_wall_anchors']=ordered
            if on_model:
                fresh=coverage[n].difference(previous.buffer(h+JOIN_MM))
                model_bases.append(dict(layer=n+1,source_last_layer=n-1,z_gap_mm=h,area_mm2=fresh.area))
    removal=None
    if axial_needed:
        from r2_bricks_removal import downward
        removal=downward(model_ink,coverage,tick,source_masks=shapes)
    for layer in layers:
        layer.pop('_shape');layer.pop('_needs_support')
    layers[0]['brim_walls']=layers[0]['walls']+layers[0]['support_walls']
    nonempty=[ink for ink in coverage if not ink.is_empty]
    if nonempty:
        support_bounds=union(nonempty).bounds
        plan['bounds'][0][0]=min(lo[0],support_bounds[0]);plan['bounds'][0][1]=min(lo[1],support_bounds[1])
        plan['bounds'][1][0]=max(hi[0],support_bounds[2]);plan['bounds'][1][1]=max(hi[1],support_bounds[3])
    plan['moves']+=extra
    plan['support']=dict(mode='MODEL',used=bool(extra),xy_gap_mm=gap,z_gap_mm=h,requests=requests,moves=extra,
                         dense=True,model_base_layers=model_bases,side_access_checked=True,
                         physical_removal_verified=False,bounds_within_source_xy=not expanded,allowed_xy_margin_mm=margin,
                         pruned_unprintable_components=pruned,downward_removal=removal,source_hatch_changes=hatch_changes,
                         support_overlay_budget=overlay.receipt(),
                         support_hatch_changes=support_changes,support_wall_anchor_layers=[i+1 for i,l in enumerate(layers) if l['support_wall_anchors']])
    return plan
