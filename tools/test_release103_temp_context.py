#!/usr/bin/env python3
"""Pinned real dispatch/VirtualSD; simulated heaters/motors, no physical approval."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import configparser,hashlib,lzma,tempfile,unittest
from test_release80_calibration_heat import CASES,artifact,Rig
ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def run(old=False,finish=True,configure=None,explicit=None):
 with tempfile.TemporaryDirectory()as d:
  r=Rig(d)
  from test_release98_retraction_priority import install
  r.fr=install(r);r.p['save_variables']['variables']['material']='PLA';r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
  r.register('NOTIFY',lambda c:None,extended=True)
  r.register('M117',lambda c:r.events.append(('M117',{'raw':c.get_raw_command_parameters()})))
  if old:
   blob=(ROOT/'testfixtures/temp_result_26_100.cfg.xz').read_bytes();assert hashlib.sha256(blob).hexdigest()=='32224c274943fae808761798512c3254ec6a796a4e872a1e37c98fbf0fefb374'
   cfg=configparser.RawConfigParser(interpolation=None);cfg.read_string(lzma.decompress(blob).decode())
   for s in cfg.sections():r.cfg.set(s,'gcode',cfg.get(s,'gcode'))
  if configure:configure(r)
  if explicit:
   from test_release78_temp_sd import artifact as make
   spec,req,_,_=make(blocks=2,block=1,size=10,**explicit)
  else:spec,req,_=artifact(CASES[4])
  path,_=CASES[4][2].publish(d,spec,req);r.start(path);r.body()
  try:
   if finish:r.finish()
   yield r
  finally:
   if r.sd.current_file is not None:r.sd.current_file.close()

def state(r):
 return deepcopy((r.p['save_variables']['variables'],r.p['extruder'],r.p['heater_bed'],r.p['gcode_move'],r.p['fan'],r.f,r.moves,r.fr.get_status(0),r.p['gcode_macro _STATE']))

class TempContext(unittest.TestCase):
 def blocked(self,r,command='TEMP_SD_RESULT BLOCK=2'):
  before=state(r);i=len(r.events);r.cmd(command);self.assertEqual(before,state(r))
  self.assertTrue(any(n=='RESPOND'for n,p in r.events[i:]));self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','M117','G1','SET_HEATER_TEMPERATURE','SET_RETRACTION_BASE')for n,p in r.events[i:]))
 def test_historical_dispatch_applies_previous_material(self):
  with run(old=True)as r:
   r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0\nTEMP_SD_RESULT BLOCK=2');self.assertEqual(215,r.p['save_variables']['variables']['ov_hotend_first'])
 def test_same_context_frozen_math_cooldown_and_reselection_without_heating(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['temp_sd_result']);self.assertEqual(1,snap['schema']);self.assertEqual('PLA',snap['context']['material']);self.assertEqual((220.,60.),(snap['test']['hot'],snap['test']['bed']));sv.update(ttg_start=250,ttg_step=10,ttg_nb=12)
   before=deepcopy((r.p['extruder'],r.p['heater_bed'],r.p['gcode_move'],r.fr.get_status(0),r.moves));r.cmd('TEMP_SD_RESULT BLOCK=2');self.assertEqual((215,215,True,True),tuple(sv[k]for k in ('ov_hotend_first','ov_hotend_after','ov_hotend_first_on','ov_hotend_after_on')));self.assertEqual(before,(r.p['extruder'],r.p['heater_bed'],r.p['gcode_move'],r.fr.get_status(0),r.moves));self.assertEqual(snap,sv['temp_sd_result']);r.cmd('TEMP_SD_RESULT BLOCK=1');self.assertEqual(220,sv['ov_hotend_after'])
 def test_ascending_sweep_applies_frozen_integer(self):
  with run(explicit=dict(start=200,step=5))as r:
   r.cmd('TEMP_SD_RESULT BLOCK=2');self.assertEqual(205,r.p['save_variables']['variables']['ov_hotend_after'])
 def test_changed_material_is_write_free(self):
  with run()as r:
   r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');self.blocked(r)
 def test_hardware_and_thermal_limits_changed_after_run_are_stale(self):
  with run()as r:
   cfg=r.p['configfile']['settings']['extruder'];old=deepcopy(cfg)
   for key,value in (('nozzle_diameter',.6),('filament_diameter',2.85),('rotation_distance',34),('gear_ratio','50:10'),('min_extrude_temp',210),('max_temp',240)):
    cfg.clear();cfg.update(old);cfg[key]=value;self.blocked(r)
   cfg.clear();cfg.update(old);r.p['configfile']['settings']['heater_bed']['max_temp']=100;self.blocked(r)
   r.p['configfile']['settings'].pop('heater_bed');self.blocked(r)
 def test_selected_profile_fan_bed_flow_pa_and_retraction_changes_are_stale(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];old=deepcopy(sv)
   for key,value in (('ov_drive','BOWDEN'),('ttg_bed',75),('ttg_fan',70),('ttg_speed',55),('ov_bed',70),('ov_bed_after_on',True),('ov_fan',70),('ov_fan_on',True),('ov_pa_smooth',.08),('ov_pa',.12),('ov_flow',107),('ov_retract_len',1.5),('ov_retract_speed',30),('ov_unretract_speed',29),('mat_pla_flow',105),('mat_pla_retlen',2),('mat_pla_hot1',225),('mat_pla_fan',50)):
    sv.clear();sv.update(deepcopy(old));sv[key]=value;self.blocked(r)
 def test_missing_context_before_begin_never_gains_automatic_trust(self):
  def missing(r):r.p['save_variables']['variables'].pop('material')
  def corrupt(r):r.p['save_variables']['variables']['ov_fan']=float('nan')
  def missing_rotation(r):r.p['configfile']['settings']['extruder'].pop('rotation_distance')
  for configure in (missing,corrupt,missing_rotation):
   with run(configure=configure)as r:
    self.assertFalse(r.p['save_variables']['variables']['temp_sd_result']['trusted']);self.blocked(r)
 def test_missing_context_after_begin_does_not_relabel_original_run(self):
  for key in ('material','rotation_distance'):
   with run(finish=False)as r:
    dest=r.p['save_variables']['variables']if key=='material'else r.p['configfile']['settings']['extruder'];dest.pop(key);r.finish();self.blocked(r)
 def test_manual_fan_change_is_latched_even_when_restored(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=50\nFLOW_SD_FAN PCT=0\nRESUME');r.finish();self.assertTrue(r.p['save_variables']['variables']['temp_sd_result']['fan_changed']);self.blocked(r)
 def test_no_effect_fan_command_and_planned_l1_transition_remain_valid(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=0\nRESUME');r.finish();self.assertFalse(r.p['save_variables']['variables']['temp_sd_result']['fan_changed']);r.cmd('TEMP_SD_RESULT BLOCK=2');self.assertEqual(215,r.p['save_variables']['variables']['ov_hotend_first'])
 def test_motion_signature_changes_at_measurement_boundaries_are_latched(self):
  for cmd in ('SET_PRESSURE_ADVANCE_BASE ADVANCE=.12','SET_PRESSURE_ADVANCE_BASE SMOOTH_TIME=.08','M99221 S107'):
   with run(finish=False)as r:
    r.block_gate(1);r.heat();r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0 and r.f['test_line']>0,'PAUSE');r.cmd(cmd+'\nRESUME');r.finish();self.assertTrue(r.p['save_variables']['variables']['temp_sd_result']['motion_changed']);self.blocked(r)
 def test_corrupt_old_and_disk_edited_snapshots_are_write_free(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['temp_sd_result'])
   for payload in ({},None,[],42,'bad',dict(start=220,step=-5,blocks=2),dict(snap,schema=2),dict(snap,start=250.),dict(snap,blocks=True),dict(snap,context={}),dict(snap,step=float('nan'))):
    sv['temp_sd_result']=deepcopy(payload);self.blocked(r)
 def test_restart_without_ram_completion_witness_is_write_free(self):
  with run()as r:
   r.f['temp_result']={};self.blocked(r)
 def test_block_selection_rejects_missing_fractional_and_nonfinite(self):
  with run()as r:
   for v in ('','0','-1','1.5','nan','inf','abc','3','True'):
    self.blocked(r,'TEMP_SD_RESULT'+(' BLOCK='+v if v else ''))
 def test_busy_failure_native_and_virtual_sd_worker_gates_are_write_free(self):
  with run()as r:
   for flag in ('active','abort_pending','cleanup_pending'):
    r.f[flag]=True;self.blocked(r);r.f[flag]=False
   for status in ('printing','paused'):
    r.stats.state=status;self.blocked(r)
   r.stats.state='complete';timer=r.sd.work_timer;r.sd.work_timer=object();self.blocked(r);r.sd.work_timer=timer;r.p['gcode_macro _STATE']['mode']='waiting';self.blocked(r)
 def test_public_extra_parameters_cannot_invoke_capture(self):
  for finish in (False,True):
   with run(finish=finish)as r:
    self.blocked(r,'TEMP_SD_RESULT BLOCK=2 CAPTURE=1');self.blocked(r,'TEMP_SD_RESULT BLOCK=2 FORCE=1')
 def test_capture_cannot_repeat_or_relabel_completed_result(self):
  for finish in (False,True):
   with run(finish=finish)as r:
    before=state(r)
    with self.assertRaises(r.g.error):r.cmd('_TEMP_SD_CONTEXT CAPTURE=1')
    self.assertEqual(before,state(r))
 def test_changed_builtin_material_defaults_are_stale(self):
  with run()as r:
   r.p['gcode_macro _MATERIALS']['presets']['PLA']['hot1']=225;self.blocked(r)
 def test_all_16_live_retraction_pin_masks_are_retained(self):
  from test_release98_retraction_priority import pin
  for mask in range(16):
   with self.subTest(mask=mask),run()as r:
    pins=pin(r,mask);before=deepcopy(r.fr.get_status(0));r.cmd('TEMP_SD_RESULT BLOCK=2');self.assertEqual(before,r.fr.get_status(0));self.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction']);self.assertEqual(215,r.p['save_variables']['variables']['ov_hotend_after'])
 def test_failure_before_first_save_has_no_writes_or_success_display(self):
  with run()as r:
   before=state(r);i=len(r.events)
   def fail(c):raise r.g.error('injected first save failure')
   r.register('SAVE_VARIABLE',fail,extended=True)
   with self.assertRaises(r.g.error):r.cmd('TEMP_SD_RESULT BLOCK=2')
   self.assertEqual(before,state(r));self.assertFalse(any(n=='M117'for n,p in r.events[i:]))
 def test_failure_after_first_save_is_partial_not_rollback_or_best(self):
  with run()as r:
   native=r.g.gcode_handlers['SAVE_VARIABLE'];i=len(r.events)
   def fail(c):native(c);raise r.g.error('injected post-effect save failure')
   r.register('SAVE_VARIABLE',fail,extended=True)
   with self.assertRaises(r.g.error):r.cmd('TEMP_SD_RESULT BLOCK=2')
   sv=r.p['save_variables']['variables'];self.assertEqual(215,sv['ov_hotend_first']);self.assertNotIn('ov_hotend_after',sv);self.assertFalse(any(n=='M117'for n,p in r.events[i:]))
 def test_second_setter_failure_leaves_first_preference_but_no_global_best_tail(self):
  with run()as r:
   native=r.g.gcode_handlers['SAVE_VARIABLE'];i=len(r.events)
   def fail(c):
    if c.get('VARIABLE')=='ov_hotend_after':raise r.g.error('injected second preference failure')
    native(c)
   r.register('SAVE_VARIABLE',fail,extended=True)
   with self.assertRaises(r.g.error):r.cmd('TEMP_SD_RESULT BLOCK=2')
   sv=r.p['save_variables']['variables'];self.assertEqual(215,sv['ov_hotend_first']);self.assertIs(True,sv['ov_hotend_first_on']);self.assertNotIn('ov_hotend_after',sv);self.assertFalse(any(n=='M117'and 'Best'in p.get('raw','')for n,p in r.events[i:]))
 def test_historical_success_has_unconditional_best_new_success_delegates_only(self):
  for old in (True,False):
   with run(old=old)as r:
    i=len(r.events);r.cmd('TEMP_SD_RESULT BLOCK=2');self.assertEqual(old,any(n=='M117'and 'Best'in p.get('raw','')for n,p in r.events[i:]));self.assertEqual(215,r.p['save_variables']['variables']['ov_hotend_after'])
 def test_unsupported_old_range_metadata_never_applies_even_with_matching_ram(self):
  # Admin mutations are outside the trust contract; still exercise numeric gates
  # independently from the saved/RAM inequality rejection.
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['temp_sd_result'])
   for updates in (dict(start=300),dict(start=160),dict(start=220.5),dict(step=0),dict(step=-100),dict(step=float('nan')),dict(blocks=True),dict(blocks=13)):
    bad=dict(deepcopy(snap),**updates);sv['temp_sd_result']=bad;r.f['temp_result']=deepcopy(bad);self.blocked(r)
 def test_historical_evidence_logs_restore_exact_original_containers(self):
  from restore_evidence_delta import restore
  for version in ('78','79'):
   p=ROOT/('docs-notes/verification-26.'+version+'/workflow-06.txt.gz.delta.xz');blob=restore(p);expected=next(line.split()[0]for line in (p.parent/'SHA256SUMS').read_text().splitlines()if line.split()[-1]=='workflow-06.txt.gz');self.assertEqual(expected,hashlib.sha256(blob).hexdigest())

if __name__=='__main__':unittest.main(verbosity=2)
