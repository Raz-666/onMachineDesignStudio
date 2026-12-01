"""Deterministic rectangle packing with real footprints, rotation and rejection.

Coordinates include caller-specified adhesion clearance. No silent scaling,
no overlap, no partially accepted item when a plate is full.
"""
import math


def _pack_rectangles(items, bed, margin=6.0, gap=2.0, mode=0):
    if len(bed)!=4 or any(not math.isfinite(float(v)) for v in (*bed,margin,gap)):
        raise ValueError('Invalid plate dimensions')
    x0,y0,x1,y1=map(float,bed)
    if margin<0 or gap<0 or x1-x0<=2*margin or y1-y0<=2*margin:
        raise ValueError('Plate has no usable area')
    free=[(x0+margin,y0+margin,x1-margin,y1-margin)]
    placed=[]
    # Large-first avoids the classic shelf fragment problem; preserve identity.
    prepared=[]
    for index,item in enumerate(items):
        w,h=map(float,item)
        if not all(math.isfinite(v) and v>0 for v in (w,h)):
            raise ValueError('Invalid item footprint')
        prepared.append((index,w,h))
    for index,w,h in sorted(prepared,key=lambda i:(-max(i[1:]),-i[1]*i[2],i[0])):
        options=[]
        for f,(a,b,c,d) in enumerate(free):
            for rotate,(ww,hh) in enumerate(((w,h),(h,w))):
                if ww<=c-a+1e-8 and hh<=d-b+1e-8:
                    options.append((min(c-a-ww,d-b-hh),max(c-a-ww,d-b-hh),b,a,rotate,f,ww,hh))
        if not options:
            raise ValueError('Build plate full: item %d cannot fit (%.2fx%.2fmm)'%(index+1,w,h))
        if mode==1:options=[(long,short,b,a,r,f,w,h) for short,long,b,a,r,f,w,h in options]
        elif mode==2:options=[(b,a,short,long,r,f,w,h) for short,long,b,a,r,f,w,h in options]
        choice=min(options,key=lambda o:(o[2],o[3],o[4],o[0],o[1])) if mode==3 else min(options)
        if mode==1:_,_,b,a,rotate,f,ww,hh=choice
        elif mode==2:b,a,_,_,rotate,f,ww,hh=choice
        else:_,_,b,a,rotate,f,ww,hh=choice
        right,top=a+ww,b+hh
        placed.append(dict(index=index,x=a,y=b,width=ww,height=hh,rotated=bool(rotate)))
        new=[]
        for lx,ly,rx,ry in free:
            # Split every intersecting free rectangle, not only the chosen one.
            if right+gap<=lx or a-gap>=rx or top+gap<=ly or b-gap>=ry:
                new.append((lx,ly,rx,ry));continue
            for rect in ((lx,ly,a-gap,ry),(right+gap,ly,rx,ry),
                         (lx,ly,rx,b-gap),(lx,top+gap,rx,ry)):
                if rect[2]-rect[0]>1e-8 and rect[3]-rect[1]>1e-8:new.append(rect)
        free=[]
        for rect in sorted(set(new)):
            if not any(rect!=o and o[0]<=rect[0] and o[1]<=rect[1] and o[2]>=rect[2] and o[3]>=rect[3] for o in new):
                free.append(rect)
    return sorted(placed,key=lambda p:p['index'])


def pack_rectangles(items,bed,margin=6.0,gap=2.0):
    # Several deterministic heuristics: a single best-short-side choice may
    # rotate identical rectangles and needlessly reject a four-frame plate.
    items=list(items)
    for mode in range(4):
        try:return _pack_rectangles(items,bed,margin,gap,mode)
        except ValueError as error:last=error
    raise last
