#!/usr/bin/env python3
"""Perspective raster of *modelled* G-code extrusion paths or OBJ edges.

Read-only preview core; callers decide how and where to publish the bytes.
No start macros or firmware are executed. Unknown state is not guessed.
Klipper XY, XZ and YZ arcs are represented by short perspective chords.
"""
import math
import struct
import zlib

from r2_shadow import Shadow, COMMAND, parameters

PNG = b'\x89PNG\r\n\x1a\n'
# Production preview spools paths to disk instead of discarding large models.
# Iteration is repeatable, so bounds and both PNG sizes use the same full paths.
import os
import tempfile

class SegmentSpool:
    _record=struct.Struct('<6d')
    def __init__(self, directory=None):
        self.file=tempfile.TemporaryFile(mode='w+b',dir=directory)
        self.count=0
    def append(self, edge):
        self.file.write(self._record.pack(*(edge[0]+edge[1])))
        self.count+=1
    def __len__(self):return self.count
    def __iter__(self):
        self.file.seek(0)
        size=self._record.size
        while True:
            chunk=self.file.read(size*2048)
            if not chunk:break
            if len(chunk)%size:raise OSError('incomplete preview segment spool')
            for values in self._record.iter_unpack(chunk):
                yield (values[:3],values[3:])
    def close(self):self.file.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

class VertexSpool:
    _record=struct.Struct('<3d')
    _cache_size=8192
    def __init__(self, directory=None):
        self.file=tempfile.TemporaryFile(mode='w+b',dir=directory)
        self.count=0
        self.cache=[None]*self._cache_size
    def append(self, vertex):
        self.file.write(self._record.pack(*vertex))
        self.cache[self.count % self._cache_size]=vertex
        self.count+=1
    def __len__(self):return self.count
    def __getitem__(self, index):
        if not 0<=index<self.count:raise IndexError(index)
        if index>=self.count-self._cache_size:return self.cache[index%self._cache_size]
        self.file.flush()
        raw=os.pread(self.file.fileno(),self._record.size,index*self._record.size)
        if len(raw)!=self._record.size:raise OSError('incomplete preview vertex spool')
        return self._record.unpack(raw)
    def close(self):self.file.close()
    def __enter__(self):return self
    def __exit__(self,*args):self.close()


class _PreviewShadow(Shadow):
    """Preview-only Klipper arc handling; does not change modifier analysis.

    Klipper's gcode_arcs supports XY/XZ/YZ IJK arcs in absolute XYZ mode,
    rejects R arcs, and holds the start radius until the final endpoint. Its
    machine-specific segment resolution is not encoded in ordinary G-code.
    """
    _planes={'XY':('X','Y','Z','I','J'),
             'XZ':('X','Z','Y','I','K'),
             'YZ':('Y','Z','X','J','K')}

    def process(self, raw, line_number):
        code=raw.split(';',1)[0]
        match=COMMAND.match(code)
        if not match or not self.enable_arcs:
            return super().process(raw,line_number)
        command=match.group(1).upper()
        if command not in ('G17','G18','G19','G2','G3'):
            return super().process(raw,line_number)
        try:
            params=parameters(code[match.end():])
        except ValueError:
            return super().process(raw,line_number)
        if command in ('G17','G18','G19'):
            if params:return super().process(raw,line_number)
            self.arc_plane={'G17':'XY','G18':'XZ','G19':'YZ'}[command]
            return {'line':line_number,'raw':raw,'kind':'mode','command':command,
                    'arc_plane':self.arc_plane}
        rec={'line':line_number,'raw':raw,'kind':'unknown','command':command,
             'parameters':params}
        plane=self.arc_plane
        allowed=set(('X','Y','Z','I','J','K','E','F'))
        def invalid(reason):
            self.invalidate();rec['reason']=reason+'; state invalidated';return rec
        if (plane not in self._planes or not set(params)<=allowed or self.units_mm is None or
                self.xyz_absolute is not True or any(self.position[a] is None for a in 'XYZ') or
                ('E' in params and self._effective_e_absolute() is None) or
                ('F' in params and params['F']<=0)):
            return invalid('unsupported or incomplete Klipper arc')
        u,v,w,iu,iv=self._planes[plane]
        offu=params.get(iu,0.)*self.units_mm;offv=params.get(iv,0.)*self.units_mm
        if not (offu or offv):return invalid('arc needs a nonzero plane offset')
        start=self.position.copy();end=start.copy()
        for axis in 'XYZ':
            if axis in params:end[axis]=params[axis]*self.units_mm
        cu=start[u]+offu;cv=start[v]+offv
        ru=-offu;rv=-offv;tu=end[u]-cu;tv=end[v]-cv
        radius=math.hypot(ru,rv)
        angle=math.atan2(ru*tv-rv*tu,ru*tu+rv*tv)
        if angle<0:angle+=2*math.pi
        if command=='G2':angle-=2*math.pi
        if angle==0 and start[u]==end[u] and start[v]==end[v]:angle=2*math.pi
        length=radius*abs(angle)
        delta_e,new_e=0.,self.e
        if 'E' in params:
            value=params['E']*self.units_mm
            if self._effective_e_absolute():
                delta_e=None if self.e is None else value-self.e;new_e=value
            else:
                delta_e=value;new_e=None if self.e is None else self.e+value
        feed=params['F']*self.units_mm if 'F' in params else self.feed_mm_min
        if any(x is not None and not math.isfinite(x) for x in
               (*end.values(),cu,cv,radius,angle,length,delta_e,new_e,feed)):
            return invalid('numeric overflow in arc')
        self.position,self.e,self.feed_mm_min=end,new_e,feed
        rec.update(kind='arc',plane=plane,clockwise=command=='G2',start_mm=start,end_mm=end,
                   center_mm={u:cu,v:cv},radius_mm=radius,sweep_rad=angle,
                   arc_length_mm=length,commanded_e_delta_mm=delta_e,feed_mm_min=feed)
        return rec


