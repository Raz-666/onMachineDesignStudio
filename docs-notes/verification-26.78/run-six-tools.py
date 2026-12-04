"""Actual pinned readers with simulated devices; NOT physical print certificates."""
import hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'tools')
from test_release80_calibration_heat import CASES,rig,artifact,results

out=Path('releases/thermal78/actual-six-tools.json');rows=[]
for case in CASES:
 tool,_,module,_=case
 source=Path(module.__file__).relative_to(Path.cwd())
 old=subprocess.check_output(['git','show','247449f:'+source.as_posix()])
 assert old==source.read_bytes(),('producer changed',source)
 _,_,raw=artifact(case)
 with rig(case,paused=False)as r:
  r.finish();assert r.stats.state=='complete'and not r.f['active']
  assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
  rows.append(dict(tool=tool,scenario='complete',state=r.stats.state,layers=r.stats.current_layer,
   dispatched_moves=len(r.moves),results=results(r),heaters_off=True,
   producer_source_equals_77=True,producer_sha256=hashlib.sha256(old).hexdigest(),
   input_gcode_sha256=hashlib.sha256(raw).hexdigest(),hardware_acceptance=False))
 with rig(case)as r:
  count=len(r.moves);r.cmd('SET_HEATER_TEMPERATURE HEATER=extruder TARGET=240\nRESUME');r.finish()
  assert r.stats.state=='error'and not r.f['active']and len(r.moves)==count
  assert r.p['extruder']['target']==r.p['heater_bed']['target']==0 and not any(results(r).values())
  rows.append(dict(tool=tool,scenario='native_target_change_after_pause',state=r.stats.state,
   dispatched_moves_before=count,dispatched_moves_after=len(r.moves),results=results(r),
   heaters_off=True,successful_result_published=False,hardware_acceptance=False))
 out.write_text(json.dumps(rows,indent=2)+'\n');print(tool+' complete and native target rejection verified',flush=True)
