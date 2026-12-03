"""Bounded executable Smooth calibration using the shared FLOW SD lifecycle.

No printer/network access or auto-start. One solid adhesion layer carries the
unchanged measuring strokes on layer two. This is not the legacy direct macro.
"""
import ast
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re

from r2_flow_plan import Machine, canonical, number
from r2_flow_service import FlowPlanError, MAX_REQUEST, publish_bytes, _send, _ui

HEADER = '; R2 SMOOTH SD schema=1\n'
NAME = re.compile(r'Smooth-V([0-9]+)a-Lines--N[0-9]+\.gcode')
DEFAULTS = dict(start=.02, step=.01, lines=19, pa=.05, length=100., speed=100.,
                base_speed=20., accel=3000., layer=.2, spacing=2.5, hotend=210., bed=60.)
SAVED = dict(start='smooth_test_start', step='smooth_test_step', lines='pa_cal_lines',
             pa='ov_pa', length='pa_cal_len', speed='pa_cal_fast', base_speed='pa_cal_slow',
             accel='pa_cal_accel', layer='pa_cal_layer', spacing='pa_cal_spacing',
             hotend='pa_cal_hotend', bed='pa_cal_bed')


@dataclass(frozen=True)
class SmoothSpec:
    machine: Machine
    start: float
    step: float
    lines: int
    pa: float
    length: float
    speed: float
    base_speed: float
    accel: float
    layer: float
    spacing: float
    hotend: float
    bed: float
    provenance_json: str

    def __post_init__(self):
        m=self.machine
        limits=dict(start=(.02,.2),step=(.001,.05),lines=(3,19),pa=(0,.2),
                    length=(30,185),speed=(1,m.max_velocity),base_speed=(1,m.max_velocity),
                    accel=(1,m.max_accel),layer=(.06,min(.75,.8*m.nozzle)),
                    spacing=(max(self.width*2,.5),10),hotend=(170,m.hotend_max-5),bed=(0,m.bed_max-5))
        for key,(low,high) in limits.items():number(getattr(self,key),key,low,high)
        if int(self.lines)!=self.lines or self.start+(self.lines-1)*self.step>.200000001:
            raise ValueError('Smooth range must fit 0.02..0.2')
        if self.layer*2+2>m.z_max:raise ValueError('Smooth Z clearance exceeds bed')
        if self.bounds[0]<15 or self.bounds[1]<25:
            raise ValueError('Smooth measuring rows exceed legacy safe area')
        x0,y0,x1,y1=self.envelope
        if not (m.x_min+2<=x0<x1<=m.x_max-2 and m.y_min+2<=y0<y1<=m.y_max-2):
            raise ValueError('Smooth base plus brim exceeds bed; no clamping')
        if round(self.length*self.e_per_mm,2)<=0:raise ValueError('Smooth extrusion vanished')

    @property
    def width(self):return round(self.machine.nozzle*1.15,3)
    @property
    def e_per_mm(self):return round(self.width*self.layer/2.405,4)
    @property
    def bounds(self):
        # Match legacy x centering / last line at ymax; do NOT shorten lines.
        xmin=15.;xmax=min(self.machine.x_max-30,200.)
        x0=round(xmin+(xmax-xmin-self.length)/2,1)
        y1=min(self.machine.y_max-40,190.)
        y0=round(y1-(int(self.lines)-1)*self.spacing,1)
        return x0,y0,x0+self.length,y1
    @property
    def base_bounds(self):
        x0,y0,x1,y1=self.bounds
        return x0-self.width,y0-self.width,x1+self.width,y1+self.width
    @property
    def envelope(self):
        x0,y0,x1,y1=self.base_bounds;edge=2+self.width/2
        return x0-edge,y0-edge,x1+edge,y1+edge


def is_request(raw):
    if not isinstance(raw,str) or len(raw.encode())>MAX_REQUEST:return False
    try:
        data=ast.literal_eval(raw)
        return isinstance(data,dict) and type(data.get('schema'))is int and data['schema']==3
    except (ValueError,SyntaxError,RecursionError):return False


