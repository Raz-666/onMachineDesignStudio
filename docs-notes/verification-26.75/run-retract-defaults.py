import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from test_release77_retract_sd import artifact,Rig
import r2_retract_sd as rt

def join(self):
 self.thread.join(90)
 if self.thread.is_alive():raise AssertionError('Actual Retract SD worker exceeded 90s')
Rig.join=join
root=Path('releases/retract75/actual-retract').resolve();root.mkdir(exist_ok=True);rows=[]
for options in ({},{'blocks':3,'block':1.1,'layer':.16,'speed':37.33,'retract_speed':32.7},{'blocks':2,'block':.8,'start':0,'step':0}):
 s,req,raw,body=artifact(**options);path,_=rt.publish(root,s,req);r=Rig(root);r.start(path);r.body();r.run()
 assert r.stats.state=='complete'and not r.f['active'],getattr(r.stats,'message',None)
 assert r.f['test_line']==s.blocks and r.stats.current_layer==s.layers
 assert r.p['heater_bed']['target']==r.p['extruder']['target']==0
 assert r.p['toolhead']['minimum_cruise_ratio']==.37
 rows.append(dict(options=options,file=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),print_stats=r.stats.state,layers=r.stats.current_layer,measurement_blocks=r.f['test_line'],actual_dispatched_moves=len(r.moves),result=r.p['save_variables']['variables']['retract_sd_result'],hardware_acceptance=False))
 (root/'receipt.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows[-1]),flush=True)
