"""Frozen two-mast Retract SD calibration, using the shared FIFO/lifecycle.

Legacy XY/E rounding, layer/block indexing and manual retract/travel sequence.
New contacting 2 mm brim on each mast and half-speed first layer; no prime-line
extrusion debt, silent geometry fallback, printer I/O or automatic start.
"""
import ast
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from r2_flow_plan import Machine, canonical, number
from r2_flow_service import FlowPlanError, MAX_REQUEST, publish_bytes, _send, _ui

HEADER='; R2 RETRACT SD schema=1\n'
NAME=re.compile(r'Retract-V([0-9]+)a-Tower--N[0-9]+\.gcode')
DEFAULTS=dict(start=.5,step=.5,block=5.,blocks=6,distance=40.,tower=10.,retract_speed=40.,
              layer=.2,speed=50.,travel_speed=150.,hotend=210.,bed=60.,accel=3000.,
              width=0.,center_x=110.,center_y=110.,flow=100.,pa=0.,smooth=.04,
              velocity=300.,scv=5.,mcr=.5)
SAVED=dict(start='rt_start',step='rt_step',block='rt_bh',blocks='rt_nb',distance='rt_dist',
           tower='rt_tower',retract_speed='rt_rspeed',layer='rt_layer',speed='rt_speed',
           travel_speed='rt_tspeed',hotend='rt_hotend',bed='rt_bed',accel='pa_cal_accel')


@dataclass(frozen=True)
class RetractSpec:
    machine: Machine
    start: float
    step: float
    block: float
    blocks: int
    distance: float
    tower: float
    retract_speed: float
    layer: float
    speed: float
    travel_speed: float
    hotend: float
    bed: float
    accel: float
    width: float
    center_x: float
    center_y: float
    flow: float
    pa: float
    smooth: float
    velocity: float
    scv: float
    mcr: float
    provenance_json: str

    def __post_init__(self):
        m=self.machine
        limits=dict(start=(0,10),step=(0,10),block=(.51,30),blocks=(2,15),distance=(5,180),
                    tower=(3,40),retract_speed=(1,100),layer=(.06,min(.75,.8*m.nozzle)),
                    speed=(1,m.max_velocity),travel_speed=(1,m.max_velocity),accel=(1,m.max_accel),
                    hotend=(170,m.hotend_max-5),bed=(0,m.bed_max-5),
                    width=(max(.201,m.nozzle),min(1.5,2*m.nozzle)),center_x=(m.x_min,m.x_max),
                    center_y=(m.y_min,m.y_max),flow=(50,300),pa=(0,.2),smooth=(.01,.2),
                    velocity=(1,m.max_velocity),scv=(0,20),mcr=(0,1))
        for key,(low,high)in limits.items():number(getattr(self,key),key,low,high)
        if int(self.blocks)!=self.blocks or int(self.accel)!=self.accel:raise ValueError('integer count/accel required')
        if any(round(v,2)!=v for v in (self.start,self.step,self.layer,self.tower,self.distance,self.center_x,self.center_y)):
            raise ValueError('legacy two decimal precision required')
        if self.start+(self.blocks-1)*self.step>10.000000001 or max(self.speed,self.travel_speed)>self.velocity:
            raise ValueError('range/velocity incompatible')
        # Legacy truncation is documented, not disguised as full requested height.
        if self.layers_per_block<2 or self.layers>800 or self.layers*self.layer+2>m.z_max:
            raise ValueError('layer budget or Z clearance')
        if round(self.tower*self.e_per_mm,3)<=0:raise ValueError('extrusion vanished')
        if self.distance-self.tower<=4+self.width:raise ValueError('mast brims overlap')
        for x0,y0,x1,y1 in self.masts:
            edge=2+self.width/2
            if not(m.x_min+2<=x0-edge<x1+edge<=m.x_max-2 and m.y_min+2<=y0-edge<y1+edge<=m.y_max-2):
                raise ValueError('mast/brim exceeds bed')

    @property
    def layers_per_block(self):return int(self.block/self.layer)
    @property
    def layers(self):return int(self.blocks)*self.layers_per_block
    @property
    def e_per_mm(self):return round(self.width*self.layer/2.405,4)
    @property
    def masts(self):
        ht=self.tower/2;hd=self.distance/2
        return tuple((round(x-ht,2),round(self.center_y-ht,2),round(x+ht,2),round(self.center_y+ht,2))
                     for x in (self.center_x-hd,self.center_x+hd))