def parse_request(raw):
    try:
        if not is_request(raw):raise ValueError()
        data=ast.literal_eval(raw)
        if set(data)!={'schema','machine','explicit','saved'}:raise ValueError()
        if any(not isinstance(data[k],dict)for k in ('machine','explicit','saved')):raise ValueError()
        if set(data['explicit'])-set(DEFAULTS) or set(data['saved'])-set(SAVED.values()):raise ValueError()
        for group in ('machine','explicit','saved'):
            for value in data[group].values():number(value,'snapshot',-10000,10000)
        m=Machine(**data['machine']);values={};sources={}
        for key,default in DEFAULTS.items():
            # No implicit NaN coercion, clamping or silent recovery of invalid saved values.
            if key in data['explicit']:values[key]=data['explicit'][key];sources[key]='explicit'
            elif SAVED[key]in data['saved']:values[key]=data['saved'][SAVED[key]];sources[key]='saved'
            else:values[key]=m.nozzle/2 if key=='layer'else default;sources[key]='hardware'if key=='layer'else'legacy-default'
        # Historical zero spacing means auto spacing, not an actual zero pitch.
        if values['spacing']==0:values['spacing']=max(round(m.nozzle*1.15,3)*3,2.5)
        spec=SmoothSpec(m,provenance_json=canonical(sources),**values)
        return spec,canonical(data)
    except (ValueError,TypeError,SyntaxError,RecursionError,OverflowError):
        raise FlowPlanError('Invalid Smooth SD snapshot - no file published','Smooth Werte pruefen')from None


def build(spec,request_json,tick=lambda:None):
    from r2_flow_sd import start_lines
    m=spec.machine
    receipt=dict(schema='r2-smooth-sd/1',tool='Smooth',request=json.loads(request_json),
                 parameters=asdict(spec),layers=2,base_layers=1,brim_mm=2,
                 first_layer_speed_factor_max=.5,measurement_layer=2,
                 measuring_geometry='legacy XY/E/feed, raised by one adhesion layer',hardware_acceptance=False)
    job=hashlib.sha256(canonical(receipt).encode()).hexdigest()
    lines=start_lines(m,job,spec.hotend,spec.bed,spec.accel,100,spec.speed,2,tool='Smooth')
    lines[0]=lines[0].replace('_FLOW_SD_BEGIN','_SMOOTH_SD_BEGIN',1)+' START=%g STEP=%g LINES=%d'%(spec.start,spec.step,spec.lines)
    x0,y0,x1,y1=spec.base_bounds;w=spec.width;e=spec.e_per_mm
    base_feed=min(spec.base_speed,spec.speed/2)*60
    travel_feed=min(100,m.max_velocity)*60
    lines+=['_FLOW_SD_LAYER N=1']
    z=min(5.,m.z_max);pos=None
    def move(x=None,y=None,zval=None,extrusion=None,feed=travel_feed):
        nonlocal z,pos
        tick();args=[]
        if x is not None:args+=['X=%.5f'%x,'Y=%.5f'%y];pos=(x,y)
        if zval is not None:args+=['Z=%.5f'%zval];z=zval
        if extrusion is not None:args+=['E=%.5f'%extrusion]
        args+=['F=%.3f'%feed];lines.append('_FLOW_SD_MOVE '+' '.join(args))
    def stroke(x,y):
        distance=math.dist(pos,(x,y));move(x,y,extrusion=round(distance*e,3),feed=base_feed)
    # Outer-to-inner touching rings prime before the base, all within frozen bounds.
    rings=math.ceil(2/(.9*w))
    for i in reversed(range(1,rings+1)):
        offset=2*i/rings
        a,b,c,d=x0-offset,y0-offset,x1+offset,y1+offset
        move(a,b)
        if z!=spec.layer:move(zval=spec.layer,feed=300)
        for xy in ((c,b),(c,d),(a,d),(a,b)):stroke(*xy)
    # Closed base boundary and serpentine fill at <= width pitch, supported L2.
    move(x0,y0)
    for xy in ((x1,y0),(x1,y1),(x0,y1),(x0,y0)):stroke(*xy)
    count=math.ceil((y1-y0)/(.9*w))
    for i in range(1,count):
        y=y0+(y1-y0)*i/count
        stroke(pos[0],y);stroke(x1 if i%2 else x0,y)
    lines+=['_FLOW_SD_MOVE E=-2 F=2400','_FLOW_SD_LAYER N=2']
    move(zval=spec.layer*2,feed=300)
    a,b,c,d=spec.bounds
    for i in range(int(spec.lines)):
        value=round(spec.start+i*spec.step,4)
        lines+=['_SMOOTH_SD_VALUE PA=%.4f TIME=%.4f N=%d'%(spec.pa,value,i+1)]
        move(a,round(b+i*spec.spacing,1))
        move(extrusion=2,feed=2400)
        move(c,round(b+i*spec.spacing,1),extrusion=round(spec.length*e,2),feed=spec.speed*60)
        move(extrusion=-2,feed=2400)
    # Already retracted; no second final retract. Only a bounded success lift.
    lines+=['M400'];move(zval=spec.layer*2+2,feed=300)
    lines+=['M400','_SMOOTH_SD_FINISH']
    body='\n'.join(lines)+'\n';receipt.update(job=job,body_sha256=hashlib.sha256(body.encode()).hexdigest())
    raw=(HEADER+'; MANIFEST '+canonical(receipt)+'\n'+body).encode('ascii')
    if len(raw)>1024*1024:raise FlowPlanError('Smooth SD byte budget exceeded')
    verify(raw);tick();return raw


