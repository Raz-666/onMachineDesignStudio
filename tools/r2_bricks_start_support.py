"""Opt-in separated bed foundation for a non-flat original source start.

Translate the source rigidly UP by three actual layers. Two planned support
layers below and exactly one empty interface layer; never reshape its bottom.
The common MODEL support planner still proves real deposited heads and access.
"""
from r2_catalog import CatalogError


def prepare(mesh,plan,tick):
    from r2_bricks_orientation import contact
    from r2_bricks_gcode import MAX_LAYERS,geometry_api
    try:
        contact(mesh,plan,tick)
        return False
    except CatalogError as error:
        if str(error) not in (
            'Bricks: Ausrichtung ohne ausreichende ebene Quell-Auflage',
            'Bricks: erste Schicht dieser Ausrichtung ohne belegte Auflage'):
            raise
    if len(plan['layers'])+3>MAX_LAYERS:
        raise CatalogError('Bricks: Startstuetze ueberschreitet Schichtbudget')
    Polygon,*_=geometry_api();h=plan['layer_h'];lift=3*h
    for layer in plan['layers']:
        tick();layer['z']+=lift
    plan['layers'][0]['_needs_support']=True
    prefix=[dict(z=(i+1)*h,walls=[],fill=[],bridge_mm=0.,holes=[],_shape=Polygon(),_needs_support=False) for i in range(3)]
    plan['layers']=prefix+plan['layers']
    plan['bounds'][0][2]-=lift;plan['height']+=lift
    return True


def verify_contact(mesh,plan,tick):
    from r2_bricks_support import deposited
    h=plan['layer_h'];width=plan['width'];layers=plan['layers']
    lift=plan['support'].get('source_z_lift_mm')
    if lift is None or abs(lift-3*h)>1e-9 or len(layers)<4:
        raise CatalogError('Bricks: ungueltiger Startstuetz-Abstand')
    z=min(p[2] for tri in mesh for p in tri)
    if abs(z-plan['bounds'][0][2]-lift)>1e-8:
        raise CatalogError('Bricks: Startstuetze ohne starre Quellanhebung')
    if any(layer['walls'] or layer['fill'] for layer in layers[:3]):
        raise CatalogError('Bricks: Quellmaterial in Startstuetz-Trennschicht')
    ink=[]
    for layer in layers[:2]:
        tick();ink.append(deposited(layer['support_walls']+layer['support_fill'],width))
    interface=deposited(layers[2]['support_walls']+layers[2]['support_fill'],width)
    first=deposited(layers[3]['walls']+layers[3]['fill'],width)
    if any(mask.area<4*width**2 for mask in ink) or interface.intersection(first.buffer(width-2e-4)).area>1e-5:
        raise CatalogError('Bricks: Startstuetze ohne belegte Bettauflage oder freie Trennschicht')
    return ink[0].area
