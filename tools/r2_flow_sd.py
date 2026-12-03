"""Executable, line-streamed FLOW jobs; no automatic selection or printer I/O.

Schema 2 deliberately shares the .42 frozen producer and real global FIFO.
A single atomic .gcode contains the manifest, safe-start steps, old hollow-wall
geometry plus contacting brim, progress markers and success cleanup. Firmware
hooks must be installed before a file can heat or move. See FLOW-SD-26.43.md.
"""
import ast
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re

from r2_flow_plan import canonical, plan
from r2_flow_service import (FlowPlanError, MAX_REQUEST, parse_request,
                             publish_bytes, _send, _ui)

HEADER = '; R2 FLOW SD schema=1\n'
NAME = re.compile(r'Flow-V([0-9]+)a-Cube--S[0-9.]+-H[0-9.]+-F[0-9.]+\.gcode')


def is_print_request(raw):
    if not isinstance(raw,str) or len(raw.encode()) > MAX_REQUEST:
        return False
    try:
        data = ast.literal_eval(raw)
        return isinstance(data,dict) and type(data.get('schema')) is int and data['schema']==2
    except (ValueError,SyntaxError,RecursionError):
        return False


def parse_print_request(raw):
    if not is_print_request(raw):
        raise FlowPlanError('Invalid executable FLOW request')
    data=ast.literal_eval(raw)
    original=canonical(data)
    data['schema']=1
    spec,_=parse_request(repr(data))
    # The geometry pilot allows 170C, but a print must also pass the live
    # configured min_extrude_temp check before setting any heater target.
    if spec.layer > spec.machine.nozzle*0.8:
        raise FlowPlanError('FLOW layer exceeds printable nozzle ratio','Layer/Nozzle pruefen')
    return spec,original


def start_lines(m,job,hotend,bed,accel,flow,speed,layers,tool='Flow'):
    # Numeric-only tokens. Runtime firmware checks current hardware against
    # this snapshot before it saves state or changes targets.
    args=dict(HOT=hotend,BED=bed,ACCEL=accel,FLOW=flow,
              SPEED=speed,LAYERS=layers,NOZZLE=m.nozzle,FILAMENT=m.filament,
              XMIN=m.x_min,XMAX=m.x_max,YMIN=m.y_min,YMAX=m.y_max,ZMAX=m.z_max,
              HOTMAX=m.hotend_max,BEDMAX=m.bed_max,VMAX=m.max_velocity,AMAX=m.max_accel)
    tool_arg='' if tool=='Flow' else ' TOOL='+tool
    lines=['_FLOW_SD_BEGIN JOB='+job+' '+ ' '.join(k+'='+format(v,'.9g') for k,v in args.items())+tool_arg,
           'G90','M83','G92 E0','M99220 S100','M99221 S100',
           '_ACCEL_SET VALUE='+format(accel,'.9g'),
           'SET_PRESSURE_ADVANCE_BASE ADVANCE=0 SMOOTH_TIME=0.04','M99106 S0',
           '_FLOW_SD_HEAT STAGE=bed',
           '_FLOW_SD_STAGE NAME=Homing','_FLOW_SD_HOME',
           '_FLOW_SD_STAGE NAME=Mesh','_FLOW_SD_MESH',
           '_FLOW_SD_HEAT STAGE=hotend',
           '_FLOW_SD_STAGE NAME=Druck', '_FLOW_SD_MOVE Z=%g F=300'%min(5.,m.z_max)]
    return lines


