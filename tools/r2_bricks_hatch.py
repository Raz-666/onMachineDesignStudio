"""Bounded alternate hatch directions inside the unchanged source core.

Used only after the original hatch fails the real anchor check. No source wall
is changed, no path clipped/deleted to hide a failure, no nozzle-width change.
"""
from r2_catalog import CatalogError

ANGLES = (0,90,45,135,30,60,120,150)


def anchored(shape,walls,original,substrate,h,width,tick=lambda:None):
    from r2_bricks_gcode import supported,hatch,JOIN_MM
    from shapely.affinity import rotate
    from shapely.geometry import LineString
    try:return original,supported(walls+original,substrate,h),None
    except CatalogError as first:
        # A different infill cannot fix an unsupported source wall.
        supported(walls,substrate,h)
        core=shape.buffer(-width*1.35,join_style=2)
        for angle in ANGLES:
            tick()
            turned=rotate(core,-angle,origin=(0,0))
            fill=[list(rotate(LineString(path),angle,origin=(0,0)).coords)
                  for path in hatch(turned,width,False)]
            # Rotation roundoff cannot admit material outside the same core.
            if any(LineString(path).difference(core.buffer(JOIN_MM)).length>JOIN_MM for path in fill):
                continue
            try:bridge=supported(walls+fill,substrate,h)
            except CatalogError:continue
            return fill,bridge,angle
        raise first
