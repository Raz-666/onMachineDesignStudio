"""Prepare preview siblings inside a private queue staging directory.

Publication is left to the durable output receipt. Each PNG is generated from
its own staged file, never a neighbouring filename or a copied source image.
"""
import os
from r2_path_preview import gcode_segments, obj_segments, render_png


def prepare(pairs, tmpdir, tick=None, allow_gcode=True, max_entries=256):
    originals=list(pairs)
    if len(originals)>max_entries:
        raise ValueError('durable group exceeds publication limit')
    known={os.path.abspath(dst) for _,dst in originals}
    extra=[]
    messages=[]
    for index,(source,destination) in enumerate(originals):
        low=str(destination).lower()
        is_obj=low.endswith('.obj.gcode')
        if not is_obj and (not allow_gcode or not low.endswith(('.gcode','.gco','.g'))
                           or low.endswith(('.stl.gcode','.png.gcode'))):
            continue
        if len(originals)+len(extra)>=max_entries:
            messages.append(('omitted',destination,'preview receipt is full'))
            continue
        target=destination+'.png.gcode'
        if os.path.abspath(target) in known:
            messages.append(('omitted',destination,'preview conflicts with another output'))
            continue
        try:
            if tick: tick()
            if is_obj:
                segments=obj_segments(source,tick=tick); warnings=[]
            else:
                segments,warnings=gcode_segments(source,tick=tick)
            if not segments:
                messages.append(('omitted',destination,'no known extruded paths'))
                continue
            image=render_png(segments,tick=tick,incomplete=bool(warnings))
            if not is_obj:
                # Prefer the same output-derived perspective for Mainsail.
                # Absence of our metadata block is a normal, nonfatal case.
                from gcode_meta import replace_own_thumbnail, THUMB_SIZE
                try:
                    thumbnail=render_png(segments,size=THUMB_SIZE,tick=tick,incomplete=bool(warnings))
                    if not replace_own_thumbnail(source,thumbnail):
                        messages.append(('metadata',destination,'no replaceable R2 metadata block'))
                except (OSError, ValueError, OverflowError, MemoryError) as exc:
                    messages.append(('metadata',destination,str(exc)))
            path=os.path.join(tmpdir,'%04d.png.gcode'%index)
            with open(path,'xb') as stream:stream.write(image)
            extra.append((path,target));known.add(os.path.abspath(target))
            if warnings:messages.append(('partial',destination,'; '.join(warnings)))
        except (OSError, ValueError, OverflowError, MemoryError) as exc:
            messages.append(('omitted',destination,str(exc)))
    return originals+extra,messages