def _arc_points(record, resolution_mm=1.0, tick=None):
    """Stream planar/helical Klipper arcs as chords without a segment cap."""
    start,end=record['start_mm'],record['end_mm']
    plane=record.get('plane','XY')
    u,v,w=_PreviewShadow._planes[plane][:3]
    cu,cv=record['center_mm'][u],record['center_mm'][v]
    sweep=record['sweep_rad']
    length=math.hypot(record['arc_length_mm'],end[w]-start[w])
    steps=max(1,int(math.floor(length / resolution_mm)))
    radius=math.hypot(start[u]-cu,start[v]-cv)
    angle=math.atan2(start[v]-cv,start[u]-cu)
    yield tuple(start[a] for a in 'XYZ')
    for k in range(1,steps):
        if tick and k%2048==0:tick()
        t=k/float(steps);a=angle+sweep*t
        coords={u:cu+radius*math.cos(a),v:cv+radius*math.sin(a),
                w:start[w]+(end[w]-start[w])*t}
        yield tuple(coords[axis] for axis in 'XYZ')
    yield tuple(end[a] for a in 'XYZ')


def _pairs(points):
    previous=next(points,None)
    for point in points:
        yield previous,point
        previous=point


def gcode_segments(path, max_segments=None, tick=None, segments=None, plot_filament_z=None, arc_resolution=None):
    state = _PreviewShadow(assume_klipper_defaults=True, enable_arcs=True,
                           klipper_passive=True, verified_r2_passive=True)
    segments = [] if segments is None else segments
    warnings = set()
    if arc_resolution is not None and (not math.isfinite(arc_resolution) or arc_resolution <= 0):
        raise ValueError('Ungültige Klipper-Bogenauflösung')
    # Explicit E retraction debt; firmware retracts and macros remain unknown.
    debt = 0.0
    retract_base = None
    retract_active = False
    retract_z_commanded = False
    previous_dot_down = False
    with open(path, 'r', encoding='utf-8', errors='replace') as stream:
        for number, line in enumerate(stream, 1):
            if tick and number % 2048 == 0: tick()
            # The shipped R2 G10/G11 can add an optional Z-hop.  They do
            # not change XY or modal state; Z is unknown while retracted.
            # Only recover it if the command explicitly returned to the base,
            # or the matching G11 undoes a hop with no intervening Z command.
            code=line.split(';',1)[0].strip().upper()
            if code == 'G10':
                previous_dot_down = False
                warnings.add('Firmware-Retract/Z-Hop nur eingeschränkt modelliert')
                if not retract_active:
                    retract_base=state.position['Z'] if state.xyz_absolute is True else None
                    retract_active=True
                    retract_z_commanded=False
                state.invalidate_axes(('Z',))
                continue
            if code == 'G11':
                previous_dot_down = False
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
            was_dot_down = previous_dot_down
            if kind in ('move', 'arc'):
                p = rec.get('parameters', {})
                end_z = rec['end_mm'].get('Z')
                previous_dot_down = (plot_filament_z is not None and kind == 'move' and
                    rec.get('command') == 'G1' and 'Z' in p and not any(k in p for k in ('X','Y','E')) and
                    end_z is not None and abs(end_z - plot_filament_z) < 1e-6)
            elif kind not in ('empty', 'comment'):
                previous_dot_down = False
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
                if arc_resolution is None:
                    warnings.add('Bogenauflösung unbekannt: Klipper-Standard 1 mm angenommen')
                points = lambda: _arc_points(rec, resolution_mm=arc_resolution or 1.0, tick=tick)
            else:
                a=tuple(start[axis] for axis in 'XYZ');b=tuple(end[axis] for axis in 'XYZ')
                points = lambda: iter((a,b))
            # A combined unretract/extrusion move deposits only the latter part.
            # Use two streaming passes rather than materialising long arcs.
            fraction = deposited / e
            lengths=[0, 0.0]
            for a,b in _pairs(points()):
                lengths[0]+=1;lengths[1]+=math.dist(a,b)
            count,length_total=lengths
            if (length_total <= 1e-12 and was_dot_down and kind == 'move' and
                    rec.get('command') == 'G1' and 'E' in rec.get('parameters', {}) and
                    not any(k in rec.get('parameters', {}) for k in ('X','Y','Z'))):
                point=tuple(end[axis] for axis in 'XYZ')
                if max_segments is not None and len(segments) >= max_segments:
                    raise ValueError('Vorschau überschreitet Segmentgrenze')
                segments.append((point,point))
            # Klipper allocates E evenly per arc segment, not in proportion
            # to chord length (the last chord can end at a different radius).
            cut=count * (1.0-fraction)
            for a,b in _pairs(points()):
                if cut >= 1.0:
                    cut -= 1.0
                    continue
                if cut > 0:
                    a = tuple(x + cut * (y-x) for x,y in zip(a,b))
                    cut = 0.0
                if math.dist(a,b) <= 1e-12:
                    continue
                if max_segments is not None and len(segments) >= max_segments:
                    raise ValueError('Vorschau überschreitet Segmentgrenze')
                segments.append((a,b))
    return segments, sorted(warnings)


