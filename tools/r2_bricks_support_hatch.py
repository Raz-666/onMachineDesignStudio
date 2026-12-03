"""Ordered support-wall / support-fill anchors, always from real material.

The emitter prints support walls before support fill. These helpers do not
change any source surface, support clearance, mask, or air-layer rule.
"""
from r2_catalog import CatalogError

ANCHOR_ERRORS = (
    'Bricks: gekruemmte freie Bahn braucht Supports',
    'Bricks: freier Ueberhang ohne zwei Anker - Supports noch nicht erzeugt',
    'Bricks: Bruecke ueber 15mm - Supports noch nicht erzeugt',
)


def start(walls,fill,previous,base,h,n,width,plain):
    """Return (needs_model_base, bridge_mm, used_ordered_wall_proof)."""
    from r2_bricks_gcode import supported
    from r2_bricks_support import deposited
    try:
        on_model,bridge=plain(walls+fill,previous,base,h,n)
        return on_model,bridge,False
    except CatalogError as error:
        if str(error) not in ANCHOR_ERRORS:raise
    ink=deposited(walls,width)
    def ordered(substrate):
        # The later fill is NEVER included in the wall substrate.
        wall_bridge=supported(walls,substrate,h,first=n==0)
        fill_bridge=supported(fill,substrate,h,first=n==0,same_layer=ink)
        return max(wall_bridge,fill_bridge)
    ordered(previous.union(base))
    if not n:return False,0.,True
    try:bridge=ordered(previous)
    except CatalogError:
        if n<2 or base.is_empty:
            raise CatalogError('Bricks: Modellstuetzstart ohne extrudierten Untergrund')
        return True,0.,True
    return False,bridge,True


def paths(mask,width,vertical,previous,base,h,n,tick,plain,*,overlays=None):
    from r2_bricks_support import paths_for
    from r2_bricks_hatch import anchored
    walls,fill=paths_for(mask,width,vertical,overlays=overlays)
    try:
        on_model,bridge,ordered=start(walls,fill,previous,base,h,n,width,plain)
        return walls,fill,on_model,bridge,ordered,None
    except CatalogError as error:
        if str(error) not in ANCHOR_ERRORS:raise
    old_count=len(fill)
    fill,_,selection=anchored(mask,walls,fill,previous.union(base),h,width,tick)
    on_model,bridge,ordered=start(walls,fill,previous,base,h,n,width,plain)
    detail=selection if isinstance(selection,dict) else dict(angle_deg=selection)
    receipt=dict(old_paths=old_count,new_paths=len(fill),**detail)
    return walls,fill,on_model,bridge,ordered,receipt