def is_request(raw):
    if not isinstance(raw,str)or len(raw.encode())>MAX_REQUEST:return False
    try:
        d=ast.literal_eval(raw)
        return isinstance(d,dict)and type(d.get('schema'))is int and d['schema']==5
    except(ValueError,SyntaxError,RecursionError):return False


def parse_request(raw):
    try:
        if not is_request(raw):raise ValueError()
        d=ast.literal_eval(raw)
        if set(d)!={'schema','machine','explicit','saved'}or any(not isinstance(d[k],dict)for k in ('machine','explicit','saved')):raise ValueError()
        if set(d['explicit'])-set(DEFAULTS)or set(d['saved'])-set(SAVED.values()):raise ValueError()
        for group in ('explicit','saved'):
            for key,value in d[group].items():number(value,key,-10000,10000)
        m=Machine(**d['machine']);values={};sources={}
        for key,default in DEFAULTS.items():
            if key in d['explicit']:v=d['explicit'][key];origin='explicit'
            elif SAVED.get(key)in d['saved']:v=d['saved'][SAVED[key]];origin='saved'
            else:v=m.max_velocity if key=='velocity'else default;origin='hardware'if key=='velocity'else'legacy-default'
            values[key]=v;sources[key]=origin
        if values['width']==0:values['width']=round(m.nozzle*1.15,3)
        return RetractSpec(m,provenance_json=canonical(sources),**values),canonical(d)
    except(ValueError,TypeError,SyntaxError,RecursionError,OverflowError):
        raise FlowPlanError('Invalid Retract SD snapshot - no file published','Retract Werte/Bett pruefen')from None


def build(spec,request_json,tick=lambda:None):
    from r2_flow_sd import start_lines
    receipt=dict(schema='r2-retract-sd/1',tool='Retract',request=json.loads(request_json),parameters=asdict(spec),
                 layers=spec.layers,layers_per_block=spec.layers_per_block,actual_block_height=spec.layers_per_block*spec.layer,
                 brim_mm=2,first_layer_speed_factor=.5,prime='contacting brim, no residual prime retract debt',
                 hardware_acceptance=False)
    job=hashlib.sha256(canonical(receipt).encode()).hexdigest()
    lines=start_lines(spec.machine,job,spec.hotend,spec.bed,spec.accel,spec.flow,spec.speed,spec.layers,tool='Retract')
    lines[0]=lines[0].replace('_FLOW_SD_BEGIN','_RETRACT_SD_BEGIN',1)+' START=%g STEP=%g BLOCKS=%d'%(spec.start,spec.step,spec.blocks)
    i=lines.index('_FLOW_SD_STAGE NAME=Druck')+1
    lines[i:i]=['SET_VELOCITY_LIMIT VELOCITY=%g SQUARE_CORNER_VELOCITY=%g MINIMUM_CRUISE_RATIO=%g'%(spec.velocity,spec.scv,spec.mcr),
                'SET_PRESSURE_ADVANCE_BASE ADVANCE=%g SMOOTH_TIME=%g'%(spec.pa,spec.smooth),'M99221 S%g'%spec.flow]
    def move(x=None,y=None,z=None,e=None,f=None):
        tick();args=[]
        for key,v in (('X',x),('Y',y),('Z',z),('E',e),('F',f)):
            if v is not None:args.append(key+'='+format(v,'.5f'))
        lines.append('_FLOW_SD_MOVE '+' '.join(args))
    travel=spec.travel_speed*60;retract_feed=spec.retract_speed*60;print_feed=spec.speed*60
    # Each independent mast gets a contacting concentric brim at the same Z as
    # its first perimeter. Reprime fully before every XY extrusion.
    lines.append('_FLOW_SD_LAYER N=1')
    for index,(x0,y0,x1,y1)in enumerate(spec.masts):
        move(x=x0-2,y=y0-2,f=travel);move(z=spec.layer,f=300)
        if index:move(e=spec.start,f=retract_feed)
        offsets=[2-i*spec.width for i in range(math.ceil(2/spec.width))]
        pos=(x0-2,y0-2)
        for offset in offsets:
            a,b,c,d=x0-offset,y0-offset,x1+offset,y1+offset
            for x,y in ((a,b),(c,b),(c,d),(a,d),(a,b)):
                length=math.hypot(x-pos[0],y-pos[1])
                if length:move(x=x,y=y,e=round(length*spec.e_per_mm,5),f=print_feed/2)
                pos=(x,y)
        move(e=-spec.start,f=retract_feed);move(z=spec.layer+.4,f=600)
    x0,y0,_,_=spec.masts[0];move(x=x0,y=y0,f=travel);move(z=spec.layer,f=1200);move(e=spec.start,f=retract_feed)
    for block in range(int(spec.blocks)):
        value=round(spec.start+block*spec.step,2)
        lines.append('_RETRACT_SD_VALUE LENGTH=%.2f N=%d'%(value,block+1))
        for layer in range(spec.layers_per_block):
            n=block*spec.layers_per_block+layer+1
            if n>1:lines.append('_FLOW_SD_LAYER N=%d'%n)
            move(z=round(n*spec.layer,2),f=1200)
            for mast,(a,b,c,d)in enumerate(spec.masts):
                for x,y in ((c,b),(c,d),(a,d),(a,b)):
                    move(x=x,y=y,e=round(spec.tower*spec.e_per_mm,3),f=print_feed/2 if n==1 else print_feed)
                move(e=-value,f=retract_feed)
                if mast:move(z=round(n*spec.layer+.4,2),f=600)
                nx,ny,_,_=spec.masts[1-mast];move(x=nx,y=ny,f=spec.travel_speed*60);move(e=value,f=retract_feed)
    lines.append('M400');move(e=-spec.start,f=retract_feed);move(z=round(spec.layers*spec.layer+2,2),f=300)
    lines+=['M400','_RETRACT_SD_FINISH'];body='\n'.join(lines)+'\n'
    receipt.update(job=job,body_sha256=hashlib.sha256(body.encode()).hexdigest())
    raw=(HEADER+'; MANIFEST '+canonical(receipt)+'\n'+body).encode('ascii')
    if len(raw)>2*1024*1024:raise FlowPlanError('Retract SD byte budget exceeded')
    verify(raw);tick();return raw


