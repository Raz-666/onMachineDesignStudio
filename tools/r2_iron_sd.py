"""Frozen ironing cards in the shared FIFO/SD lifecycle; result is report-only.

Legacy measuring-stripe XY/E/feed; dense supporting bases with contacting
brims replace the legacy prime debt, gapped raster and per-card Z reset.
No printer I/O, guessed bed, auto-start or automatic override application.
"""
import ast
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import re
from r2_flow_plan import Machine, canonical, number
from r2_flow_service import FlowPlanError, MAX_REQUEST, publish_bytes, _send, _ui

HEADER='; R2 IRON SD schema=1\n'
NAME=re.compile(r'Iron-V([0-9]+)a-Cards--N[0-9]+\.gcode')
MAX_MOVES=50000
DEFAULTS=dict(hotend=200.,bed=60.,cards=3,base=1,layer=.2,length=40.,depth=24.,width=0.,accel=3000.,
              print_speed=50.,flow=100.,pa=0.,smooth=.04,retract=.75,retract_speed=35.,velocity=300.,
              scv=5.,mcr=.5,min_extrude=170.,**{'f'+str(i+1):v for i,v in enumerate((10.,15.,20.,25.,30.,35.))},
              **{'s'+str(i+1):v for i,v in enumerate((20.,30.,40.,50.,60.,70.))})
SAVED=dict(hotend='iron_cal_temp',cards='iron_cal_cards',base='iron_cal_sl',layer='iron_cal_layer',
           **{k:'iron_cal_'+k for k in ('f1','f2','f3','s1','s2','s3')})


@dataclass(frozen=True)
class IronSpec:
    machine: Machine
    hotend: float
    bed: float
    cards: int
    base: int
    layer: float
    length: float
    depth: float
    width: float
    accel: float
    print_speed: float
    flow: float
    pa: float
    smooth: float
    retract: float
    retract_speed: float
    velocity: float
    scv: float
    mcr: float
    min_extrude: float
    f1: float
    f2: float
    f3: float
    f4: float
    f5: float
    f6: float
    s1: float
    s2: float
    s3: float
    s4: float
    s5: float
    s6: float
    provenance_json: str

    def __post_init__(self):
        m=self.machine
        limits=dict(hotend=(max(170,self.min_extrude+5),m.hotend_max-5),bed=(0,m.bed_max-5),cards=(1,6),
                    base=(1,30),layer=(.06,min(.75,.8*m.nozzle)),length=(12,180),depth=(2,60),
                    width=(max(.201,m.nozzle),min(1.5,2*m.nozzle)),accel=(1,m.max_accel),
                    print_speed=(1,m.max_velocity),flow=(50,300),pa=(0,.2),smooth=(.01,.2),retract=(0,5),
                    retract_speed=(1,100),velocity=(1,m.max_velocity),scv=(0,20),mcr=(0,1),min_extrude=(0,m.hotend_max-5))
        for key,(low,high)in limits.items():number(getattr(self,key),key,low,high)
        for i in range(1,7):
            number(getattr(self,'f'+str(i)),'card flow',1,100)
            number(getattr(self,'s'+str(i)),'card speed',1,m.max_velocity)
        if any(int(getattr(self,k))!=getattr(self,k)for k in ('cards','base','accel')):raise ValueError('integer count/base/accel required')
        if round(self.layer,2)!=self.layer or round(self.length,1)!=self.length:raise ValueError('legacy layer/length precision required')
        if any(round(v,3)!=v for row in self.values for v in row):raise ValueError('card precision: at most three decimals')
        if max([self.print_speed]+[v[1]for v in self.values])>self.velocity:raise ValueError('frozen velocity incompatible')
        if self.layers*self.layer+2>m.z_max or self.actual_length<12:raise ValueError('Z or legacy layout incompatible')
        if int(self.depth/self.width)<2:raise ValueError('measuring stripe requires base rows')
        if any(round(self.actual_length*self.e_per_mm*f/100,3)<=0 for f,s in self.values):raise ValueError('measuring extrusion vanished')
        if self.cards>1 and 3*self.width+4>=8:raise ValueError('card brims overlap')
        for a,b,c,d in self.bases:
            edge=2+self.width/2
            if not(m.x_min+2<=a-edge<c+edge<=m.x_max-2 and m.y_min+2<=b-edge<d+edge<=m.y_max-2):
                raise ValueError('support/brim exceeds bed; legacy layout is not relocated')
        rows=math.ceil((self.depth+2*self.width)/(.9*self.width))
        if self.cards*(self.base*(2*rows+20)+self.stripe_rows*4+100)>MAX_MOVES:raise ValueError('move budget exceeded')

    @property
    def actual_length(self):return round(min((195-8*(self.cards-1))/self.cards,self.length),1)
    @property
    def layers(self):return int(self.base)+1
    @property
    def e_per_mm(self):return round(self.width*self.layer/2.405,4)
    @property
    def values(self):return tuple((getattr(self,'f'+str(i)),getattr(self,'s'+str(i)))for i in range(1,int(self.cards)+1))
    @property
    def stripe_rows(self):return int(int(self.depth/self.width)/2)+1
    @property
    def bounds(self):return tuple((round(10+i*(self.actual_length+8),1),10.,round(10+i*(self.actual_length+8)+self.actual_length,1),10+self.depth)for i in range(int(self.cards)))
    @property
    def bases(self):return tuple((a-self.width,b-self.width,c+self.width,d+self.width)for a,b,c,d in self.bounds)


