#!/usr/bin/env python3
"""Practical source-mesh production, separate from the exact-source planner.

CuraEngine supplies supports/mesh union/thin walls. No scaling, hole filling,
clutch offsets, printer access or auto-start. Decorations become the requested
body color. Input geometry is retained; sub-nozzle details may not print.
"""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import tarfile
import tempfile
import time
import urllib.request
import zipfile

from r2_catalog import (CatalogError, CatalogSourceMissing, CatalogMappingUnavailable,
                        CatalogInventoryUnavailable, require_part_inventory, atomic, identifier, local_root)
from r2_nozzle import print_profile
from r2_part_uploads import read_mesh, MAX_BYTES
from r2_plate_layout import pack_rectangles
from r2_bricks_orientation import bounds, rotate, ROTATIONS

PACKAGE_SHA='2dfed743cfb809ee5ce35add8898065c469a5f3af0dd8cbacd9600e766b40e12'
PACKAGE_URL='https://registry.npmjs.org/cura-wasm/-/cura-wasm-1.5.2.tgz'
ENGINE_FILES=('src/CuraEngine.js','src/definitions/fdmprinter.def.json',
              'src/definitions/fdmextruder.def.json','LICENSE','README.md')
MINIFIG=('3626a_fixed.stl','973_fixed.stl','970_fixed.stl','971_lp_fixed.stl',
         '972_lp_fixed.stl','981_lp_fixed.stl','982_lp_fixed.stl','983_lp_fixed.stl')
SOURCES={'32607':('32607_fixed.stl','578ded85a15f3794543099ab6e98fa0308d5b7ef283b75fcb4be429581a6b0ef'),
         '93061':('93061_fixed.stl','b6f409c1d10d6f01a4b5211d567b0dbb1ae3bd8d365a6a5b560b8b20d409abd1')}
MAX_PLATE_TRIANGLES=180000
MAX_INSTANCES=100000
MAX_JOB_BYTES=4*1024**3
PRODUCER_SHA=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def sha(raw):return hashlib.sha256(raw).hexdigest()


def engine_root():
    return Path(os.environ.get('R2_PRACTICAL_HOME',local_root()/'practical'))


