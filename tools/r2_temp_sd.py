"""Frozen temperature tower in the shared line-streamed calibration lifecycle.

Legacy hollow-square XY/E/feed and block indexing; contacting brim replaces
unrecovered prime debt. Explicit bounded heating AND cooling gates per block.
No printer I/O, automatic start, silent clamping or fabricated geometry.
"""
import ast
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from r2_flow_plan import Machine, canonical, number
from r2_flow_service import FlowPlanError, MAX_REQUEST, publish_bytes, _send, _ui

HEADER='; R2 TEMP SD schema=1\n'
NAME=re.compile(r'Temp-V([0-9]+)a-Tower--N[0-9]+\.gcode')
DEFAULTS=dict(start=220.,step=-5.,block=10.,blocks=5,size=30.,layer=.2,fan=100.,speed=50.,
              bed=60.,accel=3000.,width=0.,center_x=110.,center_y=110.,flow=100.,pa=0.,
              smooth=.04,retract=.75,retract_speed=35.,velocity=300.,scv=5.,mcr=.5,min_extrude=170.)
SAVED=dict(start='ttg_start',step='ttg_step',block='ttg_bh',blocks='ttg_nb',size='ttg_size',
           layer='ttg_layer',fan='ttg_fan',speed='ttg_speed',bed='ttg_bed',accel='pa_cal_accel')


@dataclass(frozen=True)
class TempSpec:
    machine: Machine
    start: float
    step: float
    block: float
    blocks: int
    size: float
    layer: float
    fan: float
    speed: float
    bed: float
    accel: float
    width: float
    center_x: float
    center_y: float
    flow: float
    pa: float
    smooth: float
    retract: float
    retract_speed: float
    velocity: float
    scv: float
    mcr: float
    min_extrude: float
    provenance_json: str

    def __post_init__(self):
        m=self.machine
        limits=dict(start=(170,min(280,m.hotend_max-5)),step=(-100,100),block=(.51,40),blocks=(2,12),
                    size=(5,180),layer=(.06,min(.75,.8*m.nozzle)),fan=(0,100),speed=(1,m.max_velocity),
                    bed=(0,m.bed_max-5),accel=(1,m.max_accel),width=(max(.201,m.nozzle),min(1.5,2*m.nozzle)),
                    center_x=(m.x_min,m.x_max),center_y=(m.y_min,m.y_max),flow=(50,300),pa=(0,.2),
                    smooth=(.01,.2),retract=(0,5),retract_speed=(1,100),velocity=(1,m.max_velocity),
                    scv=(0,20),mcr=(0,1),min_extrude=(0,m.hotend_max-5))
        for key,(low,high)in limits.items():number(getattr(self,key),key,low,high)
        if any(int(getattr(self,k))!=getattr(self,k)for k in ('blocks','accel','start','step')):
            raise ValueError('integer temperature/count/accel required')
        if any(round(getattr(self,k),2)!=getattr(self,k)for k in ('layer','size','center_x','center_y')):
            raise ValueError('legacy two-decimal precision required')
        if self.step==0 or self.speed>self.velocity:raise ValueError('invalid range/velocity')
        for temp in (self.start,self.start+(self.blocks-1)*self.step):
            number(temp,'temperature',max(170,self.min_extrude+5),min(280,m.hotend_max-5))
        if self.layers_per_block<2 or self.layers>800 or self.layers*self.layer+2>m.z_max:
            raise ValueError('layer budget or Z clearance')
        if round(self.size*self.e_per_mm,3)<=0:raise ValueError('extrusion vanished')
        a,b,c,d=self.bounds;edge=2+self.width/2
        if not(m.x_min+2<=a-edge<c+edge<=m.x_max-2 and m.y_min+2<=b-edge<d+edge<=m.y_max-2):
            raise ValueError('tower/brim exceeds bed')

    @property
    def layers_per_block(self):return int(self.block/self.layer)
    @property
    def layers(self):return int(self.blocks)*self.layers_per_block
    @property
    def e_per_mm(self):return round(self.width*self.layer/2.405,4)
    @property
    def bounds(self):
        return (round(self.center_x-self.size/2,2),round(self.center_y-self.size/2,2),
                round(self.center_x+self.size/2,2),round(self.center_y+self.size/2,2))


def is_request(raw):
    if not isinstance(raw,str)or len(raw.encode())>MAX_REQUEST:return False
    try:
        d=ast.literal_eval(raw)
        return isinstance(d,dict)and type(d.get('schema'))is int and d['schema']==6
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
        return TempSpec(m,provenance_json=canonical(sources),**values),canonical(d)
    except(ValueError,TypeError,SyntaxError,RecursionError,OverflowError):
        raise FlowPlanError('Invalid Temp SD snapshot - no file published','Temperatur Werte/Bett pruefen')from None


