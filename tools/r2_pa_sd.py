"""Frozen PA calibration (LINES/ANGLE) in the shared line-streamed SD runtime.

Legacy measurement coordinates, E rounding and feeds; new contacting brim and
solid base. No printer/network I/O, guessed hardware, auto-start or clamping.
"""
import ast
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from r2_flow_plan import Machine, canonical, number
from r2_flow_service import FlowPlanError, MAX_REQUEST, publish_bytes, _send, _ui

HEADER='; R2 PA SD schema=1\n'
NAME=re.compile(r'PA-V([0-9]+)a-(?:LINES|ANGLE)--N[0-9]+\.gcode')
DEFAULTS=dict(start=0.,step=.005,lines=10,length=100.,slow=20.,fast=100.,accel=3000.,
              layer=.2,spacing=0.,hotend=210.,bed=60.,base=3,pattern='LINES',width=0.,
              smooth=.04,flow=100.,retract=.75,retract_speed=35.,velocity=300.,scv=5.,mcr=.5)
SAVED=dict(start='pa_cal_start',step='pa_cal_step',lines='pa_cal_lines',length='pa_cal_len',
           slow='pa_cal_slow',fast='pa_cal_fast',accel='pa_cal_accel',layer='pa_cal_layer',
           spacing='pa_cal_spacing',hotend='pa_cal_hotend',bed='pa_cal_bed',base='pa_cal_base',pattern='pa_cal_pattern')


@dataclass(frozen=True)
class PASpec:
    machine: Machine
    start: float
    step: float
    lines: int
    length: float
    slow: float
    fast: float
    accel: float
    layer: float
    spacing: float
    hotend: float
    bed: float
    base: int
    pattern: str
    width: float
    smooth: float
    flow: float
    retract: float
    retract_speed: float
    velocity: float
    scv: float
    mcr: float
    provenance_json: str

    def __post_init__(self):
        m=self.machine
        limits=dict(start=(0,.2),step=(.0001,.05),lines=(3,40),length=(30,185),
                    slow=(1,m.max_velocity),fast=(1,m.max_velocity),accel=(1,m.max_accel),
                    layer=(.06,min(.75,.8*m.nozzle)),spacing=(max(self.width*2,.5),10),
                    hotend=(170,m.hotend_max-5),bed=(0,m.bed_max-5),base=(1,10),
                    width=(max(.2,m.nozzle),min(1.5,2*m.nozzle)),smooth=(.01,.2),flow=(50,300),
                    retract=(0,5),retract_speed=(1,100),velocity=(1,m.max_velocity),scv=(0,20),mcr=(0,1))
        for key,(low,high)in limits.items():number(getattr(self,key),key,low,high)
        if round(self.length,1)!=self.length or int(self.accel)!=self.accel:raise ValueError('PA requires legacy length/accel precision')
        if self.pattern not in ('LINES','ANGLE')or int(self.lines)!=self.lines or int(self.base)!=self.base:
            raise ValueError('PA pattern/count invalid')
        if self.start+(self.lines-1)*self.step>.200000001 or max(self.fast,self.slow)>self.velocity:
            raise ValueError('PA range/velocity incompatible; no clamping')
        if self.layers*self.layer+2>m.z_max:raise ValueError('PA Z clearance exceeds machine')
        x0,y0,x1,y1=self.bounds
        if x0<15 or x1>min(m.x_max-30,200)+.000001 or y0<25:
            raise ValueError('PA measuring pattern exceeds legacy safe area')
        a,b,c,d=self.envelope
        if not(m.x_min+2<=a<c<=m.x_max-2 and m.y_min+2<=b<d<=m.y_max-2):
            raise ValueError('PA base/brim exceeds bed')
        if round(self.length*.25*self.e_per_mm,2)<=0:raise ValueError('PA measuring extrusion vanished')

    @property
    def layers(self):return int(self.base)+1
    @property
    def e_per_mm(self):return round(self.width*self.layer/2.405,4)
    @property
    def q(self):return round(min(self.spacing*10/1.5,(min(self.machine.x_max-30,200)-15-8)/4.7),3)
    @property
    def band(self):return round(1.5*self.q,3)if self.pattern=='ANGLE'else self.spacing
    @property
    def bounds(self):
        xmax=min(self.machine.x_max-30,200.);ymax=min(self.machine.y_max-40,190.)
        length=round(4.7*self.q,1)if self.pattern=='ANGLE'else self.length
        x0=round(15+(xmax-15-length)/2,1)
        y0=round(ymax-(int(self.lines)if self.pattern=='ANGLE'else int(self.lines)-1)*self.band,1)
        return x0,y0,round(x0+length,1),round(y0+int(self.lines)*self.band,1)if self.pattern=='ANGLE'else ymax
    @property
    def base_bounds(self):
        a,b,c,d=self.bounds
        return a-self.width,b-self.width,c+self.width,d+self.width
    @property
    def envelope(self):
        a,b,c,d=self.base_bounds;edge=2+self.width/2
        return a-edge,b-edge,c+edge,d+edge


