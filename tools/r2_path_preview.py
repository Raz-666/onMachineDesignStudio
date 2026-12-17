#!/usr/bin/env python3
"""Perspective raster of *modelled* G-code extrusion paths or OBJ edges.

Read-only preview core; callers decide how and where to publish the bytes.
No start macros or firmware are executed. Unknown state is not guessed.
XY I/J arcs are represented by chords at 0.5 mm resolution.
"""
import math
import struct
import zlib

from r2_shadow import Shadow, sample_arc_points

PNG = b'\x89PNG\r\n\x1a\n'
MAX_SEGMENTS = 150_000


def gcode_segments(path, max_segments=MAX_SEGMENTS, tick=None):
    state = Shadow(assume_klipper_defaults=True, enable_arcs=True,
                   klipper_passive=True, verified_r2_passive=True)
    segments, warnings = [], set()
    # Explicit E retraction debt; firmware retracts and macros remain unknown.
    debt = 0.0
    retract_base = None
    retract_active = False
    retract_z_commanded = False
    with open(path, 'r', encoding='utf-8', errors='replace') as stream:
        for number, line in enumerate(stream, 1):
            if tick and number % 2048 == 0: tick()
            # The shipped R2 G10/G11 can add an optional Z-hop.  They do
            # not change XY or modal state; Z is unknown while retracted.
            # Only recover it if the command explicitly returned to the base,
            # or the matching G11 undoes a hop with no intervening Z command.
            code=line.split(';',1)[0].strip().upper()
            if code == 'G10':
                warnings.add('Firmware-Retract/Z-Hop nur eingeschränkt modelliert')
                if not retract_active:
                    retract_base=state.position['Z'] if state.xyz_absolute is True else None
                    retract_active=True
                    retract_z_commanded=False
                state.invalidate_axes(('Z',))
                continue
            if code == 'G11':
                warnings.add('Firmware-Retract/Z-Hop nur eingeschränkt modelliert')
                if retract_active and retract_base is not None and (
                        not retract_z_commanded or state.position['Z'] == retract_base):
                    state.position['Z']=retract_base
                else:
                    state.invalidate_axes(('Z',))
                retract_active=False
                retract_base=None
                continue
            rec = state.process(line, number)
            kind = rec['kind']
            if retract_active and kind in ('move','arc') and 'Z' in rec.get('parameters',{}):
                retract_z_commanded=True
            if kind in ('unknown','tool'):
                warnings.add('Nicht unterstützter Befehl: Position/Zustand unbekannt')
                debt = 0.0
                retract_active = False
                retract_base = None
                # Klipper rejects inch mode.  Position and both modes remain
                # unknown until the file explicitly re-establishes them.
                state.units_mm = 1.0
                continue
            if kind not in ('move', 'arc'):
                continue
            e = rec.get('commanded_e_delta_mm')
            if e is None:
                warnings.add('Extrusion nicht eindeutig bestimmbar')
                continue
            if e < 0:
                debt += -e
                continue
            deposited = max(0.0, e - debt)
            debt = max(0.0, debt - e)
            if deposited <= 1e-12:
                continue
            start, end = rec['start_mm'], rec['end_mm']
            if any(p[a] is None for p in (start, end) for a in 'XYZ'):
                warnings.add('Bewegung mit unbekannter Achse ausgelassen')
                continue
            if kind == 'arc':
                points = sample_arc_points(rec, resolution_mm=0.5)
            else:
                points = [tuple(start[a] for a in 'XYZ'), tuple(end[a] for a in 'XYZ')]
            # A combined unretract/extrusion move deposits only the latter part.
            # Clipping is done along the modelled polyline, without smoothing.
            fraction = deposited / e
            lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
            cut = sum(lengths) * (1.0 - fraction)
            for a, b, length in zip(points, points[1:], lengths):
                if length <= 1e-12:
                    continue
                if cut >= length:
                    cut -= length
                    continue
                if cut > 0:
                    t = cut / length
                    a = tuple(x + t * (y-x) for x,y in zip(a,b))
                    cut = 0.0
                if len(segments) >= max_segments:
                    raise ValueError('Vorschau überschreitet Segmentgrenze')
                segments.append((a,b))
    return segments, sorted(warnings)