def build(spec,request_json,tick=lambda:None):
    from r2_flow_sd import start_lines
    receipt=dict(schema='r2-temp-sd/1',tool='Temp',request=json.loads(request_json),parameters=asdict(spec),
                 layers=spec.layers,layers_per_block=spec.layers_per_block,actual_block_height=spec.layers_per_block*spec.layer,
                 brim_mm=2,first_layer_speed_factor=.5,first_layer_fan=0,
                 block_gate='heat and cool within 2C, user-pausable, 900 ticks maximum',
                 prime='contacting brim, no residual E debt',hardware_acceptance=False)
    job=hashlib.sha256(canonical(receipt).encode()).hexdigest()
    lines=start_lines(spec.machine,job,spec.start,spec.bed,spec.accel,spec.flow,spec.speed,spec.layers,tool='Temp')
    lines[0]=lines[0].replace('_FLOW_SD_BEGIN','_TEMP_SD_BEGIN',1)+' START=%g STEP=%g BLOCKS=%d LPB=%d MINEXTRUDE=%g'%(spec.start,spec.step,spec.blocks,spec.layers_per_block,spec.min_extrude)
    i=lines.index('_FLOW_SD_STAGE NAME=Druck')+1
    lines[i:i]=['SET_VELOCITY_LIMIT VELOCITY=%g SQUARE_CORNER_VELOCITY=%g MINIMUM_CRUISE_RATIO=%g'%(spec.velocity,spec.scv,spec.mcr),
                'SET_PRESSURE_ADVANCE_BASE ADVANCE=%g SMOOTH_TIME=%g'%(spec.pa,spec.smooth),'M99221 S%g'%spec.flow]
    def move(x=None,y=None,z=None,e=None,f=None):
        tick();args=[]
        for key,v in (('X',x),('Y',y),('Z',z),('E',e),('F',f)):
            if v is not None:args.append(key+'='+format(v,'.5f'))
        lines.append('_FLOW_SD_MOVE '+' '.join(args))
    a,b,c,d=spec.bounds;feed=spec.speed*60;travel=min(100,spec.velocity)*60;rf=spec.retract_speed*60
    lines.append('_FLOW_SD_LAYER N=1');move(x=a-2,y=b-2,f=travel);move(z=spec.layer,f=300)
    pos=(a-2,b-2)
    for offset in (2-i*spec.width for i in range(math.ceil(2/spec.width))):
        for x,y in ((a-offset,b-offset),(c+offset,b-offset),(c+offset,d+offset),(a-offset,d+offset),(a-offset,b-offset)):
            length=math.hypot(x-pos[0],y-pos[1])
            if length:move(x=x,y=y,e=round(length*spec.e_per_mm,5),f=feed/2)
            pos=(x,y)
    # Temperature gates happen at Z+2 with balanced retract, not at the wall.
    move(e=-spec.retract,f=rf);move(z=spec.layer+2,f=300);move(x=a,y=b,f=travel)
    for block in range(int(spec.blocks)):
        lines+=['M400','_TEMP_SD_VALUE TEMP=%g N=%d'%(spec.start+block*spec.step,block+1),
                '_FLOW_SD_HEAT STAGE=hotend','_FLOW_SD_STAGE NAME=Druck']
        move(z=round((block*spec.layers_per_block+1)*spec.layer,2),f=1200);move(e=spec.retract,f=rf)
        for layer in range(spec.layers_per_block):
            n=block*spec.layers_per_block+layer+1
            if n>1:lines.append('_FLOW_SD_LAYER N=%d'%n)
            if n==2:lines.append('M99106 S%d'%round(spec.fan*2.55))
            move(z=round(n*spec.layer,2),f=1200)
            for x,y in ((c,b),(c,d),(a,d),(a,b)):
                move(x=x,y=y,e=round(spec.size*spec.e_per_mm,3),f=feed/2 if n==1 else feed)
        lines.append('M400');move(e=-spec.retract,f=rf);move(z=round((block+1)*spec.layers_per_block*spec.layer+2,2),f=300)
    lines+=['M400','_TEMP_SD_FINISH'];body='\n'.join(lines)+'\n'
    receipt.update(job=job,body_sha256=hashlib.sha256(body.encode()).hexdigest())
    raw=(HEADER+'; MANIFEST '+canonical(receipt)+'\n'+body).encode('ascii')
    if len(raw)>2*1024*1024:raise FlowPlanError('Temp SD byte budget exceeded')
    verify(raw);tick();return raw


def verify(raw):
    head,manifest,body=raw.decode('ascii').split('\n',2)
    if head+'\n'!=HEADER or not manifest.startswith('; MANIFEST '):raise FlowPlanError('Temp SD header invalid')
    receipt=json.loads(manifest[len('; MANIFEST '):]);seal=dict(receipt);seal.pop('job');seal.pop('body_sha256')
    if hashlib.sha256(body.encode()).hexdigest()!=receipt['body_sha256']or hashlib.sha256(canonical(seal).encode()).hexdigest()!=receipt['job']:raise FlowPlanError('Temp SD seal mismatch')
    if not body.startswith('_TEMP_SD_BEGIN JOB='+receipt['job']+' ')or not body.endswith('_TEMP_SD_FINISH\n'):raise FlowPlanError('Temp SD lifecycle missing')
    if len(re.findall(r'^_TEMP_SD_VALUE ',body,re.M))!=receipt['parameters']['blocks']or len(re.findall(r'^_FLOW_SD_LAYER N=',body,re.M))!=receipt['layers']:raise FlowPlanError('Temp SD count mismatch')
    return receipt,body


def publish(directory,spec,request_json,tick=lambda:None):
    return publish_bytes(directory,'Temp',NAME,lambda v:'Temp-V%04da-Tower--N%d.gcode'%(v,spec.blocks),build(spec,request_json,tick),tick)


def run(spec,request_json,directory,push,tick):
    committed=False
    try:
        _ui(push,'Temp SD wird gebaut',True);target,version=publish(directory,spec,request_json,tick);committed=True
        try:
            _send(push,'\n'.join(['SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=file VALUE=\'"Temp/%s"\''%target.name,
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=start_arm VALUE=\'""\'',
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=ready VALUE=True']))
            _ui(push,'Temp bereit: Start 2x',False,['SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d'%version])
        except Exception:pass
        return[str(target)]
    except BaseException as exc:
        if not committed:
            try:_ui(push,exc.status if isinstance(exc,FlowPlanError)else'Temp SD abgebrochen/Fehler')
            except Exception:pass
        raise