def is_request(raw):
    if not isinstance(raw,str)or len(raw.encode())>MAX_REQUEST:return False
    try:
        data=ast.literal_eval(raw)
        return isinstance(data,dict)and type(data.get('schema'))is int and data['schema']==4
    except(ValueError,SyntaxError,RecursionError):return False


def parse_request(raw):
    try:
        if not is_request(raw):raise ValueError()
        data=ast.literal_eval(raw)
        if set(data)!={'schema','machine','explicit','saved'}or any(not isinstance(data[k],dict)for k in ('machine','explicit','saved')):raise ValueError()
        if set(data['explicit'])-set(DEFAULTS)or set(data['saved'])-set(SAVED.values()):raise ValueError()
        for group in ('explicit','saved'):
            for key,value in data[group].items():
                if key in ('pattern','pa_cal_pattern'):
                    if value not in ('LINES','ANGLE'):raise ValueError()
                else:number(value,key,-10000,10000)
        m=Machine(**data['machine']);values={};sources={}
        for key,default in DEFAULTS.items():
            if key in data['explicit']:value=data['explicit'][key];origin='explicit'
            elif SAVED.get(key)in data['saved']:value=data['saved'][SAVED[key]];origin='saved'
            else:
                value=round(m.nozzle/2,3) if key=='layer'else m.max_velocity if key=='velocity'else default
                origin='hardware'if key in ('layer','velocity')else'legacy-default'
            if key=='pattern':
                if value not in ('LINES','ANGLE'):raise ValueError()
            else:number(value,key,-10000,10000)
            values[key]=value;sources[key]=origin
        # Legacy zero WIDTH/SPACING are explicit auto values, never recovery of invalid input.
        if values['width']==0:values['width']=round(m.nozzle*1.15,3)
        if values['spacing']==0:values['spacing']=round(max(values['width']*3,2.5),1)
        return PASpec(m,provenance_json=canonical(sources),**values),canonical(data)
    except(ValueError,TypeError,SyntaxError,RecursionError,OverflowError):
        raise FlowPlanError('Invalid PA SD snapshot - no file published','PA Werte/Bett pruefen')from None


