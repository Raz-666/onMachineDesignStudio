"""Three real pinned reader scenarios per tool; devices simulated, no hardware approval."""
import hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'tools')
from test_release82_calibration_cleanup import CASES,rig,results,break_restore
rows=[];out=Path('releases/cleanup80/actual-cleanup-readers.json')
for case in CASES:
 tool,_,module,_=case;source=Path(module.__file__).relative_to(Path.cwd())
 old=subprocess.check_output(['git','show','f4f84e6:'+source.as_posix()]);assert old==source.read_bytes(),source
 for end_error in (False,True):
  with rig(case,paused=not end_error)as r:
   native=break_restore(r);count=len(r.moves)
   if end_error:r.finish();assert r.stats.state=='error';count=len(r.moves)
   else:
    try:r.cmd('M104 S0')
    except r.g.error:pass
    else:raise AssertionError('fault injection did not fail')
    assert r.stats.state=='cancelled'
   assert r.f['cleanup_pending']and r.f['active']and not r.f['abort_pending']
   assert r.f['stage']=='Wiederherstellung'and not any(results(r).values())
   assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
   failed_state=r.stats.state
   r.cmd('RESUME\nM24\nSET_LIVE_HOTEND_TEMP T=240');r.render('_STATE_WATCHER',kind='delayed_gcode')
   assert len(r.moves)==count and r.sd.work_timer is None and r.f['cleanup_pending']
   assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
   r.g.gcode_handlers['RESTORE_GCODE_STATE']=native;r.cmd('CANCEL_PRINT')
   assert not r.f['active']and not r.f['cleanup_pending']and not r.f['abort_pending']
   assert r.f['stage']=='Abgebrochen'and not any(results(r).values())and len(r.moves)==count
   assert r.stats.state==failed_state # native cancel with no open file preserves original reader error
   assert r.p['extruder']['pressure_advance']==r.f['saved']['pa']
   rows.append(dict(tool=tool,scenario='finish_restore_error_then_cancel_retry'if end_error else 'cancel_restore_error_then_cancel_retry',
    failed_state=failed_state,failed_phase='Wiederherstellung',failed_active=True,failed_cleanup_pending=True,
    resume_live_watcher_remained_locked=True,retry_state=r.stats.state,retry_phase=r.f['stage'],
    retry_active=r.f['active'],retry_cleanup_pending=r.f['cleanup_pending'],moves_before_retry=count,moves_after_retry=len(r.moves),
    heaters_off=True,results=results(r),producer_equal_79=True,producer_sha256=hashlib.sha256(old).hexdigest(),hardware_acceptance=False))
 with rig(case,paused=False)as r:
  r.finish();assert r.stats.state=='complete'and not r.f['active']and not r.f['cleanup_pending']and not r.f['abort_pending']
  assert all(results(r).values())and r.p['extruder']['target']==r.p['heater_bed']['target']==0
  rows.append(dict(tool=tool,scenario='complete',state=r.stats.state,layers=r.stats.current_layer,moves=len(r.moves),
   results=results(r),heaters_off=True,cleanup_pending=False,hardware_acceptance=False))
 out.write_text(json.dumps(rows,indent=2)+'\n');print(tool+' cancel-cleanup retry, failed-finish retry and complete verified',flush=True)
