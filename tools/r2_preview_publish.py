"""Prepare preview siblings inside a private queue staging directory.

Publication is left to the durable output receipt. Each PNG is generated from
its own staged file, never a neighbouring filename or a copied source image.
"""
import os
from r2_path_preview import (gcode_segments, obj_segments, render_png, SegmentSpool,
                             plot_pen_height, plot_filament_height, pen_segments)
from r2_preview_data import is_preview


def prepare(pairs, tmpdir, tick=None, allow_gcode=True, max_entries=512, embed_metadata=True, arc_resolution=None):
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
                           or low.endswith('.stl.gcode') or is_preview(source)):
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
            with SegmentSpool(tmpdir) as segments:
                draw_z=None
                if is_obj:
                    obj_warnings=set()
                    obj_segments(source,tick=tick,segments=segments,spool_dir=tmpdir,
                                 warnings=obj_warnings)
                    warnings=sorted(obj_warnings)
                else:
                    draw_z=plot_pen_height(source)
                    if draw_z is None:
                        _,warnings=gcode_segments(source,tick=tick,segments=segments,
                                                  plot_filament_z=plot_filament_height(source),
                                                  arc_resolution=arc_resolution)
                    else:
                        _,warnings=pen_segments(source,draw_z,tick=tick,segments=segments,
                                                arc_resolution=arc_resolution)
                if not segments:
                    messages.append(('omitted',destination,'no known extruded paths'))
                    continue
                image=render_png(segments,tick=tick,incomplete=bool(warnings))
                if not is_obj and draw_z is None and embed_metadata:
                    # Prefer the same output-derived perspective for Mainsail.
                    from gcode_meta import replace_own_thumbnail, THUMB_SIZE
                    try:
                        thumbnail=render_png(segments,size=THUMB_SIZE,tick=tick,incomplete=bool(warnings))
                        if not replace_own_thumbnail(source,thumbnail):
                            messages.append(('metadata',destination,'no replaceable R2 metadata block'))
                    except (OSError, ValueError, OverflowError, MemoryError) as exc:
                        messages.append(('metadata',destination,str(exc)))
                path=os.path.join(tmpdir,'%04d.png.gcode'%index)
                with open(path,'xb') as stream:
                    stream.write(image);stream.flush();os.fsync(stream.fileno())
                extra.append((path,target));known.add(os.path.abspath(target))
            if warnings:messages.append(('partial',destination,'; '.join(warnings)))
        except (OSError, ValueError, OverflowError, MemoryError) as exc:
            messages.append(('omitted',destination,str(exc)))
    return originals+extra,messages


def ensure_sibling(source, target, tick=None):
    """Add/recover a preview for an already sealed, immutable print file.

    The source bytes are never rewritten. Existing image names are reused only
    when byte-identical; a different user file is never replaced or removed.
    """
    import hashlib
    import tempfile
    def digest(path):
        h=hashlib.sha256()
        with open(path,'rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''):
                if tick:tick()
                h.update(block)
        return h.digest()
    from r2_transform_safety import source_revision
    try:
        revision=source_revision(source)
        original_digest=digest(source)
        stable=source_revision(source)==revision
    except FileNotFoundError:
        stable=False
    if not stable:
        return [('omitted',target,'source changed before preview rendering')]
    with tempfile.TemporaryDirectory(prefix='.r2-preview-',dir=os.path.dirname(os.path.abspath(target))) as temp:
        pairs,notes=prepare([(source,target)],temp,tick=tick,embed_metadata=False)
        if len(pairs)<2:return notes
        # A sidecar is only truthful for the exact file rendered. A durable
        # receipt does not prevent an external writer replacing or editing its
        # published path while this expensive scan is in progress.
        try:
            stable=(source_revision(source)==revision and digest(source)==original_digest
                    and source_revision(source)==revision)
        except FileNotFoundError:
            stable=False
        if not stable:
            return notes+[('omitted',target,'source changed during preview rendering')]
        src,dst=pairs[1]
        try:
            os.link(src,dst,follow_symlinks=False)
            fd=os.open(os.path.dirname(os.path.abspath(dst)),os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
            try:os.fsync(fd)
            finally:os.close(fd)
        except FileExistsError:
            from r2_preview_data import is_preview
            if not is_preview(dst) or digest(src)!=digest(dst):
                notes.append(('omitted',target,'preview name occupied by another file'))
        return notes
