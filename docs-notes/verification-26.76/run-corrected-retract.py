import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from test_release77_retract_sd import artifact,Rig
import r2_retract_sd as rt

def join(self):
 self.thread.join(90)
 if self.thread.is_alive():raise AssertionError('Actual corrected Retract SD worker exceeded 90s')
Rig.join=join
root=Path('releases/temp76/actual-retract').resolve();root.mkdir(exist_ok=True)
s,req,raw,body=artifact();path,_=rt.publish(root,s,req);r=Rig(root);r.start(path);r.body();r.run()
assert r.stats.state=='complete'and not r.f['active'],getattr(r.stats,'message',None)
assert r.stats.get_status(0)['info']['current_layer']==s.layers==150
assert 'current_layer'not in r.stats.get_status(0)
assert r.p['heater_bed']['target']==r.p['extruder']['target']==0
assert r.p['toolhead']['minimum_cruise_ratio']==.37
row=dict(file=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),print_stats=r.stats.state,layers=r.stats.current_layer,measurement_blocks=r.f['test_line'],actual_dispatched_moves=len(r.moves),print_stats_layer_path='info.current_layer',result=r.p['save_variables']['variables']['retract_sd_result'],hardware_acceptance=False)
(root/'receipt.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row,indent=2))
