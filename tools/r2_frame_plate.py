"""Persistent Frame job list: real generated footprints, all-or-nothing Add.

A job includes its backplate/stand. Only complete single-plate frame kits are
accepted here; the existing standalone split-kit generator remains available.
"""
from copy import deepcopy
import hashlib
import inspect
import json
import math
from pathlib import Path
import re
import tempfile
from r2_catalog import atomic, safe_text
from r2_plate_layout import pack_rectangles
from r2_output_names import Output, make_name, next_version

ALIASES=dict(width='w',height='h',frame_w='border',top_layers='top_l',bottom_layers='bot_l',wall_loops='walls')
MAX_JOBS=8


def snapshot(values,nozzle):
    import r2_postproc as pp
    params={}
    for key,p in inspect.signature(pp.make_frame).parameters.items():
        if key in ('out_dir','version','bed','nozzle','bed_margin','tick','plan_only','plate_index'):continue
        raw=values.get('material' if key=='material' else 'frame_'+ALIASES.get(key,key),p.default)
        if isinstance(p.default,bool):raw=str(raw).lower() in ('1','true','yes','on')
        elif isinstance(p.default,(float,int)):raw=float(raw)
        else:raw=str(raw)
        if isinstance(raw,float) and not math.isfinite(raw):raise ValueError('Invalid frame parameter')
        params[key]=raw
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,20}',params['material']):raise ValueError('Invalid material token')
    params['nozzle']=float(nozzle)
    return params


def load(root):
    path=Path(root)/'.r2-frame-jobs.json'
    if path.is_symlink():raise ValueError('Unsafe frame list path')
    if not path.exists():return []
    raw=path.read_bytes()
    if len(raw)>65536:raise ValueError('Frame list too large')
    data=json.loads(raw)
    if data.get('schema')!='r2-frame-jobs/1' or not isinstance(data.get('jobs'),list) or len(data['jobs'])>MAX_JOBS:
        raise ValueError('Invalid frame job list')
    return data['jobs']


def xy_bounds(text):
    # Source is our own G90/M83 frame writer. Include travels and extrusion;
    # ignore Z-only hops. A group footprint encloses ALL companion parts/brims.
    xs=[];ys=[]
    for line in text.splitlines():
        if re.match(r'^G[01]\s',line):
            for axis,target in (('X',xs),('Y',ys)):
                m=re.search(r'\b'+axis+r'(-?[\d.]+)',line)
                if m:target.append(float(m[1]))
    if not xs or not ys:raise ValueError('Frame has no paths')
    return min(xs),min(ys),max(xs),max(ys)


def render_jobs(jobs,bed,tick=lambda:None):
    import r2_postproc as pp
    if not jobs:raise ValueError('Frame list is empty')
    if len(jobs)>MAX_JOBS:raise ValueError('Frame list has eight jobs already')
    for key in ('layer_h','first_h','material','nozzle'):
        if len({j[key] for j in jobs})!=1:raise ValueError('All plate jobs need the same '+key)
    rendered=[];sizes=[]
    with tempfile.TemporaryDirectory(prefix='r2-frame-preflight-') as work:
        for job in jobs:
            tick()
            # Older stored lists may contain serialized internal defaults from
            # an expanded make_frame signature; these are not user settings.
            actual={k:v for k,v in job.items() if k not in ('tick','plan_only','plate_index')}
            _,info=pp.make_frame(**actual,bed=bed,out_dir=work,tick=tick)
            if info['kit'] or info['multi'] or len(info['plates'])!=1:
                raise ValueError('Frame job needs split plates: use standalone Create instead')
            text=Path(info['all_files'][0]).read_text()
            bounds=xy_bounds(text)
            # Another half line around center paths + placement gap.
            allowance=max(.4,job['nozzle']*1.08)/2+.1
            sizes.append((bounds[2]-bounds[0]+2*allowance,bounds[3]-bounds[1]+2*allowance))
            rendered.append(dict(text=text,bounds=bounds,allowance=allowance,layers=info['layers']))
    positions=pack_rectangles(sizes,bed,gap=2)
    return rendered,positions


def translate(text,source,pos,prefix):
    lo=source['bounds'];pad=source['allowance'];width=lo[2]-lo[0];height=lo[3]-lo[1]
    def point(x,y):
        x-=lo[0];y-=lo[1]
        if pos['rotated']:x,y=height-y,x
        return x+pos['x']+pad,y+pos['y']+pad
    result=[];x=y=None
    for line in text.splitlines():
        if line.startswith('EXCLUDE_OBJECT_'):
            line=re.sub(r'NAME=([A-Za-z0-9_]+)',lambda m:'NAME='+prefix+m[1],line)
            if 'POLYGON=' in line:
                m=re.search(r'POLYGON=(\[.*\])',line)
                poly=[point(*p) for p in json.loads(m[1])]
                line=line[:m.start(1)]+json.dumps(poly,separators=(',',':'))
            m=re.search(r'CENTER=([-\d.]+),([-\d.]+)',line)
            if m:line=line[:m.start()]+('CENTER=%.3f,%.3f'%point(float(m[1]),float(m[2])))+line[m.end():]
        if re.match(r'^G[01]\s',line):
            mx=re.search(r'\bX(-?[\d.]+)',line);my=re.search(r'\bY(-?[\d.]+)',line)
            if mx:x=float(mx[1])
            if my:y=float(my[1])
            if mx or my:
                if x is None or y is None:raise ValueError('Frame path position unknown')
                xx,yy=point(x,y)
                line=re.sub(r'\s+[XY]-?[\d.]+','',line)+' X%.3f Y%.3f'%(xx,yy)
        result.append(line)
    return '\n'.join(result)


