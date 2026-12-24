"""Offline, bounded STL/ZIP intake by content, even with a .png suffix.

No repair, execution, extraction, catalogue substitution or print publication.
User-supplied variants stay distinct from verified LDraw originals. Normals are
reported; surface winding, coordinates and source bytes are never rewritten.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import struct
import tempfile
import zipfile
from stl_audit import inspect_stl

MAX_BYTES=32*1024*1024
MAX_MEMBERS=64
MAX_TRIANGLES=200000


def read_mesh(raw):
    if not raw or len(raw)>MAX_BYTES:raise ValueError('STL byte budget/empty input')
    if len(raw)>=84 and 84+50*struct.unpack_from('<I',raw,80)[0]==len(raw):
        count=struct.unpack_from('<I',raw,80)[0]
        if not 1<=count<=MAX_TRIANGLES:raise ValueError('STL triangle budget')
        mesh=[]
        for i in range(count):
            v=struct.unpack_from('<12fH',raw,84+50*i)
            if not all(math.isfinite(x) and abs(x)<=10000 for x in v[3:12]):raise ValueError('Invalid STL coordinates')
            mesh.append([tuple(v[j:j+3]) for j in (3,6,9)])
        return mesh,'binary-stl'
    try:lines=[line.strip() for line in raw.decode('ascii').splitlines() if line.strip()]
    except UnicodeError:raise ValueError('Not binary/ASCII STL') from None
    if len(lines)<9 or not lines[0].lower().startswith('solid') or not lines[-1].lower().startswith('endsolid'):
        raise ValueError('Not a complete STL')
    body=lines[1:-1]
    if len(body)%7 or not 1<=len(body)//7<=MAX_TRIANGLES:raise ValueError('ASCII STL triangle grammar/budget')
    mesh=[]
    for i in range(0,len(body),7):
        record=body[i:i+7]
        if (not record[0].lower().startswith('facet normal ') or record[1].lower()!='outer loop' or
            record[5].lower()!='endloop' or record[6].lower()!='endfacet'):raise ValueError('Invalid ASCII STL facet')
        tri=[]
        for line in record[2:5]:
            fields=line.split()
            if len(fields)!=4 or fields[0].lower()!='vertex':raise ValueError('Invalid ASCII STL vertex')
            p=tuple(float(x) for x in fields[1:])
            if any(not math.isfinite(x) or abs(x)>10000 for x in p):raise ValueError('Invalid STL coordinates')
            tri.append(p)
        mesh.append(tri)
    return mesh,'ascii-stl'


def audit_stl(raw):
    mesh,fmt=read_mesh(raw)
    if fmt=='ascii-stl':
        # Never round ASCII coordinates to float32 merely to reuse an auditor.
        points=[p for tri in mesh for p in tri]
        edges=Counter();directed=Counter();faces=Counter();degenerate=0;volumes=[]
        for tri in mesh:
            a,b,c=tri;faces[tuple(sorted(tri))]+=1
            u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
            cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            degenerate+=all(x==0 for x in cross)
            volumes.append(sum(a[i]*(b[(i+1)%3]*c[(i+2)%3]-b[(i+2)%3]*c[(i+1)%3]) for i in range(3))/6)
            for p,q in ((a,b),(b,c),(c,a)):
                edges[tuple(sorted((p,q)))]+=1;directed[p,q]+=1
        audit=dict(triangles=len(mesh),bbox=[[min(p[i] for p in points) for i in range(3)],
                                           [max(p[i] for p in points) for i in range(3)]],
                   boundary_edges=sum(n==1 for n in edges.values()),nonmanifold_edges=sum(n>2 for n in edges.values()),
                   winding_errors=sum(directed[a,b]!=directed[b,a] for a,b in edges),degenerate_faces=degenerate,
                   duplicate_faces=sum(n-1 for n in faces.values()),signed_volume=math.fsum(volumes),
                   topology='exact parsed ASCII coordinates, no float32 conversion',self_intersections='not checked',units='mm (caller convention)')
    else:
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'diagnostic.stl';p.write_bytes(raw);audit=inspect_stl(p)
    return dict(format=fmt,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),audit=audit,
                source_kind='user-supplied variant, not authenticated LDraw',
                coordinates_modified=False,physical_verified=False,print_ready=False)


def inspect_upload(path):
    path=Path(path)
    if path.stat().st_size>MAX_BYTES:raise ValueError('Upload byte budget')
    raw=path.read_bytes()
    if len(raw)>MAX_BYTES:raise ValueError('Upload grew past budget')
    if not zipfile.is_zipfile(io.BytesIO(raw)):
        return dict(file=path.name,**audit_stl(raw))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        if not 1<=len(members)<=MAX_MEMBERS or sum(i.file_size for i in members)>MAX_BYTES:raise ValueError('ZIP member/expanded-byte budget')
        seen=set();reports=[]
        for info in members:
            name=info.filename;p=PurePosixPath(name)
            if (p.name!=name or name in ('.','..') or '\\' in name or name in seen or
                not re.fullmatch(r'[A-Za-z0-9_.-]{1,200}',name) or
                (info.external_attr>>16)&0o170000==0o120000 or info.flag_bits&1):raise ValueError('Unsafe/duplicate ZIP member')
            seen.add(name)
        for info in members:
            name=info.filename;p=PurePosixPath(name)
            with z.open(info) as stream:data=stream.read(MAX_BYTES+1)
            if len(data)!=info.file_size or len(data)>MAX_BYTES:raise ValueError('ZIP expanded-byte mismatch')
            if p.suffix.lower()=='.stl':report=audit_stl(data)
            elif p.suffix.lower()=='.pdf' and data.startswith(b'%PDF-'):
                report=dict(format='pdf',bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),executed=False)
            else:raise ValueError('Unexpected archive content')
            reports.append(dict(file=name,**report))
    return dict(file=path.name,format='zip',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),members=reports,
                crc_checked=True,assembly_verified=False,variants_not_assumed_distinct_parts=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('inputs',nargs='+');args=parser.parse_args()
    print(json.dumps([inspect_upload(p) for p in args.inputs],indent=2,ensure_ascii=False))