def _plot_mode_height(path, mode, extrude):
    """Identify only R2-generated plot files with matching mode and header."""
    import re
    with open(path,'r',encoding='utf-8',errors='replace') as stream:
        head=stream.read(262144)
    if not re.search(r'(?m)^; R2-PLOT\b',head):return None
    match=re.search(r'(?im)^; mode:\s*'+mode+r'\s*\|\s*draw Z\s+([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*\|',head)
    starts=re.findall(r'(?im)^_PLOT_START\b([^;\n]*)',head)
    if not match or len(starts)!=1:return None
    words=starts[0].upper().split()
    found=[word for word in words if word.startswith('EXTRUDE=')]
    if found!=['EXTRUDE=%d'%extrude]:return None
    z=float(match.group(1))
    return z if math.isfinite(z) else None


def plot_pen_height(path):
    """Return the drawing height only for an identified R2 pen plot."""
    return _plot_mode_height(path, 'PEN', 0)


def plot_filament_height(path):
    """Return the drawing height only for an identified R2 filament plot."""
    return _plot_mode_height(path, 'FILAMENT', 1)


def pen_segments(path, draw_z, tick=None, segments=None, arc_resolution=None):
    """Render known R2 pen-down movements and tap dots, not travel moves."""
    state=_PreviewShadow(assume_klipper_defaults=True,enable_arcs=True,
                         klipper_passive=True,verified_r2_passive=True)
    segments=[] if segments is None else segments
    warnings={'Stiftposition kann durch Start-/Live-Einstellungen abweichen'}
    if arc_resolution is not None and (not math.isfinite(arc_resolution) or arc_resolution <= 0):
        raise ValueError('Ungültige Klipper-Bogenauflösung')
    with open(path,'r',encoding='utf-8',errors='replace') as stream:
        for number,line in enumerate(stream,1):
            if tick and number%2048==0:tick()
            rec=state.process(line,number);kind=rec['kind']
            if kind in ('unknown','tool'):
                state.units_mm=1.0
                warnings.add('Nicht unterstützter Befehl: Position/Zustand unbekannt')
                continue
            if kind not in ('move','arc'):continue
            start,end=rec['start_mm'],rec['end_mm']
            if any(end[axis] is None for axis in 'XYZ'):continue
            b=tuple(end[axis] for axis in 'XYZ')
            command=rec.get('command','')
            if kind=='arc':
                if arc_resolution is None:
                    warnings.add('Bogenauflösung unbekannt: Klipper-Standard 1 mm angenommen')
                # Only draw chords whose whole physical Z is at pen height.
                for a,b in _pairs(_arc_points(rec,arc_resolution or 1.0,tick=tick)):
                    if abs(a[2]-draw_z)<1e-6 and abs(b[2]-draw_z)<1e-6 and a[:2]!=b[:2]:
                        segments.append((a,b))
                continue
            if command != 'G1' or abs(b[2]-draw_z)>=1e-6:continue
            params=rec.get('parameters',{})
            # The writer emits an explicit G1 Z at each stroke/dot position,
            # including when a prior G0 already moved Z down.
            if 'Z' in params and not any(axis in params for axis in ('X','Y')):
                segments.append((b,b))
            if any(start[axis] is None for axis in 'XYZ'):continue
            a=tuple(start[axis] for axis in 'XYZ')
            if abs(a[2]-draw_z)<1e-6 and a[:2]!=b[:2]:
                segments.append((a,b))
    return segments,sorted(warnings)