def is_request(raw):
    if not isinstance(raw,str)or len(raw.encode())>MAX_REQUEST:return False
    try:
        d=ast.literal_eval(raw)
        return isinstance(d,dict)and type(d.get('schema'))is int and d['schema']==7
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
        return IronSpec(m,provenance_json=canonical(sources),**values),canonical(d)
    except(ValueError,TypeError,SyntaxError,RecursionError,OverflowError):
        raise FlowPlanError('Invalid Iron SD snapshot - no file published','Ironing Werte/Bett pruefen')from None


def build(spec,request_json,tick=lambda:None):
    from r2_flow_sd import start_lines
    receipt=dict(schema='r2-iron-sd/1',tool='Iron',request=json.loads(request_json),parameters=asdict(spec),
                 layers=spec.layers,actual_length=spec.actual_length,requested_length=spec.length,
                 legacy_measuring_stripe_rows=spec.stripe_rows,measuring_pattern='legacy stripe, NOT full-card ironing coverage',
                 base='dense continuous support, one bead margin, layer-major order',brim_mm=2,
                 first_layer_speed_factor=.5,result='report only, no automatic overrides',hardware_acceptance=False)
    job=hashlib.sha256(canonical(receipt).encode()).hexdigest()
    lines=start_lines(spec.machine,job,spec.hotend,spec.bed,spec.accel,spec.flow,spec.print_speed,spec.layers,tool='Iron')
    lines[0]=lines[0].replace('_FLOW_SD_BEGIN','_IRON_SD_BEGIN',1)+' CARDS=%d BASE=%d MINEXTRUDE=%g '%(spec.cards,spec.base,spec.min_extrude)+' '.join('F%d=%g S%d=%g'%(i,f,i,s)for i,(f,s)in enumerate(spec.values,1))
    i=lines.index('_FLOW_SD_STAGE NAME=Druck')+1
    lines[i:i]=['SET_VELOCITY_LIMIT VELOCITY=%g SQUARE_CORNER_VELOCITY=%g MINIMUM_CRUISE_RATIO=%g'%(spec.velocity,spec.scv,spec.mcr),
                'SET_PRESSURE_ADVANCE_BASE ADVANCE=%g SMOOTH_TIME=%g'%(spec.pa,spec.smooth),'M99221 S%g'%spec.flow]
    pos=None;z=min(5.,spec.machine.z_max);debt=False;count=sum(v.startswith('_FLOW_SD_MOVE ')for v in lines);travel=min(100,spec.velocity)*60;rf=spec.retract_speed*60
    def move(x=None,y=None,zval=None,e=None,f=travel):
        nonlocal pos,z,count
        tick();count+=1
        if count>MAX_MOVES:raise FlowPlanError('Iron SD move budget exceeded')
        args=[]
        if x is not None:args+=['X=%.5f'%x,'Y=%.5f'%y];pos=(x,y)
        if zval is not None:args+=['Z=%.5f'%zval];z=zval
        if e is not None:args+=['E=%.5f'%e]
        lines.append('_FLOW_SD_MOVE '+' '.join(args)+' F='+str(f))
    def jump(x,y,target):
        nonlocal debt
        if pos is not None:
            move(e=-spec.retract,f=rf);debt=True
        move(zval=min(spec.machine.z_max,max(z,target)+.4),f=600);move(x,y);move(zval=target,f=300)
        if debt:move(e=spec.retract,f=rf);debt=False
    def stroke(x,y,feed):move(x,y,e=round(math.dist(pos,(x,y))*spec.e_per_mm,5),f=feed)
    for layer in range(1,int(spec.base)+1):
        lines.append('_FLOW_SD_LAYER N=%d'%layer);feed=spec.print_speed*(30 if layer==1 else 60)
        for a,b,c,d in spec.bases:
            jump(a-2 if layer==1 else a,b-2 if layer==1 else b,round(layer*spec.layer,2))
            if layer==1:
                rings=math.ceil(2/(.9*spec.width))
                for j in reversed(range(1,rings+1)):
                    off=2*j/rings;stroke(a-off,b-off,feed)
                    for x,y in ((c+off,b-off),(c+off,d+off),(a-off,d+off),(a-off,b-off)):stroke(x,y,feed)
            stroke(a,b,feed)
            for x,y in ((c,b),(c,d),(a,d),(a,b)):stroke(x,y,feed)
            rows=math.ceil((d-b)/(.9*spec.width))
            for j in range(1,rows):
                y=b+(d-b)*j/rows;stroke(pos[0],y,feed);stroke(c if j%2 else a,y,feed)
    lines.append('_FLOW_SD_LAYER N=%d'%spec.layers)
    for i,((a,b,c,d),(flow,speed))in enumerate(zip(spec.bounds,spec.values),1):
        lines.append('_IRON_SD_VALUE N=%d FLOW=%g SPEED=%g'%(i,flow,speed))
        jump(a,b,round(spec.layers*spec.layer,2))
        for j in range(spec.stripe_rows):
            move(c,b+round(j*spec.width/2,2),e=round(spec.actual_length*spec.e_per_mm*flow/100,3),f=speed*60)
            move(c,b+round((j+1)*spec.width/2,2));move(a,b+round((j+1)*spec.width/2,2))
    lines.append('M400');move(e=-spec.retract,f=rf);move(zval=round(spec.layers*spec.layer+2,2),f=300)
    lines+=['M400','_IRON_SD_FINISH'];body='\n'.join(lines)+'\n'
    receipt.update(job=job,body_sha256=hashlib.sha256(body.encode()).hexdigest(),moves=count)
    raw=(HEADER+'; MANIFEST '+canonical(receipt)+'\n'+body).encode('ascii')
    if len(raw)>4*1024*1024:raise FlowPlanError('Iron SD byte budget exceeded')
    verify(raw);tick();return raw