def build(jobs,bed,root,tick=lambda:None):
    import r2_postproc as pp
    rendered,positions=render_jobs(jobs,bed,tick)
    chunks=[];definitions=[]
    for i,(item,pos) in enumerate(zip(rendered,positions)):
        text=translate(item['text'],item,pos,'F%d_'%(i+1))
        definitions.extend(line for line in text.splitlines() if line.startswith('EXCLUDE_OBJECT_DEFINE '))
        sections=re.split(r'(?m)^;LAYER_CHANGE\s*$',text)[1:]
        sections=[re.sub(r'(?m)^LAYER_MARK\s*$','',s) for s in sections]
        sections=[re.sub(r'(?m)^(PRINT_END.*|M107.*)$','',s) for s in sections]
        chunks.append(sections)
    layers=max(len(c) for c in chunks);job=jobs[0]
    out=Path(root)/'Frames';out.mkdir(parents=True,exist_ok=True)
    name=make_name('Frames','Plate',['N%d'%len(jobs)])
    manifest=json.dumps(dict(schema='r2-frame-plate/1',jobs=jobs,bed=bed,placements=positions),sort_keys=True)
    with Output(out,name) as result:
        with open(result.path,'w') as fh:
            fh.write('; R2 FRAME PLATE '+hashlib.sha256(manifest.encode()).hexdigest()+'\n; manifest '+manifest+'\n'+pp.TAG+'\n')
            fh.write('_FILE_INFO MATERIAL=%s LAYER_HEIGHT=%g TOTAL_LAYERS=%d LINE_WIDTH=%g NOZZLE=%g SPEED_FIRST=30 TYPES=BRIM,WALL-OUTER,WALL-INNER,INFILL-SOLID,INFILL-SPARSE,SURFACE-TOP,SURFACE-BOTTOM,IRONING BY_OBJECT=0\n'%(job['material'],job['layer_h'],layers,max(.4,job['nozzle']*1.08),job['nozzle']))
            fh.write('\n'.join(definitions)+'\nPRINT_START MATERIAL=%s LAYER_HEIGHT=%g TOTAL_LAYERS=%d\nG90\nM83\nM107\n'%(job['material'],job['layer_h'],layers))
            for layer in range(layers):
                tick();zz=job['first_h']+layer*job['layer_h']
                fh.write(';LAYER_CHANGE\nLAYER_MARK\n')
                for sections in chunks:
                    if layer>=len(sections):continue
                    body=sections[layer]
                    first=re.search(r'(?m)^G[01].*\bX(-?[\d.]+).*\bY(-?[\d.]+)',body)
                    if not first:raise ValueError('Frame layer without travel position')
                    # Safe lifted inter-job traverse, never drag through another frame.
                    fh.write('G10\nG0 Z%.3f F1200\nG0 X%s Y%s F10800\nG0 Z%.3f F1200\nG11\n'%(zz+2,first[1],first[2],zz))
                    fh.write(body+'\n')
            fh.write('M107\nPRINT_END\n')
        pp._gen_normalize_speeds(result.path)
        path=result.publish()
    return [path]


def action(values,root,bed,nozzle,push,tick=lambda:None):
    op=str(values.get('frame_jobs_action','status'));jobs=load(root);paths=[]
    try:
        if op=='add':
            candidate=jobs+[snapshot(values,nozzle)]
            render_jobs(candidate,bed,tick) # full preflight BEFORE persistent update
            jobs=candidate
        elif op=='remove':jobs=jobs[:-1]
        elif op=='clear':jobs=[]
        elif op=='build':paths=build(jobs,bed,root,tick)
        elif op!='status':raise ValueError('Unknown frame action')
        if op in ('add','remove','clear'):
            atomic(Path(root)/'.r2-frame-jobs.json',(json.dumps(dict(schema='r2-frame-jobs/1',jobs=jobs))+'\n').encode())
        labels=['%d: %s'%(i+1,j['preset'] or ('%s %gx%g'%(j['shape'],j['width'],j['height']))) for i,j in enumerate(jobs)]
        labels=[safe_text(label,16) for label in labels]
        labels+=['--']*(MAX_JOBS-len(labels))
        push('SET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=count VALUE=%d\nSET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=rows VALUE=\'%s\'\nM117 Frame Liste: %d'%(len(jobs),json.dumps(labels),len(jobs)))
        return paths
    except ValueError as error:
        reason=safe_text(error,90)
        push('RESPOND MSG="Frame: %s - Liste unveraendert"\nM117 Frame: Add abgewiesen'%reason)
        raise
    finally:push('SET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=pending VALUE=False')


def poll(state,values,root,bed,nozzle,enqueue,push,tick=lambda:None):
    nonce=values.get('frame_jobs_nonce')
    if not state.get('started'):state.update(started=True,nonce=nonce)
    if nonce and nonce!=state.get('nonce'):
        state['nonce']=nonce;frozen=deepcopy(values);frozen_bed=tuple(bed)
        enqueue('Frames','frame-list:'+str(nonce),lambda:action(frozen,root,frozen_bed,nozzle,push,tick),ram_min=110)