def build(spec, request_json, tick=lambda:None):
    """Create and independently read back the complete bounded SD artifact."""
    m=spec.machine
    params=asdict(spec);params['provenance']=json.loads(params.pop('provenance_json'))
    receipt=dict(schema='r2-flow-sd/1',tool='Flow',request=json.loads(request_json),
                 parameters=params,layers=spec.layers,brim_mm=2,first_layer_speed_factor=0.5,
                 pressure_advance=0,pressure_advance_smooth_time=0.04,fan_initial=0,
                 mesh='fresh full configured mesh at frozen bed target',
                 prime='outer touching brim rings prime before measurement wall',
                 hardware_acceptance=False)
    job=hashlib.sha256(canonical(receipt).encode()).hexdigest()
    lines=start_lines(m,job,spec.hotend,spec.bed,spec.accel,spec.flow,spec.speed,spec.layers)
    z=min(5.,m.z_max);layer=0
    for segment in plan(spec):
        tick()
        if segment.layer!=layer:
            layer=segment.layer
            lines.append('_FLOW_SD_LAYER N=%d'%layer)
        # Move to the outer brim at safe height, THEN descend. Each later
        # layer rises vertically first, as the original FLOW_TEST did.
        if segment.kind=='brim-travel' and layer==1 and z==min(5.,m.z_max):
            lines.append('_FLOW_SD_MOVE X=%.5f Y=%.5f F=%.3f'%(segment.x,segment.y,min(100,m.max_velocity)*60))
        if segment.z!=z:
            lines.append('_FLOW_SD_MOVE Z=%.5f F=300'%segment.z);z=segment.z
        feed=segment.feed if segment.e else min(100,m.max_velocity)*60
        lines.append('_FLOW_SD_MOVE X=%.5f Y=%.5f E=%.5f F=%.3f'%(segment.x,segment.y,segment.e,feed))
    lines.extend(['M400','_FLOW_SD_MOVE E=-0.6 F=1200','_FLOW_SD_MOVE Z=%.5f F=300'%min(m.z_max,z+2),
                  'M400','_FLOW_SD_FINISH'])
    body='\n'.join(lines)+'\n'
    receipt.update(job=job,body_sha256=hashlib.sha256(body.encode()).hexdigest())
    # Manifest is embedded, not a sidecar that can go missing/commit early.
    raw=(HEADER+'; MANIFEST '+canonical(receipt)+'\n'+body).encode('ascii')
    if len(raw)>1024*1024:raise FlowPlanError('FLOW SD file too large')
    verify(raw)
    tick()
    return raw


def verify(raw):
    text=raw.decode('ascii');head,manifest,body=text.split('\n',2)
    if head+'\n'!=HEADER or not manifest.startswith('; MANIFEST '):
        raise FlowPlanError('FLOW SD header invalid')
    receipt=json.loads(manifest[len('; MANIFEST '):])
    if hashlib.sha256(body.encode()).hexdigest()!=receipt['body_sha256']:
        raise FlowPlanError('FLOW SD body hash mismatch')
    seal=dict(receipt);seal.pop('job');seal.pop('body_sha256')
    if hashlib.sha256(canonical(seal).encode()).hexdigest()!=receipt['job']:
        raise FlowPlanError('FLOW SD manifest hash mismatch')
    if not body.startswith('_FLOW_SD_BEGIN JOB='+receipt['job']+' ') or not body.endswith('_FLOW_SD_FINISH\n'):
        raise FlowPlanError('FLOW SD lifecycle missing')
    if len(re.findall(r'^_FLOW_SD_LAYER N=',body,re.M))!=receipt['layers']:
        raise FlowPlanError('FLOW SD layer count mismatch')
    return receipt,body


def publish(directory,spec,request_json,tick=lambda:None):
    return publish_bytes(directory,'Flow',NAME,
                         lambda v:'Flow-V%04da-Cube--S%g-H%g-F%g.gcode'%(v,spec.size,spec.height,spec.flow),
                         build(spec,request_json,tick),tick)


def run(spec,request_json,directory,push,tick):
    committed=False
    try:
        _ui(push,'SD-Datei wird gebaut',True)
        target,version=publish(directory,spec,request_json,tick)
        committed=True
        # File path is generated exclusively from validated numeric fields.
        # Ready is published LAST. A failed UI push never retries generation.
        try:
            _send(push,'\n'.join([
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=file VALUE=\'"Flow/%s"\''%target.name,
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=start_arm VALUE=\'""\'',
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=ready VALUE=True']))
            _ui(push,'SD bereit - Start 2x',False,[
                'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d'%version,
                'RESPOND MSG="FLOW SD bereit: Flow/%s - kein Autostart"'%target.name])
        except Exception:
            pass
        return [str(target)]
    except BaseException as exc:
        if not committed:
            try:_ui(push,'SD Abbruch/Fehler')
            except Exception:pass
        if type(exc).__name__=='_JobCancelled' or not isinstance(exc,Exception):raise
        raise FlowPlanError('FLOW SD failed - no automatic start') from None