def install_engine(archive=None):
    """Explicit setup only. Verify tarball before reading five named members."""
    if archive is None:
        with urllib.request.urlopen(PACKAGE_URL,timeout=120) as response:
            raw=response.read(24*1024**2+1)
    else:
        if Path(archive).stat().st_size>24*1024**2:raise CatalogError('Slicer package byte budget')
        raw=Path(archive).read_bytes()
    if sha(raw)!=PACKAGE_SHA:raise CatalogError('Slicer package checksum mismatch')
    root=engine_root();root.mkdir(parents=True,exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
        files={}
        for name in ENGINE_FILES:
            member=archive.getmember('package/'+name)
            if not member.isfile() or member.size>20*1024**2:raise CatalogError('Invalid engine member')
            data=archive.extractfile(member).read();files[name]=sha(data)
            atomic(root/'engine'/name,data)
    atomic(root/'engine.json',json.dumps(dict(package='cura-wasm@1.5.2',package_sha256=PACKAGE_SHA,
           url=PACKAGE_URL,files=files,upstream_source='https://github.com/Cloud-CNC/cura-wasm',
           license='Engine AGPL-3.0-or-later; definitions LGPL-3.0-or-later; wrapper MIT')).encode())
    return root/'engine'


def checked_engine():
    root=engine_root()
    try:
        data=json.loads((root/'engine.json').read_text())
        if data['package_sha256']!=PACKAGE_SHA or set(data['files'])!=set(ENGINE_FILES):raise ValueError()
        for name in ENGINE_FILES:
            if sha((root/'engine'/name).read_bytes())!=data['files'][name]:raise ValueError()
    except (OSError,ValueError,KeyError,TypeError):
        raise CatalogError('Praxis-Slicer fehlt: python3 tools/r2_practical.py setup (Node.js erforderlich)') from None
    if not shutil.which('node'):raise CatalogError('Praxis-Slicer braucht Node.js (node)')
    return root/'engine/src'


def import_minifig(path):
    """User explicitly imports their own NC-SA archive; no archive extraction."""
    if Path(path).stat().st_size>MAX_BYTES:raise CatalogError('Minifig ZIP byte budget')
    with zipfile.ZipFile(path) as archive:
        infos=archive.infolist()
        if len(infos)>64 or sum(i.file_size for i in infos)>64*1024**2:raise CatalogError('Minifig ZIP budget')
        members={}
        for name in MINIFIG:
            matches=[i for i in infos if Path(i.filename).name==name]
            if len(matches)!=1 or matches[0].file_size>MAX_BYTES:raise CatalogError('Minifig variant missing/ambiguous: '+name)
            raw=archive.read(matches[0]);read_mesh(raw);members[name]=raw
    root=engine_root()/'minifig';root.mkdir(parents=True,exist_ok=True)
    manifest=dict(source='thall72, Printables model 457913',license='CC-BY-NC-SA-4.0',
                  url='https://www.printables.com/model/457913-lego-compatible-classic-minifig-complete',
                  variant='LP family: 3626a,973,970,971/972/981/982/983_lp; two hands',
                  assembly_fit_verified=False,files={name:sha(raw) for name,raw in members.items()})
    for name,raw in members.items():atomic(root/name,raw)
    atomic(root/'source.json',json.dumps(manifest,indent=2).encode())
    return root


def minifig_rows():
    return [dict(id=name.removesuffix('_fixed.stl').removesuffix('_lp_fixed.stl'),
                 color=str(color),quantity=2 if name=='983_lp_fixed.stl' else 1,
                 data=dict(part_num=name.split('_')[0]),local_minifig=name)
            for name,color in zip(MINIFIG,(14,4,1,1,1,4,4,14))]


def source_mesh(http,row,tick):
    require_part_inventory(row.get('data', {}))
    name=row.get('local_minifig')
    if name is not None:
        if name not in MINIFIG:raise CatalogError('Unknown minifig source')
        root=engine_root()/'minifig'
        try:
            bundle=row.get('local_minifig_bundle')
            if bundle:
                with zipfile.ZipFile(bundle) as archive:
                    infos=archive.infolist()
                    if len(infos)!=len(MINIFIG)+1 or sum(i.file_size for i in infos)>len(MINIFIG)*MAX_BYTES+65536:
                        raise ValueError('invalid minifig bundle')
                    for member in ('source.json',*MINIFIG):
                        if sum(i.filename==member for i in infos)!=1:raise ValueError('invalid minifig member')
                    manifest=json.loads(archive.read('source.json'));raw=archive.read(name)
            else:
                manifest=json.loads((root/'source.json').read_text());raw=(root/name).read_bytes()
            if len(raw)>MAX_BYTES or sha(raw)!=manifest['files'][name]:raise ValueError()
        except (OSError,ValueError,KeyError,zipfile.BadZipFile):
            raise CatalogError('Minifig importieren: python3 tools/r2_practical.py import-minifig minifig.zip') from None
        mesh,_=read_mesh(raw)
        return mesh,dict(kind='user-upload-minifig',file=name,sha256=sha(raw),license='CC-BY-NC-SA-4.0',
                         attribution=manifest['source'],url=manifest['url'])
    ident=identifier(row['id'])
    if ident in SOURCES:
        name,digest=SOURCES[ident]
        raw=(Path(__file__).resolve().parent.parent/'reference-models/thall72'/name).read_bytes()
        if sha(raw)!=digest:raise CatalogError('Uploaded part checksum mismatch')
        mesh,_=read_mesh(raw)
        return mesh,dict(kind='user-upload-variant',file=name,sha256=digest,license='CC0',
                         attribution='thall72',not_authenticated_ldraw_original=True)
    from lego_rebrickable_ldraw_catalog import part_mesh
    from r2_practical_sources import SupplementalHTTP, ExactIdHTTP
    if not isinstance(http,SupplementalHTTP):http=SupplementalHTTP(http)
    source_http=ExactIdHTTP(http)
    try:
        mesh,provenance=source_http.part_mesh(part_mesh,row['data'],tick)
        return mesh,dict(kind='ldraw-same-id-unverified-mapping' if source_http.fallback_ids else 'ldraw-source',
                         source=http.annotate(provenance),
                         mapping_note='Same part number; Rebrickable mapping unavailable, verify fit' if source_http.fallback_ids else 'Rebrickable LDraw mapping',
                         appearance='body color; decorations omitted')
    except (CatalogSourceMissing, CatalogMappingUnavailable) as original_error:
        # Only explicit, identified alternatives are allowed. A permanently
        # unavailable catalogue mapping need not suppress an available known
        # substitute, but it must not be described as a verified missing part.
        # Transient failures remain retryable and never enter this branch.
        from r2_part_alternates import alternatives, REPOSITORY, REVISION, MEMBER, SHA256
        match=re.fullmatch(r'([0-9]+[a-z]?)(?:pr|pat)[0-9]+',ident)
        aliases={'64567':'64567a','75c20':'76276','13591':'30088'}
        candidates=[]
        if match:candidates.append((match[1],'pattern',None))
        elif ident in aliases:candidates.append((aliases[ident],'alias',None))
        # Optional pinned catalogue evidence, never a recursive substitution.
        # Each candidate still goes through the real source loader and remains
        # explicitly marked as an unverified alternative.
        for relation,base in alternatives(ident):
            if base!=ident and all(c[0]!=base for c in candidates):
                candidates.append((base,'relationship',relation))
        for base,method,relation in candidates:
            tick();base_start=len(source_http.fallback_ids)
            try:
                mesh,provenance=source_http.part_mesh(part_mesh,dict(part_num=base),tick)
            except (CatalogSourceMissing,CatalogMappingUnavailable):
                continue
            base_unverified=bool(source_http.fallback_ids[base_start:])
            patterned=method=='pattern' or (method=='relationship' and relation=='P')
            related=method=='relationship'
            is_13591=ident=='13591' and base=='30088'
            evidence=(dict(repository=REPOSITORY,revision=REVISION,member=MEMBER,sha256=SHA256,
                           relation=relation if related else 'A',child=ident,parent=base)
                      if related or is_13591 else None)
            return mesh,dict(kind='practical-undecorated-base' if patterned else
                                  'practical-alternate-mold' if is_13591 or related else 'ldraw-explicit-alias',
                             requested_part=ident,base_part=base,source=http.annotate(provenance),
                             original_mapping_unverified=isinstance(original_error,CatalogMappingUnavailable),
                             mapping_evidence=('catalogue relationship '+relation if related else
                                 'Rebrickable A relationship: 13591 -> 30088, squared/rounded trigger alternative' if is_13591 else
                                 'explicit undecorated-base alternative' if patterned else 'LDraw Rebrickable keyword on '+base),
                             appearance='printed pattern omitted; base geometry only' if patterned else 'body color',
                             exact_source_alias=(method=='alias' and not is_13591 and not base_unverified
                                                 and not isinstance(original_error,CatalogMappingUnavailable)),
                             mapping_note='Same LDraw ID, catalogue mapping unavailable' if base_unverified else 'Catalogue mapping available',
                             shape_difference='squared/thick requested trigger/base replaced by rounded/thin alternate' if is_13591 else None,
                             relationship_source=evidence)
        raise original_error


def substitution_notes(rows):
    """Human-readable, non-certifying per-row notes for known alternatives."""
    labels={'practical-undecorated-base':'unbedruckte Basis',
            'practical-alternate-mold':'alternative Form',
            'ldraw-explicit-alias':'alternative Quell-ID'}
    notes=[]
    for row in rows:
        geometry=row.get('geometry',{})
        label=labels.get(geometry.get('kind'))
        if not label:continue
        requested=identifier(geometry['requested_part'])
        base=identifier(geometry['base_part'])
        color=str(row['color'])
        if not re.fullmatch(r'[0-9]{1,6}',color):raise CatalogError('Praxis: ungueltige Farbe')
        count=row['quantity']
        if type(count) is not int or not 1<=count<=MAX_INSTANCES:raise CatalogError('Praxis: ungueltige Menge')
        extra='; Original-Katalogzuordnung ungeprueft' if geometry.get('original_mapping_unverified') else ''
        notes.append('- %d x %s, Farbe %s: %s %s statt angeforderter Geometrie%s; Passung nicht geprueft.' %
                     (count,requested,color,label,base,extra))
    return notes


def orient(mesh,mode):
    if mode=='AUTO':
        # Practical heuristic, not an assembly/overhang proof: shortest Z wins.
        choices=[]
        for key,matrix in ROTATIONS.items():
            candidate=rotate(mesh,matrix);lo,hi=bounds(candidate)
            choices.append((hi[2]-lo[2],key,candidate))
        _,mode,mesh=min(choices,key=lambda x:(x[0],x[1]))
    elif mode in ROTATIONS:mesh=rotate(mesh,ROTATIONS[mode])
    else:raise CatalogError('Unknown practical pose')
    lo,hi=bounds(mesh)
    return [[tuple(p[i]-lo[i] for i in range(3)) for p in tri] for tri in mesh], [hi[i]-lo[i] for i in range(3)],mode


def write_stl(path,mesh):
    if not 1<=len(mesh)<=MAX_PLATE_TRIANGLES:raise CatalogError('Praxis: Platten-Dreiecksbudget')
    with Path(path).open('wb') as out:
        out.write(b'R2 practical source geometry; mm'.ljust(80,b' '));out.write(struct.pack('<I',len(mesh)))
        for tri in mesh:
            a,b,c=tri;u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
            normal=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
            length=math.sqrt(sum(x*x for x in normal))
            normal=[x/length for x in normal] if length else [0,0,0]
            out.write(struct.pack('<12fH',*normal,*(x for p in tri for x in p),0))


def cura_settings(settings):
    n=settings['nozzle'];h=settings['layer_h'];w=n*1.08
    x0,y0,x1,y1=settings['bed'];speed=min(35.,settings['max_velocity'])
    material=settings.get('material', 'PLA')
    temperatures={'PLA':(205,60),'PETG':(235,80),'ABS':(245,100),'ASA':(250,100),'TPU':(225,50)}
    hotend,bed_temp=temperatures[material]
    gap=h*2 if material in ('PETG','TPU') else h
    support_mode=settings.get('support_mode','MODEL')
    values=dict(machine_width=x1-x0,machine_depth=y1-y0,machine_height=settings['max_z'],
        machine_center_is_zero=True,machine_extruder_count=1,machine_gcode_flavor='RepRap (Marlin/Sprinter)',
        machine_start_gcode='G90\nM83',machine_end_gcode='M400',machine_heated_bed=True,
        machine_nozzle_size=n,material_diameter=1.75,layer_height=h,layer_height_0=h,
        wall_line_count=3,top_layers=4,bottom_layers=4,infill_sparse_density=20,infill_line_distance=w*5,
        speed_print=speed,speed_wall=min(20,speed),speed_wall_0=min(15,speed),speed_wall_x=min(20,speed),
        speed_topbottom=min(20,speed),speed_infill=speed,speed_layer_0=min(12,speed),
        speed_print_layer_0=min(12,speed),speed_travel=min(100,settings['max_velocity']),
        speed_support=min(25,speed),speed_support_infill=min(25,speed),speed_support_interface=min(20,speed),
        material_print_temperature=hotend,material_print_temperature_layer_0=hotend,
        material_bed_temperature=bed_temp,material_bed_temperature_layer_0=bed_temp,
        retraction_enable=False,relative_extrusion=True,support_enable=support_mode!='OFF',
        support_type='everywhere' if support_mode=='MODEL' else 'buildplate',
        support_structure='normal',support_angle=50,support_pattern='zigzag',support_z_distance=gap,
        support_top_distance=gap,support_bottom_distance=gap,support_xy_distance=n,support_line_distance=w*4,
        support_initial_layer_line_distance=w*4,support_interface_enable=True,support_roof_enable=True,
        support_bottom_enable=True,support_roof_height=h*2,support_bottom_height=h*2,
        support_roof_line_distance=w,support_bottom_line_distance=w,support_join_distance=n,
        support_bottom_stair_step_height=h,support_bottom_stair_step_width=n,
        support_offset=0,adhesion_type='brim',brim_line_count=5,brim_width=w*5,
        skirt_brim_minimal_length=0,brim_outside_only=True,mesh_position_x=0,mesh_position_y=0,
        mesh_position_z=0,center_object=False,meshfix_union_all=True,meshfix_union_all_remove_holes=False,
        meshfix_maximum_resolution=.02,meshfix_maximum_deviation=.02,meshfix_maximum_travel_resolution=.1,
        filter_out_tiny_gaps=False,fill_outline_gaps=True,print_thin_walls=True,
        minimum_polygon_circumference=.01,xy_offset=0,xy_offset_layer_0=0,hole_xy_offset=0,
        magic_mesh_surface_mode='normal',acceleration_enabled=False,jerk_enabled=False)
    for key in ('line_width','wall_line_width','wall_line_width_0','wall_line_width_x','skin_line_width',
                'infill_line_width','support_line_width','support_interface_line_width','skirt_brim_line_width'):
        values[key]=w
    return values


def _run_slicer(engine,stl,raw,settings,tick):
    request=raw.with_suffix('.request.json');log=raw.with_suffix('.slicer.txt')
    atomic(request,json.dumps(dict(engine_dir=str(engine.resolve()),input=str(stl.resolve()),
           output=str(raw.resolve()),settings=cura_settings(settings),package_sha256=PACKAGE_SHA),allow_nan=False).encode())
    command=['node','--max-old-space-size=512',str(Path(__file__).with_name('r2_cura_engine.cjs')),str(request)]
    with log.open('wb') as stream:
        process=subprocess.Popen(command,stdout=stream,stderr=stream)
        started=time.monotonic()
        try:
            while process.poll() is None:
                tick()
                if time.monotonic()-started>600:raise CatalogError('Praxis-Slicer Zeitlimit')
                time.sleep(.1)
            if process.returncode or not raw.is_file():raise CatalogError('Praxis-Slicer fehlgeschlagen; slicer.txt lesen')
        finally:
            if process.poll() is None:
                process.terminate()
                try:process.wait(timeout=3)
                except subprocess.TimeoutExpired:process.kill();process.wait()
    if raw.stat().st_size>128*1024**2:raise CatalogError('Praxis-G-Code Dateibudget')


def run_slicer(engine,stl,raw,settings,tick):
    """Private exact-input raw cache, never a published partial print job.

    Real output is still scanned/wrapped for the requested plate. Cache keys
    bind actual STL bytes, full slicer settings, pinned engine and adapter.
    Completed earlier work survives a later failed/cancelled whole set.
    """
    profile=json.dumps(cura_settings(settings),sort_keys=True,separators=(',',':')).encode()
    key=sha(stl.read_bytes()+profile+PACKAGE_SHA.encode()+Path(__file__).with_name('r2_cura_engine.cjs').read_bytes())
    cache=engine_root()/'slice-cache';cached=cache/(key+'.raw');receipt=cache/(key+'.json')
    try:
        record=json.loads(receipt.read_text())
        if cached.stat().st_size<=128*1024**2:
            data=cached.read_bytes()
            if record.get('key')==key and sha(data)==record['raw_sha256']:
                tick();atomic(raw,data)
                raw.with_suffix('.slicer.txt').write_text('R2 exact-input slice cache hit '+key+'\n')
                return
    except (OSError,ValueError,KeyError,TypeError):pass
    _run_slicer(engine,stl,raw,settings,tick);tick()
    cache.mkdir(parents=True,exist_ok=True)
    if (sum(f.stat().st_size for f in cache.glob('*.raw'))+raw.stat().st_size<=512*1024**2 and
            shutil.disk_usage(cache).free>256*1024**2+raw.stat().st_size):
        data=raw.read_bytes();atomic(cached,data)
        atomic(receipt,json.dumps(dict(key=key,raw_sha256=sha(data),package_sha256=PACKAGE_SHA,
                                       private_intermediate=True,not_a_complete_job=True)).encode())


def wrap_gcode(raw,path,settings,instances):
    """Independently scan real moves; discard slicer heater/home/end commands."""
    source=raw.read_text();match=re.search(r'^;LAYER_COUNT:(\d+)$',source,re.M)
    if not match or not 1<=int(match[1])<=4000:raise CatalogError('Praxis: leere Schichten')
    layers=int(match[1]);n=settings['nozzle'];h=settings['layer_h'];bed=settings['bed'];material=settings['material']
    commands=['; R2 practical CuraEngine: source scale, supports, body color only',
              '; Sub-nozzle details may be omitted; detach brim/supports; fit not physically verified',
              '; R2-POSTPROC v5',
              '_FILE_INFO MATERIAL=%s LAYER_HEIGHT=%g TOTAL_LAYERS=%d LINE_WIDTH=%g NOZZLE=%g SPEED_FIRST=12 TYPES=BRIM,WALL-OUTER,WALL-INNER,INFILL-SPARSE,INFILL-SOLID,SUPPORT BY_OBJECT=0'%(material,h,layers,n*1.08,n),
              'PRINT_START MATERIAL=%s LAYER_HEIGHT=%g TOTAL_LAYERS=%d'%(material,h,layers),
              'G90','M83','G92 E0','M204 S%g'%settings['max_accel'],'APPLY_TYPE TYPE=WALL-OUTER']
    xyz=[None,None,None];extrusions=0;coverage=Counter();observed_lo=[math.inf]*3;observed_hi=[-math.inf]*3
    active=False;last_layer=-1
    for line in source.splitlines():
        if line.startswith(';LAYER:'):
            layer=int(line.split(':')[1])
            if layer<0:raise CatalogError('Praxis: unerwartetes Raft')
            active=True;last_layer=layer
            commands+=[';LAYER_CHANGE','LAYER_MARK N=%d'%(layer+1)]
        if not active:continue
        if line.startswith(';TYPE:'):
            kind=line.split(':',1)[1]
            mapping={'SKIRT':'BRIM','WALL-OUTER':'WALL-OUTER','WALL-INNER':'WALL-INNER',
                     'SKIN':'INFILL-SOLID','FILL':'INFILL-SPARSE','SUPPORT':'SUPPORT','SUPPORT-INTERFACE':'SUPPORT'}
            if kind not in mapping:raise CatalogError('Praxis: unerwarteter Bahntyp')
            commands.extend([line,'APPLY_TYPE TYPE='+mapping[kind]])
            continue
        code=line.split(';',1)[0].strip();cmd=code.split(' ',1)[0]
        if not code:
            if line.startswith((';TYPE:',';LAYER:',';TIME_ELAPSED:')):commands.append(line)
            continue
        if cmd in ('M82','M104','M109','M140','M190','M105','M400'):continue
        if cmd not in ('G0','G1','M106','M107','M83','G92'):
            raise CatalogError('Praxis: unerwarteter Slicer-Befehl '+cmd)
        if cmd in ('G0','G1'):
            if not re.fullmatch(r'G[01](?:\s+[XYZEF][-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?)+',code):
                raise CatalogError('Praxis: ungueltige Bewegungsfelder')
            fields={k:float(v) for k,v in re.findall(r'([XYZEF])([-+0-9.eE]+)',code)}
            if any(not math.isfinite(v) for v in fields.values()):raise CatalogError('Praxis: nichtendlicher G-Code')
            for i,key in enumerate('XYZ'):
                if key in fields:xyz[i]=fields[key]
            x,y,z=xyz
            if (x is not None and not bed[0]-.001<=x<=bed[2]+.001 or
                y is not None and not bed[1]-.001<=y<=bed[3]+.001 or
                z is not None and not 0<=z<=settings['max_z']):raise CatalogError('Praxis: echte G-Code-Bahn ausserhalb Druckraum')
            if fields.get('F',0)>settings['max_velocity']*60+.01:raise CatalogError('Praxis: echte Geschwindigkeit ueber Maschinenlimit')
            if fields.get('E',0)>0:
                if any(v is None for v in xyz) or fields['E']>20:raise CatalogError('Praxis: ungueltige Extrusion')
                extrusions+=1
                for i,value in enumerate(xyz):
                    observed_lo[i]=min(observed_lo[i],value);observed_hi[i]=max(observed_hi[i],value)
                for i,item in enumerate(instances):
                    p=item['placement'];margin=item['reservation_mm']
                    if p['x']+margin-.1<=x<=p['x']+p['width']-margin+.1 and p['y']+margin-.1<=y<=p['y']+p['height']-margin+.1:
                        coverage[i]+=1
        commands.append(code)
    if not extrusions or len(coverage)!=len(instances) or last_layer+1!=layers:
        raise CatalogError('Praxis: keine reale Extrusion fuer jede platzierte Instanz/Schicht')
    commands+=['M83','PRINT_END']
    atomic(path,('\n'.join(commands)+'\n').encode())
    return dict(layers=layers,extrusion_moves=extrusions,instances_with_extrusion=len(coverage),
                actual_move_bounds=[observed_lo,observed_hi],
                sha256=sha(path.read_bytes()),bytes=path.stat().st_size)


def build(http,basket,output,bed,nozzle=.2,layer_h=.12,material='PLA',max_z=None,
          max_velocity=120.,max_accel=1500.,filament=1.75,tick=lambda:None,
          orientation='ORIGINAL',support_mode='MODEL',color_mode='OFF',submit_plates=None,allow_partial=True,defer_remote=False):
    from r2_bricks_gcode import validate_settings
    settings=dict(bed=bed,nozzle=nozzle,layer_h=layer_h,material=material,max_z=max_z,
                  max_velocity=max_velocity,max_accel=max_accel,filament=filament,
                  orientation=orientation,support_mode='MODEL',color_mode='OFF')
    validate_settings(**settings)
    rows=deepcopy(basket)
    from r2_practical_sources import SupplementalHTTP
    if http is not None and not isinstance(http,SupplementalHTTP):http=SupplementalHTTP(http)
    if not rows or len(rows)>4096:raise CatalogError('Praxis: leere/grosse Teileliste')
    for row in rows:
        identifier(row['id'])
        if type(row.get('quantity')) is not int or not 1<=row['quantity']<=MAX_INSTANCES:raise CatalogError('Praxis: ungueltige Menge')
        color=str(row.get('color',''))
        if not re.fullmatch(r'[0-9]{1,6}',color):raise CatalogError('Praxis: ungueltige Farbe')
    total=sum(r['quantity'] for r in rows)
    if total>MAX_INSTANCES:raise CatalogError('Praxis: Mengenbudget')
    parent=Path(output)/'BricksPractical';parent.mkdir(parents=True,exist_ok=True)
    target=Path(tempfile.mkdtemp(prefix='.praxis-',dir=parent));files=[];plates=[];meshes=[];groups=[]
    try:
        source_triangles=0;geometry_cache={};missing_parts=[];failed_parts=[];pending_rows=[];available=[]
        requested_rows=deepcopy(rows);requested_total=total
        for original_index,row in enumerate(requested_rows):
            tick();key=(row['id'],row.get('local_minifig'),orientation)
            try:
                if key not in geometry_cache:
                    mesh,provenance=source_mesh(http,row,tick)
                    mesh,size,pose=orient(mesh,orientation)
                    if len(mesh)>MAX_PLATE_TRIANGLES or size[2]>max_z:raise CatalogError('Praxis: Teil zu gross')
                    reserve=max(4.,5*nozzle*1.08+2*nozzle)
                    pack_rectangles([(size[0]+2*reserve,size[1]+2*reserve)],bed)
                    source_triangles+=len(mesh)
                    if source_triangles>600000:raise RuntimeError('Praxis: Quellbudget, Liste in kleinere Auftraege teilen')
                    geometry_cache[key]=(mesh,provenance,size,pose)
                else:mesh,provenance,size,pose=geometry_cache[key]
            except (CatalogError,ValueError,OSError,KeyError) as exc:
                from r2_retry_policy import is_transient, is_remote_unavailable
                if (defer_remote and submit_plates is not None and is_remote_unavailable(exc)
                        and not row.get('local_minifig_bundle')):
                    pending=deepcopy(row);pending['_retry_reason']=str(exc)[:500]
                    pending_rows.append(pending)
                    continue
                if is_transient(exc) or not allow_partial:raise
                issue=dict(position=original_index+1,part=row['id'],color=str(row['color']),
                           quantity=row['quantity'],reason=str(exc)[:500])
                if isinstance(exc,(CatalogSourceMissing,CatalogMappingUnavailable,CatalogInventoryUnavailable)):
                    issue['source_status'] = ('inventory-unknown' if isinstance(exc,CatalogInventoryUnavailable) else
                                              'mapping-unverified' if isinstance(exc,CatalogMappingUnavailable) else 'source-missing')
                    if isinstance(exc,CatalogInventoryUnavailable):
                        issue['quantity_unit']='sets';issue['set_num']=row['data']['source_set']
                    missing_parts.append(issue)
                else:failed_parts.append(issue)
                continue
            index=len(available);row.update(geometry=provenance,pose=pose,size_mm=size)
            available.append(row);meshes.append(mesh)
            reserve=max(4.,5*nozzle*1.08+2*nozzle)
            for copy in range(1,row['quantity']+1):
                item=dict(row=index,part=row['id'],color=str(row['color']),row_copy=copy,
                          reservation_mm=reserve,width=size[0]+2*reserve,height=size[1]+2*reserve)
                for group in groups:
                    if group[0]['color']!=item['color'] or len(group)>=8:continue
                    if sum(len(meshes[e['row']]) for e in group)+len(mesh)>MAX_PLATE_TRIANGLES:continue
                    try:pack_rectangles([(e['width'],e['height']) for e in group+[item]],bed)
                    except ValueError:continue
                    group.append(item);break
                else:
                    pack_rectangles([(item['width'],item['height'])],bed);groups.append([item])
        if not available:
            if submit_plates is None and missing_parts and not failed_parts and not pending_rows:
                from r2_bricks_job import _publish_missing_only_job
                return _publish_missing_only_job(output, requested_rows, settings, missing_parts, tick)
            if submit_plates is not None:
                result=submit_plates([],settings,[],tick,missing_parts=missing_parts,requested_instances=requested_total,**({'pending_rows':pending_rows} if pending_rows else {}),**({'failed_parts':failed_parts} if failed_parts else {}))
                shutil.rmtree(target)
                return result
            atomic(target/'manifest.json',json.dumps(dict(schema='r2-practical-production/1',status='NO_PARTS',
                   complete_requested_bom=False,requested_instances=requested_total,generated_instances=0,
                   missing_parts=missing_parts,failed_parts=failed_parts,requested_parts=requested_rows),indent=2,ensure_ascii=True).encode())
            atomic(target/'README.md',('# Keine Teile verfuegbar\n\n'+'\n'.join(
                '- %(quantity)s x %(part)s, Farbe %(color)s: %(reason)s' % item for item in missing_parts+failed_parts)+'\n').encode())
            import uuid
            dest=parent/('Praxis-Fehlteile-'+uuid.uuid4().hex)
            target.rename(dest)
            return [str(dest/'manifest.json'),str(dest/'README.md')]
        # No slicer is needed to report missing geometry or emit an explicit
        # empty job. Real plate production still requires the verified engine.
        engine=checked_engine()
        rows=available;total=sum(r['quantity'] for r in rows)
        if len(groups)>4096:raise CatalogError('Praxis: Plattenbudget')
        if submit_plates is not None:
            planned=[]
            for number, group in enumerate(groups,1):
                tick();positions=pack_rectangles([(e['width'],e['height']) for e in group],bed);combined=[]
                for item,pos in zip(group,positions):
                    item['placement']=pos;mesh=meshes[item['row']];sy=rows[item['row']]['size_mm'][1];margin=item['reservation_mm']
                    for tri in mesh:
                        transformed=[]
                        for x,y,z in tri:
                            if pos['rotated']:x,y=sy-y,x
                            transformed.append((x+pos['x']+margin,y+pos['y']+margin,z))
                        combined.append(transformed)
                stem='Plate-%03d-Color-%s'%(number,group[0]['color'])
                stl=target/(stem+'.stl');write_stl(stl,combined)
                planned.append(dict(source=str(stl),name=stem,instances=group))
            # Callback must durably commit all children before returning. The
            # generated per-plate STL is copied, never shared with user files.
            result=submit_plates(planned,settings,rows,tick,missing_parts=missing_parts,requested_instances=requested_total,**({'pending_rows':pending_rows} if pending_rows else {}),**({'failed_parts':failed_parts} if failed_parts else {}))
            shutil.rmtree(target)
            return result
        for number,group in enumerate(groups,1):
            if shutil.disk_usage(parent).free<256*1024**2:raise CatalogError('Praxis: weniger als 256MiB freier Platz')
            tick();positions=pack_rectangles([(e['width'],e['height']) for e in group],bed);combined=[]
            for item,pos in zip(group,positions):
                item['placement']=pos;mesh=meshes[item['row']];sx,sy,_=rows[item['row']]['size_mm'];margin=item['reservation_mm']
                for tri in mesh:
                    transformed=[]
                    for x,y,z in tri:
                        if pos['rotated']:x,y=sy-y,x
                        transformed.append((x+pos['x']+margin,y+pos['y']+margin,z))
                    combined.append(transformed)
            stem='Plate-%03d-Color-%s'%(number,group[0]['color'])
            stl=target/(stem+'.stl');raw=target/(stem+'.raw');gcode=target/(stem+'.gcode')
            write_stl(stl,combined);run_slicer(engine,stl,raw,settings,tick)
            proof=wrap_gcode(raw,gcode,settings,group);raw.unlink()
            files.append(gcode.name);plates.append(dict(file=gcode.name,requested_color=group[0]['color'],instances=group,actual_gcode=proof))
            if sum(p.stat().st_size for p in target.iterdir())>MAX_JOB_BYTES:raise CatalogError('Praxis: Ausgabebudget')
            tick()
        expected=Counter((i,r['id'],str(r['color'])) for i,r in enumerate(rows) for _ in range(r['quantity']))
        actual=Counter((e['row'],e['part'],e['color']) for p in plates for e in p['instances'])
        if expected!=actual:raise CatalogError('Praxis: Mengenabgleich')
        manifest=dict(schema='r2-practical-production/1',status='GENERATED',producer_sha256=PRODUCER_SHA,complete_requested_bom=not missing_parts and not failed_parts,
            missing_parts=missing_parts,failed_parts=failed_parts, rows=rows,settings=settings,plates=plates,requested_instances=requested_total,generated_instances=sum(actual.values()),
            slicer=dict(package='cura-wasm@1.5.2',package_sha256=PACKAGE_SHA,
                        settings_sha256=sha(json.dumps(cura_settings(settings),sort_keys=True,separators=(',',':')).encode())),
            source_scale_unchanged=True,rigid_orientation_only=True,hole_offsets_mm=0,
            intentional_hole_filling=False,sub_nozzle_detail_may_be_omitted=True,
            supports='everywhere; remove from holes and joints; release depends on filament',appearance='requested body color per plate; decorations omitted',
            max_instances_per_plate=8,unique_source_meshes=len(geometry_cache),
            original_geometry_certified=False,physical_fit_verified=False,assembly_verified=False,autostart=False)
        atomic(target/'manifest.json',(json.dumps(manifest,indent=2)+'\n').encode())
        text=['# Praxis-Druckauftrag','', '%d von %d angeforderten Teilen / %d Farbplatten.'%(total,requested_total,len(plates)),
              'Jede Datei genau einmal drucken; vorher die angegebene Rebrickable-Farbe laden.',
              'Kein automatischer Start. Material %s; Duese und Druckraum muessen zur Anforderung passen.'%material,
              'Bett/Modellstuetzen und Brim entfernen, insbesondere in Bohrungen und Gelenken.',
              'Quellmassstab erhalten, keine absichtliche Bohrungsfuellung oder Passungsverschiebung.',
              'Sehr kleine Details koennen entfallen. Dekor wird einfarbig. Keine Passungs-/Montagefreigabe.',
              '0.2mm fuer kleine Anschluesse empfohlen; 0.4/0.6 verlieren mehr Details.',
              'STL und vollstaendige Slicereinstellungen bleiben fuer Nacharbeit enthalten; manifest.json enthaelt Quellhashes.',
              'Gedruckte Varianten koennen die unbedruckte Basis verwenden; explizite alternative Formnummern stehen im Manifest.','']
        substitutions=substitution_notes(rows)
        if substitutions:text.extend(['', 'Ersatz / alternative Quellen:']+substitutions)
        if missing_parts:
            text.extend(['', 'Fehlende / nicht erzeugte Teile:'] + ['- %(quantity)s x %(part)s, Farbe %(color)s: %(reason)s' % item for item in missing_parts])
        if failed_parts:
            text.extend(['', 'Nicht verarbeitbare Teile:'] + ['- %(quantity)s x %(part)s, Farbe %(color)s: %(reason)s' % item for item in failed_parts])
        for p in plates:text.append('- %s: Farbe %s, %d Teile'%(p['file'],p['requested_color'],len(p['instances'])))
        if any(r.get('local_minifig') for r in rows):
            text+=['','Minifig: thall72, Printables 457913, CC-BY-NC-SA-4.0. Nichtkommerziell; abgeleitete Modelle gleich lizenzieren.',
                   'https://www.printables.com/model/457913-lego-compatible-classic-minifig-complete',
                   'LP-Variantenfamilie, 9 Einzelteile (2 Haende), keine Mischung mit HP/v2.']
        atomic(target/'README.md',('\n'.join(text)+'\n').encode())
        notices=['# Model attribution (not the software GPL license)','',
                 'Meshes retain their original licenses. Rigid placement, body-color rendering,',
                 'support generation and slicing are modifications. No endorsement implied.',
                 'CC BY 4.0: https://creativecommons.org/licenses/by/4.0/',
                 'CC BY 2.0: https://creativecommons.org/licenses/by/2.0/',
                 'CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/',
                 'CC0: https://creativecommons.org/publicdomain/zero/1.0/','']
        seen=set()
        for row in rows:
            g=row['geometry']
            if 'source' in g:
                for dep,info in g['source']['dependencies'].items():
                    if info['url'] in seen:continue
                    seen.add(info['url']);notices+=['## '+dep,info['url']]+info.get('notices',[])+['']
                    if info.get('local_supplemental_source'):notices += [json.dumps(info['local_supplemental_source'],sort_keys=True),'']
            else:
                notices+=['## '+row['id'],str(g.get('attribution','thall72')),str(g.get('license','')),
                          str(g.get('url','See reference-models/thall72/README.md')),str(g.get('sha256','')),'']
        atomic(target/'ATTRIBUTION.md',('\n'.join(notices)+'\n').encode())
        tick()
        # Claim a unique destination atomically; never replace an earlier job.
        import fcntl
        with (parent/'.publish.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            for number in range(1,1000000):
                dest=parent/('Praxis-V%04d'%number)
                if not dest.exists():break
            else:raise CatalogError('Praxis: Versionslimit')
            target.rename(dest)
        return [str(dest/f) for f in files]+[str(dest/'manifest.json')]
    except Exception as exc:
        if target.exists():
            for p in target.glob('*.gcode'):p.unlink()
            for p in target.glob('*.raw'):p.unlink()
            atomic(target/'failure.json',json.dumps(dict(status='INCOMPLETE',complete_requested_bom=False,
                   actual_gcode_published=False,error=str(exc)[:2000],requested_parts=locals().get('requested_rows',rows),
                   missing_parts=locals().get('missing_parts',[])),indent=2).encode())
            diagnostics=parent/'Diagnostics';diagnostics.mkdir(exist_ok=True)
            target.rename(diagnostics/target.name.removeprefix('.'))
        raise
    finally:
        if target.exists():shutil.rmtree(target)


def _plate_source_copy(source, destination, tick, expected_revision=None):
    """Copy/hash the exact bounded STL input before invoking the slicer.

    Source revision checks detect ordinary concurrent edits, not an adversary
    controlling directories or an exclusive reservation of the input file.
    """
    identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    fd=os.open(source,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as inp:
        before=os.fstat(inp.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=MAX_BYTES:
            raise CatalogError('Praxis: ungueltige oder zu grosse Plattenquelle')
        if expected_revision is not None:
            if (not isinstance(expected_revision,(list,tuple)) or len(expected_revision)!=7 or
                    os.path.abspath(source)!=os.path.abspath(expected_revision[1]) or
                    identity(before)!=tuple(expected_revision[2:])):
                raise CatalogError('Praxis: Plattenquelle seit Annahme geaendert')
        digest=hashlib.sha256();remaining=before.st_size
        with open(destination,'xb') as out:
            while remaining:
                tick();block=inp.read(min(1024*1024,remaining))
                if not block:raise CatalogError('Praxis: Plattenquelle unvollstaendig')
                out.write(block);digest.update(block);remaining-=len(block)
            out.flush();os.fsync(out.fileno())
        after=os.fstat(inp.fileno())
        if (identity(before)!=identity(after) or
                identity(before)!=identity(os.stat(source,follow_symlinks=False))):
            raise CatalogError('Praxis: Plattenquelle beim Kopieren geaendert')
    return digest.hexdigest()


def _plate_hash(path, tick):
    """Hash the private slicer input again before publishing its result."""
    digest=hashlib.sha256()
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as inp:
        before=os.fstat(inp.fileno())
        if not stat.S_ISREG(before.st_mode) or not 0<before.st_size<=MAX_BYTES:
            raise CatalogError('Praxis: ungueltige private Plattenquelle')
        remaining=before.st_size
        while remaining:
            tick();block=inp.read(min(1024*1024,remaining))
            if not block:raise CatalogError('Praxis: private Plattenquelle unvollstaendig')
            digest.update(block);remaining-=len(block)
        after=os.fstat(inp.fileno())
        identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if (identity(before)!=identity(after) or
                identity(before)!=identity(os.stat(path,follow_symlinks=False))):
            raise CatalogError('Praxis: private Plattenquelle geaendert')
    return digest.hexdigest()


def _bind_plate_source(stage, digest, tick):
    """Put source identity in the actual output, including crash recovery."""
    bound=stage.with_name('source-bound.gcode')
    with bound.open('xb') as out,stage.open('rb') as inp:
        out.write(('; R2-PRACTICAL source-stl-sha256: '+digest+'\n').encode('ascii'))
        while True:
            tick();block=inp.read(1024*1024)
            if not block:break
            out.write(block)
        out.flush();os.fsync(out.fileno())
    os.replace(bound,stage)  # both are private outputs of this invocation


def build_plate(source, payload, directory, tick=lambda:None, durable_id=None, finalize=None, preview_report=None):
    """Slice one frozen plate and publish it without touching siblings."""
    from r2_bricks_gcode import validate_settings
    from r2_output_group import publish_group
    settings=payload['settings'];validate_settings(**settings)
    name=payload['plate_name'];batch=payload['batch']
    if not re.fullmatch(r'Plate-[0-9]+-Color-[0-9]+',name) or not re.fullmatch(r'[0-9a-f]{32}',batch):
        raise CatalogError('Praxis: ungueltige Plattenidentitaet')
    root=Path(directory).resolve();parent=root/'BricksPractical';folder=parent/('Batch-'+batch)
    if parent.is_symlink() or folder.is_symlink() or not folder.is_dir():
        raise CatalogError('Praxis: Auftragsordner fehlt')
    target=folder/(name+'.gcode')
    if durable_id:
        from r2_durable_output import recover
        resumed=recover(str(root),durable_id,tick=tick)
        if resumed is not None:
            from r2_preview_data import is_preview
            return [p for p in resumed if not is_preview(p)], {'recovered':True}
    if not durable_id and target.exists() and not target.is_symlink():
        # Legacy callers have no durable output receipt. Each batch folder and plate name belongs to this one queued job. A
        # complete file may already have been linked before an unexpected stop.
        from r2_job_service import validate_job_output
        plan=json.loads((folder/'manifest.json').read_text(encoding='utf8'))
        plate=next((p for p in plan.get('plates',[]) if p.get('number')==payload['number']),None)
        if (plan.get('batch')==batch and plate and plate.get('file')==name+'.gcode' and
                plate.get('instances')==payload['instances'] and
                validate_job_output(str(target),root_dir=str(root))['ok']):
            from r2_preview_publish import ensure_sibling
            notes=ensure_sibling(str(target),str(target),tick=tick)
            if preview_report:preview_report(notes)
            return [str(target)], {'recovered':True}
        raise CatalogError('Praxis: vorhandene Platte passt nicht zum gespeicherten Auftrag')
    engine=checked_engine()
    with tempfile.TemporaryDirectory(prefix='.plate-',dir=folder) as temp:
        raw=Path(temp)/'plate.raw';stage=Path(temp)/(name+'.gcode')
        frozen=Path(temp)/'input.stl'
        source_digest=_plate_source_copy(source,frozen,tick,payload.get('revision'))
        run_slicer(engine,frozen,raw,settings,tick)
        if _plate_hash(frozen,tick)!=source_digest:
            raise CatalogError('Praxis: private Plattenquelle beim Slicen geaendert')
        proof=wrap_gcode(raw,stage,settings,payload['instances'])
        _bind_plate_source(stage,source_digest,tick)
        tick()
        if durable_id:
            from r2_durable_output import publish
            if finalize:finalize([str(stage)],tick)
            from r2_preview_publish import prepare
            from r2_preview_data import is_preview
            pairs,notes=prepare([(str(stage),str(target))],temp,tick=tick)
            if preview_report:preview_report(notes)
            else:
                for status,path,reason in notes:print('[preview] %s: %s (%s)'%(path,status,reason),flush=True)
            outputs=publish(str(root),durable_id,pairs,tick=tick)
            outputs=[p for p in outputs if not is_preview(p)]
        else:
            outputs=publish_group([(str(stage),str(target))],tick=tick)
            from r2_preview_publish import ensure_sibling
            notes=ensure_sibling(outputs[0],outputs[0],tick=tick)
            if preview_report:preview_report(notes)
    try:
        # This descriptive sidecar is not the queue's recovery receipt. Never
        # replace a pre-existing file, even if an external writer created it.
        actual=Path(outputs[0]).name
        document=(json.dumps(dict(status='GENERATED',batch=batch,
               plate=payload['number'],total=payload['total'],file=actual,
               source_sha256=source_digest,output=proof),indent=2)+'\n').encode()
        with tempfile.TemporaryDirectory(prefix='.plate-info-',dir=folder) as private:
            sidecar=Path(private)/'receipt.json'
            with sidecar.open('wb') as stream:
                stream.write(document);stream.flush();os.fsync(stream.fileno())
            publish_group([(str(sidecar),str(folder/(actual[:-6]+'.json')))])
    except OSError as exc:
        # The validated plate is already published and must not be discarded.
        print('[Bricks] plate receipt could not be written: %r' % exc,flush=True)
    return outputs, proof


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    setup=sub.add_parser('setup');setup.add_argument('--archive',type=Path);setup.add_argument('--sources',action='store_true')
    setup.add_argument('--sources-archive',type=Path)
    imp=sub.add_parser('import-minifig');imp.add_argument('zip',type=Path)
    run=sub.add_parser('build');run.add_argument('--minifig',action='store_true')
    run.add_argument('--output',type=Path,required=True);run.add_argument('--nozzle',type=float,required=True)
    run.add_argument('--layer',type=float);run.add_argument('--bed',type=float,nargs=4,required=True)
    run.add_argument('--max-z',type=float,required=True)
    args=parser.parse_args()
    if args.action=='setup':
        print(install_engine(args.archive))
        if args.sources or args.sources_archive:
            from r2_practical_sources import install
            print(install(args.sources_archive))
        return
    if args.action=='import-minifig':print(import_minifig(args.zip));return
    profile=print_profile(args.nozzle,args.layer)
    rows=minifig_rows() if args.minifig else None
    if rows is None:rows=[dict(id=k,color='2',quantity=1,data=dict(part_num=k)) for k in SOURCES]
    result=build(None,rows,args.output,bed=args.bed,nozzle=args.nozzle,layer_h=profile['layer_h'],max_z=args.max_z)
    print(result[-1])


if __name__=='__main__':main()
