"""Conservative direct voxel print: supported columns only, never guessed supports.

Same toolpath occupancy as Blocks STL. Refuses floating/overhanging voxels;
the original STL model route remains available for independent slicing.
"""
import math
import re
from pathlib import Path
from gcode_to_blocks import BlockSettings, GCodeBlockConverter
from r2_output_names import Output, make_name, next_version


def make_print(src, out_dir, x=3, y=3, z=3, layer_h=.2, nozzle=.4,
               material='PLA', bed=(0,0,220,220), include_all=False, tick=lambda:None):
    import r2_postproc as pp
    if not re.fullmatch('[A-Za-z0-9_-]{1,20}',material):raise ValueError('Invalid material')
    cfg=BlockSettings(Path(src),x,y,z,Path(out_dir),include_all)
    converter=GCodeBlockConverter(cfg);cells=converter.scanne_bloecke(tick=tick)
    lo=tuple(min(c[i] for c in cells) for i in range(3))
    cells={tuple(c[i]-lo[i] for i in range(3)) for c in cells}
    if any(c[2]>0 and (c[0],c[1],c[2]-1) not in cells for c in cells):
        raise ValueError('Blocks Druck: schwebende/ueberhaengende Zellen; STL exportieren und Supports slicen')
    if not math.isfinite(layer_h) or not .08<=layer_h<=min(.32,nozzle*.8):raise ValueError('Invalid Blocks layer')
    wid=max(.4,nozzle*1.08)
    cols=max(c[0] for c in cells)+1;rows=max(c[1] for c in cells)+1
    width,height=cols*cfg.x_mm,rows*cfg.y_mm
    x0,y0,x1,y1=bed
    if width+16>x1-x0 or height+16>y1-y0:raise ValueError('Blocks Druck passt mit Brim nicht aufs Bett')
    ox,oy=(x0+x1-width)/2,(y0+y1-height)/2
    layers=int(math.ceil((max(c[2] for c in cells)+1)*cfg.z_mm/layer_h))
    if layers>1500:raise ValueError('Blocks layer budget exceeded')
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    name=lambda v:make_name('Blocks',v,Path(src).stem,['X%g-Y%g-Z%g'%(x,y,z)])
    moves=0
    with Output(out,name(next_version(out))) as result:
        with open(result.path,'w') as fh:
            sink=pp._Sink(fh);a=sink.append;pen=pp._Pen(sink,jump_d=6)
            a('; R2 BLOCKS supported occupancy print; source SHA256 '+converter.source_sha256)
            a(pp.TAG)
            a('_FILE_INFO MATERIAL=%s LAYER_HEIGHT=%g TOTAL_LAYERS=%d LINE_WIDTH=%g NOZZLE=%g SPEED_FIRST=30 TYPES=BRIM,WALL-OUTER,INFILL-SOLID BY_OBJECT=0'%(material,layer_h,layers,wid,nozzle))
            a('EXCLUDE_OBJECT_DEFINE NAME=BLOCKS CENTER=%g,%g POLYGON=[[%.3f,%.3f],[%.3f,%.3f],[%.3f,%.3f],[%.3f,%.3f]]'%((ox+width/2,oy+height/2)+(ox,oy,ox+width,oy,ox+width,oy+height,ox,oy+height)))
            a('PRINT_START MATERIAL=%s LAYER_HEIGHT=%g TOTAL_LAYERS=%d'%(material,layer_h,layers));a('G90');a('M83');a('M107')
            for layer in range(1,layers+1):
                tick();zz=layer*layer_h
                band=min(int((zz-1e-7)/cfg.z_mm),max(c[2] for c in cells))
                mask=[[(c,r,band) in cells for c in range(cols)] for r in range(rows)]
                contours=[[(ox+px*cfg.x_mm,oy+py*cfg.y_mm) for px,py in loop] for loop in pp._cell_contours(mask,0,0,1)]
                a(';LAYER_CHANGE');a('LAYER_MARK');pen.set_z(zz);a('EXCLUDE_OBJECT_START NAME=BLOCKS')
                if layer==1:
                    a(pp._apply_type_lines('BRIM'))
                    for loop in contours:
                        area=sum(loop[i][0]*loop[(i+1)%len(loop)][1]-loop[(i+1)%len(loop)][0]*loop[i][1] for i in range(len(loop)))
                        if area>0:
                            for offset in pp._brim_offsets(wid):pp._emit_loop(pen,pp._poly_offset(loop,offset),layer_h*wid/pp.FIL_AREA,1800)
                a(pp._apply_type_lines('WALL-OUTER'))
                for loop in contours:pp._emit_loop(pen,loop,layer_h*wid/pp.FIL_AREA,3600)
                a(pp._apply_type_lines('INFILL-SOLID'))
                for r,row in enumerate(mask):
                    tick();c=0
                    while c<cols:
                        if not row[c]:c+=1;continue
                        start=c
                        while c<cols and row[c]:c+=1
                        # Raster material runs directly; no links across holes.
                        yy=oy+r*cfg.y_mm+wid/2
                        while yy<oy+(r+1)*cfg.y_mm:
                            moves+=1
                            if moves>1000000:raise ValueError('Blocks print move budget exceeded')
                            p=(ox+start*cfg.x_mm+wid/2,yy);q=(ox+c*cfg.x_mm-wid/2,yy)
                            pen.travel(*p);pen.extrude(*q,math.dist(p,q)*layer_h*wid/pp.FIL_AREA,3600);yy+=wid
                a('EXCLUDE_OBJECT_END NAME=BLOCKS')
            a('M107');a('PRINT_END');sink.flush()
        pp._gen_normalize_speeds(str(result.path))
        published=result.publish()
    return str(published),dict(layers=layers,cells=len(cells),source_sha256=converter.source_sha256,supports='no overhangs accepted')
