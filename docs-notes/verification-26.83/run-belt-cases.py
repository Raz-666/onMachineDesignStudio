"""Synthetic math cases and pinned SD coexistence; no acquired sensor readings."""
from copy import deepcopy
import hashlib,json,random,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,'tools')
from test_release85_belt_tension import Rig,setup,calc,ui,independent,CASES,rig
w=Path('releases/belt83');rows=[];rng=random.Random(83)
vectors=[(100,10,50,50,50,0),(200,6,99,100,101,15),(200,6,50,100,200,0),(1,.01,.1,.1,.1,1000),(2000,100,1000,1000,1000,0)]
for _ in range(25):vectors.append((rng.randint(20,800),rng.randint(10,2000)/100,*[rng.randint(100,6000)/10 for _ in range(3)],rng.choice([0,10,15,30,100])))
with tempfile.TemporaryDirectory()as d:
 r=Rig(d)
 for span,mass,f1,f2,f3,target in vectors:
  r.cmd(f'BELT_TENSION_SET SPAN={span} MASS={mass} TARGET={target} F1={f1} F2={f2} F3={f3}')
  start=len(r.events);result=calc(r);expected=independent(span,mass,[f1,f2,f3],target)
  for key,value in expected.items():assert abs(result[key]-value)<=1e-9*max(1,abs(value)),(key,result,expected)
  assert all(n in ('SET_GCODE_VARIABLE','RESPOND')for n,p in r.events[start:])
  rows.append(dict(inputs=dict(span_mm=span,mass_g_per_m=mass,frequencies_hz=[f1,f2,f3],target_n=target),
    result=result,independent_decimal_si=expected,synthetic_not_measured=True))
(w/'synthetic-math-cases.json').write_text(json.dumps(rows,indent=2)+'\n')
rows=[];producers=[]
for case in CASES:
 source=Path(case[2].__file__).relative_to(Path.cwd());old=subprocess.check_output(['git','show','a63a612:'+source.as_posix()]);assert old==source.read_bytes()
 producers.append(dict(file=source.as_posix(),sha256=hashlib.sha256(old).hexdigest(),equal_82=True))
 for scenario in ('paused','running_boundary'):
  with rig(case,paused=scenario=='paused')as r:
   frozen=deepcopy(r.f);prefs=deepcopy(r.p['save_variables']['variables']);count=len(r.moves)
   if scenario=='running_boundary':
    at={}
    def boundary(n,p):
     if n=='G1'and float(p.get('E',0))>0:
      at.update(frozen=deepcopy(r.f),preferences=deepcopy(r.p['save_variables']['variables']));return True
     return False
    r.interrupt(boundary,'BELT_TENSION_SET SPAN=200 MASS=6 TARGET=15 F1=99 F2=100 F3=101\nBELT_TENSION_CALCULATE\nPAUSE')
    frozen=at['frozen'];prefs=at['preferences']
   else:setup(r);calc(r);assert count==len(r.moves)
   assert prefs==r.p['save_variables']['variables']and frozen['saved']==r.f['saved']
   for k in ('hot','bed','flow','speed','test_value','test_line','test_speed'):assert frozen[k]==r.f[k]
   assert ui(r)['result']['tension']==9.6
   observation=deepcopy(ui(r)['result']);r.cmd('RESUME');r.finish();assert r.stats.state=='complete'and not r.f['active']
   assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
   rows.append(dict(tool=case[0],scenario=scenario,calculator_snapshot=observation,sd_saved_snapshot_unchanged=True,
      frozen_parameters_unchanged=True,preferences_unchanged=True,state=r.stats.state,heaters_off=True,hardware_acceptance=False))
 (w/'sd-coexistence.json').write_text(json.dumps(rows,indent=2)+'\n');print(case[0]+' paused/running-boundary calculator coexistence verified',flush=True)
(w/'producer-equality.json').write_text(json.dumps(dict(previous_ref='a63a612',sources=producers),indent=2)+'\n')
