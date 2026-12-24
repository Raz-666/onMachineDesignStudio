import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from test_release78_temp_sd import artifact,Rig
import r2_temp_sd as temp

def join(self):
 self.thread.join(90)
 if self.thread.is_alive():raise AssertionError('Actual Temp SD worker exceeded 90s')
Rig.join=join
root=Path('releases/temp76/actual-temp').resolve();root.mkdir(exist_ok=True);rows=[]
for options in ({},{'blocks':2,'block':1,'start':200,'step':5},{'blocks':3,'block':1.1,'layer':.16,'speed':37.33}):
 s,req,raw,body=artifact(**options);path,_=temp.publish(root,s,req);r=Rig(root);r.start(path);r.body();gates=[]
 for _ in range(15):
  r.run()
  if not r.f['active']:break
  assert r.f['auto_wait']and r.stats.state=='paused'
  gates.append(dict(block=r.f['test_line'],target=r.f['hot'],actual_before_simulated_heat_transfer=r.p['extruder']['temperature'],park_z=r.p['gcode_move']['gcode_position']['z'],layer=r.stats.current_layer))
  r.heat()
 assert r.stats.state=='complete'and not r.f['active'],getattr(r.stats,'message',None)
 assert r.f['test_line']==s.blocks and r.stats.current_layer==s.layers and len(gates)==s.blocks
 assert r.p['heater_bed']['target']==r.p['extruder']['target']==0
 assert r.p['toolhead']['minimum_cruise_ratio']==.37
 rows.append(dict(options=options,file=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),print_stats=r.stats.state,layers=r.stats.current_layer,measurement_blocks=r.f['test_line'],gates=gates,actual_dispatched_moves=len(r.moves),result=r.p['save_variables']['variables']['temp_sd_result'],hardware_acceptance=False))
 (root/'receipt.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows[-1]),flush=True)