def verify(raw):
    head,manifest,body=raw.decode('ascii').split('\n',2)
    if head+'\n'!=HEADER or not manifest.startswith('; MANIFEST '):raise FlowPlanError('Iron SD header invalid')
    receipt=json.loads(manifest[len('; MANIFEST '):]);seal=dict(receipt);seal.pop('job');seal.pop('body_sha256');moves=seal.pop('moves')
    if hashlib.sha256(body.encode()).hexdigest()!=receipt['body_sha256']or hashlib.sha256(canonical(seal).encode()).hexdigest()!=receipt['job']:raise FlowPlanError('Iron SD seal mismatch')
    if not body.startswith('_IRON_SD_BEGIN JOB='+receipt['job']+' ')or not body.endswith('_IRON_SD_FINISH\n'):raise FlowPlanError('Iron SD lifecycle missing')
    if len(re.findall(r'^_IRON_SD_VALUE ',body,re.M))!=receipt['parameters']['cards']or len(re.findall(r'^_FLOW_SD_LAYER N=',body,re.M))!=receipt['layers']or len(re.findall(r'^_FLOW_SD_MOVE ',body,re.M))!=moves:raise FlowPlanError('Iron SD count mismatch')
    return receipt,body


def publish(directory,spec,request_json,tick=lambda:None):
    return publish_bytes(directory,'Iron',NAME,lambda v:'Iron-V%04da-Cards--N%d.gcode'%(v,spec.cards),build(spec,request_json,tick),tick)


def run(spec,request_json,directory,push,tick):
    committed=False
    try:
        _ui(push,'Iron SD wird gebaut',True);target,version=publish(directory,spec,request_json,tick);committed=True
        try:
            _send(push,'\n'.join(['SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=file VALUE=\'"Iron/%s"\''%target.name,
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=start_arm VALUE=\'""\'',
                'SET_GCODE_VARIABLE MACRO=_FLOW_SD VARIABLE=ready VALUE=True']))
            _ui(push,'Iron bereit: Start 2x',False,['SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d'%version])
        except Exception:pass
        return[str(target)]
    except BaseException as exc:
        if not committed:
            try:_ui(push,exc.status if isinstance(exc,FlowPlanError)else'Iron SD abgebrochen/Fehler')
            except Exception:pass
        raise
