"""Bounded direct occupancy print: supported columns, explicit nozzle/layer policy.

No CAD reconstruction or invented supports. Cell-band boundaries are exact;
bead centers are inset from the material boundary, holes are not fill links.
"""
import math
import re
from pathlib import Path
from gcode_to_blocks import BlockSettings, GCodeBlockConverter
from r2_nozzle import print_profile
from r2_output_names import Output, make_name, next_version

MAX_MOVES = 1000000
MAX_GRID_WORK = 2000000


def make_print(src, out_dir, x=3, y=3, z=3, layer_h=None, nozzle=.4,
               material='PLA', bed=(0,0,220,220), include_all=False, tick=lambda:None,
               feature_zuordnung=None):
    import r2_postproc as pp
    try:
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
    except ImportError as exc:
        raise RuntimeError('Blocks PRINT requires Shapely in the watcher Python; Debian/Pi: sudo apt install python3-shapely') from exc
    from r2_bricks_gcode import hatch, polygons
    profile=print_profile(nozzle,layer_h)
    if not isinstance(material,str) or not re.fullmatch('[A-Za-z0-9_-]{1,20}',material):raise ValueError('Invalid material')
    if (not isinstance(bed,(list,tuple)) or len(bed)!=4 or
        any(type(v) not in (int,float) or not math.isfinite(v) for v in bed) or
        bed[2]<=bed[0] or bed[3]<=bed[1]):raise ValueError('Invalid Blocks bed')
    cfg=BlockSettings(Path(src),x,y,z,Path(out_dir),include_all)
    converter=GCodeBlockConverter(cfg,feature_zuordnung=feature_zuordnung);cells=converter.scanne_bloecke(tick=tick)
    if not cells:raise ValueError('Blocks: no deposited cells')
    lo=tuple(min(c[i] for c in cells) for i in range(3))
    cells={tuple(c[i]-lo[i] for i in range(3)) for c in cells}
    if any(c[2]>0 and (c[0],c[1],c[2]-1) not in cells for c in cells):
        raise ValueError('Blocks Druck: schwebende/ueberhaengende Zellen; STL exportieren und Supports slicen')
    wid=profile['width']
    cols=max(c[0] for c in cells)+1;rows=max(c[1] for c in cells)+1
    width,height=cols*cfg.x_mm,rows*cfg.y_mm
    x0,y0,x1,y1=bed
    if width+16>x1-x0 or height+16>y1-y0:raise ValueError('Blocks Druck passt mit Brim nicht aufs Bett')
    ox,oy=(x0+x1-width)/2,(y0+y1-height)/2
    # Each voxel band ends at its true Z, never extends into the next band.
    steps=math.ceil(cfg.z_mm/profile['layer_h']-1e-10)
    actual_h=cfg.z_mm/steps
    if actual_h<.08:raise ValueError('Blocks band needs layers below 0.08 mm')
    bands=max(c[2] for c in cells)+1;layers=bands*steps
    if layers>1500:raise ValueError('Blocks layer budget exceeded')
    if cols*rows*bands>MAX_GRID_WORK:raise ValueError('Blocks grid work budget exceeded')
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    name=lambda v=None:make_name('Blocks',Path(src).stem,['X%g-Y%g-Z%g'%(x,y,z),'N%g'%nozzle])
    moves=0
    def emit(paths,pen,e_per_mm,feed):
        nonlocal moves
        for path in paths:
            tick();moves+=len(path)-1
            if moves>MAX_MOVES:raise ValueError('Blocks print move budget exceeded')
            if any(not(x0<=px<=x1 and y0<=py<=y1) for px,py in path):raise ValueError('Blocks path outside bed')
            pen.travel(*path[0])
            for a,b in zip(path,path[1:]):pen.extrude(*b,math.dist(a,b)*e_per_mm,feed)
    with Output(out,name()) as result:
        with open(result.path,'w') as fh:
            sink=pp._Sink(fh);a=sink.append;pen=pp._Pen(sink,jump_d=6)
            a('; R2 BLOCKS supported occupancy print; source SHA256 '+converter.source_sha256)
            a(pp.TAG)
            a('_FILE_INFO MATERIAL=%s LAYER_HEIGHT=%.8f TOTAL_LAYERS=%d LINE_WIDTH=%g NOZZLE=%g SPEED_FIRST=30 TYPES=BRIM,WALL-OUTER,INFILL-SOLID BY_OBJECT=0'%(material,actual_h,layers,wid,nozzle))
            a('EXCLUDE_OBJECT_DEFINE NAME=BLOCKS CENTER=%g,%g POLYGON=[[%.3f,%.3f],[%.3f,%.3f],[%.3f,%.3f],[%.3f,%.3f]]'%((ox+width/2,oy+height/2)+(ox,oy,ox+width,oy,ox+width,oy+height,ox,oy+height)))
            a('PRINT_START MATERIAL=%s LAYER_HEIGHT=%.8f TOTAL_LAYERS=%d'%(material,actual_h,layers));a('G90');a('M83');a('M107')
            for band in range(bands):
                tick()
                mask=[]
                for r in range(rows):
                    tick();mask.append([(c,r,band) in cells for c in range(cols)])
                loops=[[(ox+px*cfg.x_mm,oy+py*cfg.y_mm) for px,py in loop] for loop in pp._cell_contours(mask,0,0,1)]
                positive=[];negative=[]
                for loop in loops:
                    area=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(loop,loop[1:]+loop[:1]))
                    (positive if area>0 else negative).append(Polygon(loop))
                shape=unary_union([p.difference(unary_union([h for h in negative if p.contains(h)])) for p in positive])
                if shape.is_empty or not shape.is_valid:raise ValueError('Blocks invalid occupancy contour')
                center=shape.buffer(-wid/2,join_style=2)
                if (center.is_empty or any(center.intersection(p).is_empty for p in polygons(shape)) or
                    sum(len(p.interiors) for p in polygons(center))!=sum(len(p.interiors) for p in polygons(shape))):
                    raise ValueError('Blocks detail lost at nozzle width')
                walls=[]
                for p in polygons(center):
                    walls.append(list(p.exterior.coords));walls.extend(list(r.coords) for r in p.interiors)
                fills=hatch(shape.buffer(-wid*1.35,join_style=2),wid)
                brim=[]
                if band==0:
                    for offset in pp._brim_offsets(wid):
                        brim.extend(list(p.exterior.coords) for p in polygons(shape.buffer(offset,join_style=2)))
                for local in range(1,steps+1):
                    tick();layer=band*steps+local;zz=band*cfg.z_mm+local*actual_h
                    a(';LAYER_CHANGE');a('LAYER_MARK');pen.set_z(zz);a('EXCLUDE_OBJECT_START NAME=BLOCKS')
                    if layer==1:
                        a(pp._apply_type_lines('BRIM'));emit(brim,pen,actual_h*wid/pp.FIL_AREA,1800)
                    a(pp._apply_type_lines('WALL-OUTER'));emit(walls,pen,actual_h*wid/pp.FIL_AREA,3600)
                    a(pp._apply_type_lines('INFILL-SOLID'));emit(fills,pen,actual_h*wid/pp.FIL_AREA,3600)
                    a('EXCLUDE_OBJECT_END NAME=BLOCKS')
            a('M107');a('PRINT_END');sink.flush()
        tick();pp._gen_normalize_speeds(str(result.path));tick()
        published=result.publish()
    return str(published),dict(layers=layers,cells=len(cells),source_sha256=converter.source_sha256,
                               nozzle=nozzle,line_width=wid,layer_h=actual_h,height_mm=bands*cfg.z_mm,
                               supports='no overhangs accepted')