def verify(raw):
    head,manifest,body=raw.decode('ascii').split('\n',2)
    if head+'\n'!=HEADER or not manifest.startswith('; MANIFEST '):raise FlowPlanError('Smooth header invalid')
    receipt=json.loads(manifest[len('; MANIFEST '):]);seal=dict(receipt);seal.pop('job');seal.pop('body_sha256')
    if hashlib.sha256(body.encode()).hexdigest()!=receipt['body_sha256'] or hashlib.sha256(canonical(seal).encode()).hexdigest()!=receipt['job']:
        raise FlowPlanError('Smooth file seal mismatch')
    if not body.startswith('_SMOOTH_SD_BEGIN JOB='+receipt['job']+' ') or not body.endswith('_SMOOTH_SD_FINISH\n'):
        raise FlowPlanError('Smooth lifecycle missing')
    if len(re.findall(r'^_SMOOTH_SD_VALUE ',body,re.M))!=receipt['parameters']['lines']:raise FlowPlanError('Smooth line count mismatch')
    return receipt,body


def publish(directory,spec,request_json,tick=lambda:None):
    return publish_bytes(directory,'Smooth',NAME,lambda v:'Smooth-V%04da-Lines--N%d.gcode'%(v,spec.lines),build(spec,request_json,tick),tick)


def run(spec,request_json,directory,push,tick):
    committed=False
    try:
        _ui(push,'Smooth SD wird gebaut',True)
        target,version=publish(directory,spec,request_json,tick);committed=True
        try:
            _send(push,'\n'.join(['SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=file VALUE=\'"Smooth/%s"\''%target.name,
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=start_arm VALUE=\'""\'',
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=ready VALUE=True']))
            _ui(push,'Smooth bereit: Start 2x',False,['SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d'%version])
        except Exception:pass
        return [str(target)]
    except BaseException as exc:
        if not committed:
            try:_ui(push,'Smooth Abbruch/Fehler')
            except Exception:pass
        if type(exc).__name__=='_JobCancelled'or not isinstance(exc,Exception):raise
        raise FlowPlanError('Smooth SD failed - no automatic start')from None
