"""Four pinned SD scenarios per tool, simulated devices; no physical approval."""
import hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'tools')
from test_release83_calibration_motion import CASES,rig,results,tuning,messages,COMMANDS,break_cancel,break_restore
rows=[];out=Path('releases/motion81/actual-motion-readers.json')
for case in CASES:
 tool,_,module,_=case;source=Path(module.__file__).relative_to(Path.cwd())
 old=subprocess.check_output(['git','show','64da047:'+source.as_posix()]);assert old==source.read_bytes(),source
 for scenario in ('paused_then_complete','running_then_complete','cancel_failure_then_retry','cleanup_failure_then_retry'):
  with rig(case,paused=scenario!='running_then_complete')as r:
   before_moves=len(r.moves);seen=messages(r)
   if scenario=='running_then_complete':
    at={}
    def boundary(n,p):
     if n=='G1'and float(p.get('E',0))>0:
      at.update(tuning=tuning(r),moves=len(r.moves));return True
     return False
    r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE')
    assert tuning(r)==at['tuning']and len(r.moves)==at['moves'];before_moves=at['moves']
   else:
    if 'failure'in scenario:
     fault=break_cancel if scenario.startswith('cancel')else break_restore;native=fault(r)
     try:r.cmd('M104 S0')
     except r.g.error:pass
     else:raise AssertionError('injected fault did not raise')
    before=tuning(r);r.cmd('\n'.join(COMMANDS));assert before==tuning(r)and len(r.moves)==before_moves
   assert messages(r)==seen+len(COMMANDS)
   locked=dict(limits=tuning(r)['limits'],speed_factor=r.p['gcode_move']['speed_factor'],flow_factor=r.p['gcode_move']['extrude_factor'],
               dispatched_moves=before_moves,blocked_commands=len(COMMANDS),preferences_unchanged=True)
   if 'failure'in scenario:
    pending='abort_pending'if scenario.startswith('cancel')else 'cleanup_pending';assert r.f[pending]
    r.g.gcode_handlers['CANCEL_PRINT_BASE'if scenario.startswith('cancel')else 'RESTORE_GCODE_STATE']=native
    r.cmd('CANCEL_PRINT');assert r.stats.state=='cancelled'and not any(results(r).values())and len(r.moves)==before_moves
   else:
    r.cmd('RESUME');r.finish();assert r.stats.state=='complete'and all(results(r).values())
   assert not r.f['active']and not r.f['abort_pending']and not r.f['cleanup_pending']
   assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
   rows.append(dict(tool=tool,scenario=scenario,locked_observation=locked,state=r.stats.state,heaters_off=True,
    results=results(r),final_dispatched_moves=len(r.moves),producer_equal_80=True,producer_sha256=hashlib.sha256(old).hexdigest(),hardware_acceptance=False))
 out.write_text(json.dumps(rows,indent=2)+'\n');print(tool+' paused/running/fault-retry motion controls verified',flush=True)
