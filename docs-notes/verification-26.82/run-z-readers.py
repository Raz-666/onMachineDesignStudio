"""Four pinned SD Z scenarios per tool; all physical devices simulated."""
import hashlib,json,subprocess,sys
from pathlib import Path
sys.path.insert(0,'tools')
from test_release84_calibration_z import CASES,rig,results,observe,offsets,COMMANDS,REJECT,break_cancel,break_restore
rows=[];out=Path('releases/z82/actual-z-readers.json')
for case in CASES:
 tool,_,module,_=case;source=Path(module.__file__).relative_to(Path.cwd())
 old=subprocess.check_output(['git','show','4a511f2:'+source.as_posix()]);assert old==source.read_bytes(),source
 for scenario in ('paused_then_complete','running_then_complete','cancel_failure_then_retry','cleanup_failure_then_retry'):
  with rig(case,paused=scenario!='running_then_complete')as r:
   before_moves=len(r.moves)
   if 'failure'in scenario:
    fault=break_cancel if scenario.startswith('cancel')else break_restore;native=fault(r)
    try:r.cmd('M104 S0')
    except r.g.error:pass
    else:raise AssertionError('injected failure did not raise')
    before=observe(r);count=len(offsets(r));seen=sum(n=='RESPOND'and p.get('MSG')==REJECT for n,p in r.events)
    r.cmd('\n'.join(COMMANDS));assert before==observe(r)and count==len(offsets(r))
    assert seen+len(COMMANDS)==sum(n=='RESPOND'and p.get('MSG')==REJECT for n,p in r.events)
    locked=dict(rejected_commands=len(COMMANDS),offset_unchanged=True,native_offset_dispatches=0,preferences_unchanged=True,restore_snapshot_unchanged=True)
    r.g.gcode_handlers['CANCEL_PRINT_BASE'if scenario.startswith('cancel')else 'RESTORE_GCODE_STATE']=native
    r.cmd('CANCEL_PRINT');assert r.stats.state=='cancelled'and not any(results(r).values())and len(r.moves)==before_moves
   else:
    prefs=observe(r)['saved'];frozen=observe(r)['frozen'];count=len(offsets(r))
    if scenario.startswith('running'):
     r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'BABYSTEP_UP\nBABYSTEP_UP_FINE\nPAUSE')
    else:r.cmd('BABYSTEP_UP\nBABYSTEP_UP_FINE')
    assert len(offsets(r))==count+1 and offsets(r)[-1]==dict(Z_ADJUST='0.04',MOVE='1',MOVE_SPEED='2')
    assert r.p['gcode_move']['homing_origin']['z']==.04 and prefs==observe(r)['saved']
    assert frozen['saved']==r.f['saved'] # user_pause is allowed to change when the running worker is paused
    count=len(r.moves);r.cmd('RESUME');r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE')
    assert len(r.moves)>count and r.moves[-1]['z_offset']==.04
    locked=dict(accepted_alias='BABYSTEP_UP',rejected_alias='BABYSTEP_UP_FINE',native_offset_dispatches=1,
      move_speed=2,next_extrusion_offset=.04,preferences_unchanged=True,restore_snapshot_unchanged=True)
    r.cmd('RESUME');r.finish();assert r.stats.state=='complete'and all(results(r).values())
   assert not r.f['active']and not r.f['abort_pending']and not r.f['cleanup_pending']
   assert r.p['extruder']['target']==r.p['heater_bed']['target']==0
   assert r.p['gcode_move']['homing_origin']['z']==.1
   rows.append(dict(tool=tool,scenario=scenario,z_observation=locked,state=r.stats.state,heaters_off=True,
    offset_restored=.1,results=results(r),final_dispatched_moves=len(r.moves),producer_equal_81=True,
    producer_sha256=hashlib.sha256(old).hexdigest(),hardware_acceptance=False))
 out.write_text(json.dumps(rows,indent=2)+'\n');print(tool+' paused/running/fault-retry Z controls verified',flush=True)