def verify(raw):
    head,manifest,body=raw.decode('ascii').split('\n',2)
    if head+'\n'!=HEADER or not manifest.startswith('; MANIFEST '):raise FlowPlanError('Retract SD header invalid')
    receipt=json.loads(manifest[len('; MANIFEST '):]);seal=dict(receipt);seal.pop('job');seal.pop('body_sha256')
    if hashlib.sha256(body.encode()).hexdigest()!=receipt['body_sha256']or hashlib.sha256(canonical(seal).encode()).hexdigest()!=receipt['job']:raise FlowPlanError('Retract SD seal mismatch')
    if not body.startswith('_RETRACT_SD_BEGIN JOB='+receipt['job']+' ')or not body.endswith('_RETRACT_SD_FINISH\n'):raise FlowPlanError('Retract SD lifecycle missing')
    if len(re.findall(r'^_RETRACT_SD_VALUE ',body,re.M))!=receipt['parameters']['blocks']or len(re.findall(r'^_FLOW_SD_LAYER N=',body,re.M))!=receipt['layers']:raise FlowPlanError('Retract SD count mismatch')
    return receipt,body


def publish(directory,spec,request_json,tick=lambda:None):
    return publish_bytes(directory,'Retract',NAME,lambda v:'Retract-V%04da-Tower--N%d.gcode'%(v,spec.blocks),build(spec,request_json,tick),tick)


def run(spec,request_json,directory,push,tick):
    committed=False
    try:
        _ui(push,'Retract SD wird gebaut',True);target,version=publish(directory,spec,request_json,tick);committed=True
        try:
            _send(push,'\n'.join(['SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=file VALUE=\'"Retract/%s"\''%target.name,
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=start_arm VALUE=\'""\'',
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=ready VALUE=True']))
            _ui(push,'Retract bereit: Start 2x',False,['SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d'%version])
        except Exception:pass
        return[str(target)]
    except BaseException as exc:
        if not committed:
            try:_ui(push,exc.status if isinstance(exc,FlowPlanError)else'Retract SD abgebrochen/Fehler')
            except Exception:pass
        raise