def obj_segments(path, max_segments=MAX_SEGMENTS, max_vertices=300_000, tick=None):
    vertices, segments = [], []
    with open(path, 'r', encoding='utf-8', errors='strict') as stream:
        for number,line in enumerate(stream, 1):
            if tick and number % 2048 == 0: tick()
            words = line.split('#',1)[0].split()
            if not words:
                continue
            if words[0] == 'v' and len(words) >= 4:
                v = tuple(float(x) for x in words[1:4])
                if not all(math.isfinite(x) for x in v):
                    raise ValueError('Nicht endlicher OBJ-Punkt')
                vertices.append(v)
                if len(vertices) > max_vertices: raise ValueError('OBJ-Punktgrenze')
            elif words[0] in ('f', 'l') and len(words) >= 3:
                ids = []
                for value in words[1:]:
                    i = int(value.split('/')[0]); i = i-1 if i > 0 else len(vertices)+i
                    if i < 0 or i >= len(vertices): raise ValueError('Ungültiger OBJ-Index')
                    ids.append(i)
                if words[0] == 'f': ids.append(ids[0])
                for a,b in zip(ids,ids[1:]):
                    if len(segments) >= max_segments: raise ValueError('OBJ-Segmentgrenze')
                    segments.append((vertices[a], vertices[b]))
    return segments


def _chunk(tag, data):
    return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)


def render_png(segments, size=512, tick=None, incomplete=False):
    if not segments: return None
    if not 32 <= size <= 1024: raise ValueError('invalid preview size')
    lo=[float('inf')]*3;hi=[float('-inf')]*3
    for edge in segments:
        for point in edge:
            for i in range(3):
                lo[i]=min(lo[i],point[i]);hi[i]=max(hi[i],point[i])
    center = [(a+b)/2 for a,b in zip(lo,hi)]
    span = max(max(b-a for a,b in zip(lo,hi)),1e-6)
    # Camera looks toward origin from (1,-1,.9); perspective, not isometric.
    rt = math.sqrt(2); eye=(2.8,-2.8,2.52); d=math.sqrt(sum(x*x for x in eye))
    forward=tuple(-x/d for x in eye); right=(1/rt,1/rt,0.0)
    up=(right[1]*forward[2],-right[0]*forward[2],right[0]*forward[1]-right[1]*forward[0])
    def project(p):
        q=tuple((p[i]-center[i])/span-eye[i] for i in range(3))
        depth=sum(q[i]*forward[i] for i in range(3))
        return (sum(q[i]*right[i] for i in range(3))/depth,
                sum(q[i]*up[i] for i in range(3))/depth,depth)
    extent=1e-9
    for index,edge in enumerate(segments):
        if tick and index % 2048 == 0: tick()
        for point in edge:
            projected=project(point)
            extent=max(extent,abs(projected[0]),abs(projected[1]))
    scale=(size*.45)/extent
    pixels=bytearray(bytes((12,19,30))*size*size)
    depthbuf=[float('inf')]*(size*size)
    # Straight segments only: no invented infill or smoothing.
    for index,(start,end) in enumerate(segments):
        if tick and index % 1024 == 0: tick()
        a,b=project(start),project(end)
        x0,y0=size/2+a[0]*scale,size/2-a[1]*scale
        x1,y1=size/2+b[0]*scale,size/2-b[1]*scale
        n=max(1,int(max(abs(x1-x0),abs(y1-y0))))
        for i in range(n+1):
            t=i/n;x=int(round(x0+(x1-x0)*t));y=int(round(y0+(y1-y0)*t))
            if 0<=x<size and 0<=y<size:
                depth=a[2]+(b[2]-a[2])*t; pos=y*size+x
                if depth<depthbuf[pos]:
                    depthbuf[pos]=depth; pixels[pos*3:pos*3+3]=b'\x60\xc8\xf0'
    if incomplete:
        # Orange bar is part of the image, so partial status survives download.
        for y in range(max(3,size//80)):
            pixels[y*size*3:(y+1)*size*3] = bytes((235,145,30))*size
    rows=b''.join(b'\0'+pixels[y*size*3:(y+1)*size*3] for y in range(size))
    from r2_preview_data import mark_png
    return mark_png(PNG+_chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,2,0,0,0))+_chunk(b'IDAT',zlib.compress(rows,6))+_chunk(b'IEND',b''))
