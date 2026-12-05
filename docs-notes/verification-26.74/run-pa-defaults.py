"""Replay actual pinned SD state machines with simulated hardware, from repo root.
Writes only untracked releases/probe-continue output. No printer I/O.
"""
import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from test_release76_pa_sd import artifact,Rig
import r2_pa_sd as pa
def join(self):
 self.thread.join(30)
 if self.thread.is_alive():raise AssertionError('Actual PA SD worker exceeded 30 seconds')
Rig.join=join
root=Path('releases/probe-continue/actual-pa').resolve();root.mkdir(exist_ok=True);rows=[]
for options in ({},{'pattern':'ANGLE','lines':3},{'pattern':'ANGLE','lines':5,'spacing':1.5,'base':2}):
 spec,req,raw,body=artifact(**options);path,_=pa.publish(root,spec,req);r=Rig(root);r.start(path);r.body();r.run()
 assert r.stats.state=='complete'and not r.f['active'],getattr(r.stats,'message',None)
 assert r.f['test_line']==spec.lines and r.stats.current_layer==spec.layers
 assert r.p['heater_bed']['target']==r.p['extruder']['target']==0
 assert r.p['toolhead']['minimum_cruise_ratio']==.37
 rows.append(dict(options=options,file=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),print_stats=r.stats.state,layers=r.stats.current_layer,measurement_lines=r.f['test_line'],actual_dispatched_moves=len(r.moves),result=r.p['save_variables']['variables']['pa_sd_result'],hardware_acceptance=False))
(root/'receipt.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