def obj_segments(path, max_segments=None, max_vertices=None, tick=None,
                 segments=None, spool_dir=None, warnings=None):
    """Preview OBJ vertices/edges. Unknown directives must not look complete.

    A caller passing a set receives a partial-preview warning. A caller unable
    to report warnings must reject unsupported directives instead. Materials,
    normals and texture coordinates do not alter the wireframe geometry.
    """
    segments=[] if segments is None else segments
    with VertexSpool(spool_dir) as vertices, open(path, 'r', encoding='utf-8', errors='strict') as stream:
        for number,line in enumerate(stream, 1):
            if tick and number % 2048 == 0: tick()
            words=line.split('#',1)[0].split()
            if not words: continue
            if words[0]=='v':
                # An optional homogeneous w, colour extension or malformed
                # point cannot safely be interpreted as plain XYZ.
                if len(words)!=4:raise ValueError('Nicht unterstützter OBJ-Punkt')
                v=tuple(float(x) for x in words[1:4])
                if not all(math.isfinite(x) for x in v):raise ValueError('Nicht endlicher OBJ-Punkt')
                if max_vertices is not None and len(vertices)>=max_vertices:raise ValueError('OBJ-Punktgrenze')
                vertices.append(v)
            elif words[0] in ('f','l'):
                if len(words) < (4 if words[0]=='f' else 3):
                    raise ValueError('Ungültige OBJ-Fläche oder Linie')
                first=previous=None
                for value in words[1:]:
                    i=int(value.split('/')[0]);i=i-1 if i>0 else len(vertices)+i
                    if i<0 or i>=len(vertices):raise ValueError('Ungültiger OBJ-Index')
                    if first is None:first=i
                    if previous is not None:
                        if max_segments is not None and len(segments)>=max_segments:raise ValueError('OBJ-Segmentgrenze')
                        segments.append((vertices[previous],vertices[i]))
                    previous=i
                if words[0]=='f':
                    if max_segments is not None and len(segments)>=max_segments:raise ValueError('OBJ-Segmentgrenze')
                    segments.append((vertices[previous],vertices[first]))
            elif words[0] not in ('vt','vn','o','g','s','usemtl','mtllib'):
                if warnings is None:
                    raise ValueError('Nicht unterstützte OBJ-Anweisung')
                warnings.add('Nicht unterstützte OBJ-Anweisungen: Vorschau unvollständig')
    return segments


def _chunk(tag, data):
    return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)


def render_png(segments, size=512, tick=None, incomplete=False):
    if not segments: return None
    if not 32 <= size <= 1024: raise ValueError('invalid preview size')
    lo=[float('inf')]*3;hi=[float('-inf')]*3
    for index,edge in enumerate(segments):
        if tick and index % 2048 == 0:tick()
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
