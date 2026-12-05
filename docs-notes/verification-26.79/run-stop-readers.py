"""Pinned dispatch/SD/PauseResume with simulated devices, no hardware approval."""
import hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'tools')
from test_release81_calibration_stop import CASES,rig,results,break_cancel,last_cancel
rows=[];out=Path('releases/stop79/actual-stop-readers.json')
for case in CASES:
 tool,_,module,_=case
 source=Path(module.__file__).relative_to(Path.cwd())
 old=subprocess.check_output(['git','show','1f29730:'+source.as_posix()])
 assert old==source.read_bytes(),('producer changed',source)
 with rig(case)as r:
  native=break_cancel(r);count=len(r.moves)
  try:r.cmd('M104 S0')
  except r.g.error:pass
  else:raise AssertionError('injected cancel did not fail')
  r.cmd('RESUME\nM24');r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
  assert r.f['abort_pending']and r.f['stage']=='Stopp angefordert'
  assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
  assert len(r.moves)==count and not any(results(r).values())and r.sd.work_timer is None
  fail=dict(state=r.stats.state,stage=r.f['stage'],abort_pending=True,heaters_off=True,
   moves_before=count,moves_after=len(r.moves),native_cancel_observation=last_cancel(r),results=results(r))
  r.g.gcode_handlers['CANCEL_PRINT_BASE']=native;r.cmd('CANCEL_PRINT')
  assert r.stats.state=='cancelled'and not r.f['active']and not r.f['abort_pending']
  assert len(r.moves)==count and not any(results(r).values())
  rows.append(dict(tool=tool,scenario='cancel_failure_resume_blocked_then_retry',
   failure=fail,retry_state=r.stats.state,retry_abort_pending=r.f['abort_pending'],
   retry_moves=len(r.moves),producer_equals_78=True,producer_sha256=hashlib.sha256(old).hexdigest(),hardware_acceptance=False))
 with rig(case,paused=False)as r:
  r.finish();assert r.stats.state=='complete'and not r.f['abort_pending']and not r.f['active']
  assert r.p['extruder']['target']==r.p['heater_bed']['target']==0 and all(results(r).values())
  rows.append(dict(tool=tool,scenario='complete',state=r.stats.state,layers=r.stats.current_layer,
   moves=len(r.moves),heaters_off=True,abort_pending=False,results=results(r),hardware_acceptance=False))
 out.write_text(json.dumps(rows,indent=2)+'\n');print(tool+' stop failure/retry and successful stream verified',flush=True)