def build(spec,request_json,tick=lambda:None):
    from r2_flow_sd import start_lines
    m=spec.machine
    receipt=dict(schema='r2-pa-sd/1',tool='PA',request=json.loads(request_json),parameters=asdict(spec),
                 layers=spec.layers,base_layers=int(spec.base),brim_mm=2,first_layer_speed_factor_max=.5,
                 measuring_geometry='legacy XY/E/feed, unchanged requested count/range',hardware_acceptance=False)
    job=hashlib.sha256(canonical(receipt).encode()).hexdigest()
    lines=start_lines(m,job,spec.hotend,spec.bed,spec.accel,spec.flow,spec.fast,spec.layers,tool='PA')
    lines[0]=lines[0].replace('_FLOW_SD_BEGIN','_PA_SD_BEGIN',1)+' START=%g STEP=%g LINES=%d'%(spec.start,spec.step,spec.lines)
    # Keep FLOW/SMOOTH bytes untouched. Apply only PA's frozen motion settings.
    i=lines.index('_FLOW_SD_STAGE NAME=Druck')+1
    lines[i:i]=['SET_VELOCITY_LIMIT VELOCITY=%g SQUARE_CORNER_VELOCITY=%g MINIMUM_CRUISE_RATIO=%g'%(spec.velocity,spec.scv,spec.mcr),
                'M99221 S%g'%spec.flow]
    x0,y0,x1,y1=spec.base_bounds;w=spec.width;e=spec.e_per_mm
    travel=min(100,spec.velocity)*60;z=min(5.,m.z_max);pos=None
    def move(x=None,y=None,zval=None,extrusion=None,feed=travel):
        nonlocal z,pos
        tick();args=[]
        if x is not None:args+=['X=%.5f'%x,'Y=%.5f'%y];pos=(x,y)
        if zval is not None:args+=['Z=%.5f'%zval];z=zval
        if extrusion is not None:args+=['E=%.5f'%extrusion]
        args+=['F='+str(feed)];lines.append('_FLOW_SD_MOVE '+' '.join(args))
    def stroke(x,y,feed):move(x,y,extrusion=round(math.dist(pos,(x,y))*e,3),feed=feed)
    for layer in range(1,spec.layers):
        tick();lines.append('_FLOW_SD_LAYER N=%d'%layer)
        feed=min(spec.slow,min(spec.slow,spec.fast)/2)*60 if layer==1 else spec.slow*60
        if layer==1:
            rings=math.ceil(2/(.9*w))
            for j in reversed(range(1,rings+1)):
                offset=2*j/rings;a,b,c,d=x0-offset,y0-offset,x1+offset,y1+offset
                move(a,b)
                if z!=spec.layer:move(zval=spec.layer,feed=300)
                for xy in((c,b),(c,d),(a,d),(a,b)):stroke(*xy,feed)
        else:move(zval=layer*spec.layer,feed=300)
        move(x0,y0)
        for xy in((x1,y0),(x1,y1),(x0,y1),(x0,y0)):stroke(*xy,feed)
        count=math.ceil((y1-y0)/(.9*w))
        for j in range(1,count):
            y=y0+(y1-y0)*j/count;stroke(pos[0],y,feed);stroke(x1 if j%2 else x0,y,feed)
    lines+=['_FLOW_SD_LAYER N=%d'%spec.layers]
    a,b,c,d=spec.bounds;measure_z=round(spec.layers*spec.layer,3)
    for j in range(int(spec.lines)):
        value=round(spec.start+j*spec.step,4)
        lines+=['_PA_SD_VALUE ADVANCE=%.4f TIME=%.4f N=%d'%(value,spec.smooth,j+1)]
        move(extrusion=-spec.retract,feed=spec.retract_speed*60)
        move(zval=round(measure_z+.4,2),feed=600)
        sy=round(b+j*spec.band,1);move(a,sy);move(zval=measure_z,feed=600)
        move(extrusion=spec.retract,feed=round(spec.retract_speed/2,1)*60)
        if spec.pattern=='LINES':
            for part,factor,speed in((.25,.25,spec.slow),(.75,.5,spec.fast),(1.,.25,spec.slow)):
                move(round(a+spec.length*part,1),sy,extrusion=round(spec.length*factor*e,2),feed=speed*60)
        else:
            q=spec.q;sy=round(b+j*spec.band,2)
            for dx,dy,length,speed in((q,q,q*1.4142,spec.fast),(2*q,0,q*1.4142,spec.fast),(3*q,q,q*1.4142,spec.fast),(3.5*q,1.5*q,q*.5*1.4142,spec.slow),(4.7*q,1.5*q,1.2*q,spec.fast)):
                move(round(a+dx,2),round(sy+dy,2),extrusion=round(length*e,2),feed=speed*60)
    lines+=['M400'];move(extrusion=-spec.retract,feed=spec.retract_speed*60);move(zval=measure_z+2,feed=300)
    lines+=['M400','_PA_SD_FINISH'];body='\n'.join(lines)+'\n'
    receipt.update(job=job,body_sha256=hashlib.sha256(body.encode()).hexdigest())
    raw=(HEADER+'; MANIFEST '+canonical(receipt)+'\n'+body).encode('ascii')
    if len(raw)>1024*1024:raise FlowPlanError('PA SD byte budget exceeded')
    verify(raw);tick();return raw


def verify(raw):
    head,manifest,body=raw.decode('ascii').split('\n',2)
    if head+'\n'!=HEADER or not manifest.startswith('; MANIFEST '):raise FlowPlanError('PA SD header invalid')
    receipt=json.loads(manifest[len('; MANIFEST '):]);seal=dict(receipt);seal.pop('job');seal.pop('body_sha256')
    if hashlib.sha256(body.encode()).hexdigest()!=receipt['body_sha256']or hashlib.sha256(canonical(seal).encode()).hexdigest()!=receipt['job']:raise FlowPlanError('PA SD seal mismatch')
    if not body.startswith('_PA_SD_BEGIN JOB='+receipt['job']+' ')or not body.endswith('_PA_SD_FINISH\n'):raise FlowPlanError('PA SD lifecycle missing')
    if len(re.findall(r'^_PA_SD_VALUE ',body,re.M))!=receipt['parameters']['lines']or len(re.findall(r'^_FLOW_SD_LAYER N=',body,re.M))!=receipt['layers']:raise FlowPlanError('PA SD count mismatch')
    return receipt,body


def publish(directory,spec,request_json,tick=lambda:None):
    return publish_bytes(directory,'PA',NAME,lambda v:'PA-V%04da-%s--N%d.gcode'%(v,spec.pattern,spec.lines),build(spec,request_json,tick),tick)


def run(spec,request_json,directory,push,tick):
    committed=False
    try:
        _ui(push,'PA SD wird gebaut',True);target,version=publish(directory,spec,request_json,tick);committed=True
        try:
            _send(push,'\n'.join(['SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=file VALUE=\'"PA/%s"\''%target.name,
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=start_arm VALUE=\'""\'',
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=ready VALUE=True']))
            _ui(push,'PA bereit: Start 2x',False,['SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d'%version])
        except Exception:pass
        return[str(target)]
    except BaseException as exc:
        if not committed:
            try:_ui(push,exc.status if isinstance(exc,FlowPlanError)else'PA SD abgebrochen/Fehler')
            except Exception:pass
        raise
