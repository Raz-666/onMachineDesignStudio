#!/usr/bin/env python3
"""Real pinned GCode dispatch; manual wall math is NOT printed-job provenance."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import configparser,hashlib,lzma,tempfile,unittest
from test_release80_calibration_heat import Rig,CASES,artifact
ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def run(old=False):
 with tempfile.TemporaryDirectory()as d:
  r=Rig(d)
  from test_release98_retraction_priority import install
  r.fr=install(r);r.p['save_variables']['variables']['material']='PLA';r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
  r.register('NOTIFY',lambda c:None,extended=True)
  r.register('M117',lambda c:r.events.append(('M117',{'raw':c.get_raw_command_parameters()})))
  if old:
   blob=(ROOT/'testfixtures/flow_result_26_99.cfg.xz').read_bytes();assert hashlib.sha256(blob).hexdigest()=='0734e933205cc0a09ff9c31a301376234e3b0a8798dbcf1accdab522af9add40'
   cfg=configparser.RawConfigParser(interpolation=None);cfg.read_string(lzma.decompress(blob).decode())
   for s in cfg.sections():r.cfg.set(s,'gcode',cfg.get(s,'gcode'))
  try:yield r
  finally:
   if r.sd.current_file is not None:r.sd.current_file.close()

def state(r):
 return deepcopy((r.p['save_variables']['variables'],r.p['extruder'],r.p['heater_bed'],r.p['gcode_move'],r.p['fan'],r.f,r.moves,r.fr.get_status(0),r.p['gcode_macro _STATE'],r.p['gcode_macro FLOW_CAL']))

class FlowContext(unittest.TestCase):
 def calc(self,r):r.cmd('FLOW_CAL MEASURE=0.5 TARGET=0.4')
 def blocked(self,r,command='FLOW_CAL_APPLY'):
  before=state(r);i=len(r.events);r.cmd(command);self.assertEqual(before,state(r))
  self.assertTrue(any(n=='RESPOND'for n,p in r.events[i:]));self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','M117','G1','M99221','SET_RETRACTION_BASE','SET_HEATER_TEMPERATURE')for n,p in r.events[i:]))
 def test_historical_material_switch_applies_old_calculation(self):
  with run(old=True)as r:
   self.calc(r);r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0\nFLOW_CAL_APPLY');self.assertEqual(80,r.p['save_variables']['variables']['ov_flow'])
 def test_historical_active_apply_and_setter_change_preference(self):
  with run(old=True)as r:
   # The current generic setter independently blocks calibration writes.
   # Reconstruct both historical components for a real counterexample.
   from test_release94_persist_retraction import historical
   historical(r)
   self.calc(r);r.f['active']=True;r.cmd('FLOW_CAL_APPLY');self.assertEqual(80,r.p['save_variables']['variables']['ov_flow'])
 def test_same_context_stores_exact_manual_inputs_and_applies_saved_only(self):
  with run()as r:
   self.calc(r);sv=r.p['save_variables']['variables'];snap=deepcopy(sv['flow_cal_context']);self.assertEqual(('manual_wall',.4,.5,100.,80.),tuple(snap[k]for k in ('kind','target','measure','base','result')))
   before=deepcopy((r.p['gcode_move'],r.p['extruder'],r.fr.get_status(0)));r.cmd('FLOW_CAL_APPLY');self.assertEqual(80,sv['ov_flow']);self.assertIs(True,sv['ov_flow_on']);self.assertEqual(before,(r.p['gcode_move'],r.p['extruder'],r.fr.get_status(0)));self.assertEqual(snap,sv['flow_cal_context'])
 def test_explicit_base_is_not_current_override_and_does_not_mutate_it(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];sv.update(ov_flow=90.,ov_flow_on=True);r.cmd('FLOW_CAL MEASURE=0.5 TARGET=0.4 BASE=125');self.assertEqual(100.,sv['flow_cal_result']);self.assertEqual(90.,sv['ov_flow']);self.assertEqual(125.,sv['flow_cal_context']['base'])
 def test_legacy_default_base_and_saved_lcd_measurement(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];sv.update(ov_flow=110.,ov_flow_on=True,flow_cal_meas=.5,flow_cal_target=.4);r.cmd('FLOW_CAL');self.assertEqual(88.,sv['flow_cal_result']);sv['ov_flow_on']=False;r.cmd('FLOW_CAL');self.assertEqual(80.,sv['flow_cal_result'])
 def test_material_switch_is_write_free(self):
  with run()as r:
   self.calc(r);r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');self.blocked(r)
 def test_changed_nozzle_filament_rotation_or_gears_is_write_free(self):
  with run()as r:
   self.calc(r);cfg=r.p['configfile']['settings']['extruder'];old=deepcopy(cfg)
   for key,value in (('nozzle_diameter',.6),('filament_diameter',2.85),('rotation_distance',34),('gear_ratio','50:10')):
    cfg.clear();cfg.update(old);cfg[key]=value;self.blocked(r)
 def test_selected_preferences_changed_after_calculation_are_stale(self):
  with run()as r:
   self.calc(r);sv=r.p['save_variables']['variables'];old=deepcopy(sv)
   for key,value in (('ov_drive','BOWDEN'),('ov_flow',105),('ov_flow_on',True),('flow_cal_target',.6),('ov_hotend_first',230),('ov_bed',75),('ov_fan',80),('ov_pa',.12),('ov_pa_smooth',.08),('ov_retract_len',2),('ov_retract_speed',30),('mat_pla_flow',110),('mat_pla_retlen',2),('mat_pla_fan',50),('mat_pla_hot1',225)):
    sv.clear();sv.update(deepcopy(old));sv[key]=value;self.blocked(r)
 def test_changed_builtin_material_defaults_are_stale(self):
  with run()as r:
   self.calc(r);r.p['gcode_macro _MATERIALS']['presets']['PLA']['fan2']=70;self.blocked(r)
 def test_missing_or_corrupt_context_refuses_calculation_and_apply(self):
  for key,value in (('material',None),('ov_flow',float('nan')),('ov_fan',float('inf')),('ov_pa_on',1),('ov_drive','unknown')):
   with run()as r:
    self.calc(r);r.p['save_variables']['variables'][key]=value;self.blocked(r);self.blocked(r,'FLOW_CAL MEASURE=0.5')
 def test_invalid_inputs_and_nonfinite_are_write_free(self):
  with run()as r:
   self.calc(r)
   for key in ('MEASURE','TARGET','BASE'):
    for value in ('nan','inf','-inf','abc','0','-1','10000'):
     self.blocked(r,'FLOW_CAL MEASURE=0.5 TARGET=0.4 BASE=100 '+key+'='+value)
   for cmd in ('FLOW_CAL MEASURE=0.1 TARGET=2','FLOW_CAL MEASURE=2 TARGET=0.1','FLOW_CAL MEASURE=0.09','FLOW_CAL BASE=49','FLOW_CAL BASE=151'):
    self.blocked(r,cmd)
 def test_public_and_internal_extra_parameters_do_not_bypass(self):
  with run()as r:
   self.calc(r)
   for cmd in ('FLOW_CAL APPLY=1','FLOW_CAL CAPTURE=1','FLOW_CAL FORCE=1','FLOW_CAL_APPLY FORCE=1','_FLOW_CAL_CONTEXT APPLY=1 MEASURE=0.5','_FLOW_CAL_CONTEXT APPLY=2'):
    self.blocked(r,cmd)
 def test_old_corrupt_or_edited_snapshots_are_write_free(self):
  with run()as r:
   self.calc(r);sv=r.p['save_variables']['variables'];snap=deepcopy(sv['flow_cal_context'])
   for value in ({},None,[],42,'bad',dict(snap,schema=2),dict(snap,result=90.),dict(snap,kind='sd'),dict(snap,context={}),dict(snap,result=float('nan'))):
    sv['flow_cal_context']=value;self.blocked(r)
 def test_scalar_only_historical_result_never_applies(self):
  with run()as r:
   r.p['save_variables']['variables']['flow_cal_result']=80.;self.blocked(r)
 def test_restart_without_ram_witness_is_write_free(self):
  with run()as r:
   self.calc(r);r.p['gcode_macro FLOW_CAL']['result']={};self.blocked(r)
 def test_edited_scalar_or_measurement_is_stale(self):
  with run()as r:
   self.calc(r);sv=r.p['save_variables']['variables'];sv['flow_cal_result']=85.;self.blocked(r);sv['flow_cal_result']=80.;sv['flow_cal_meas']=.6;self.blocked(r)
 def test_every_busy_or_error_gate_blocks_calculation_and_apply(self):
  with run()as r:
   self.calc(r)
   for flag in ('active','abort_pending','cleanup_pending'):
    r.f[flag]=True;self.blocked(r);self.blocked(r,'FLOW_CAL MEASURE=0.5');r.f[flag]=False
   for status in ('printing','paused'):
    r.stats.state=status;self.blocked(r);self.blocked(r,'FLOW_CAL MEASURE=0.5')
   r.stats.state='complete';r.sd.work_timer=object();self.blocked(r);self.blocked(r,'FLOW_CAL MEASURE=0.5');r.sd.work_timer=None
   r.p['gcode_macro _STATE']['mode']='waiting';self.blocked(r);self.blocked(r,'FLOW_CAL MEASURE=0.5')
 def test_all_six_real_sd_lifecycles_reject_during_pause_and_allow_manual_after(self):
  for case in CASES:
   with self.subTest(tool=case[0]),run()as r:
    self.calc(r);spec,req,_=artifact(case);path,_=case[2].publish(r.root,spec,req);r.start(path);r.body();r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');self.blocked(r);self.blocked(r,'FLOW_CAL MEASURE=0.5');r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.calc(r);r.cmd('FLOW_CAL_APPLY');self.assertEqual(80.,r.p['save_variables']['variables']['ov_flow'])
 def test_sweep_editors_and_cooldown_do_not_rewrite_manual_result(self):
  with run()as r:
   self.calc(r);sv=r.p['save_variables']['variables'];sv.update(flow_test_size=50,rt_start=5,ttg_start=250);r.p['extruder']['temperature']=20;r.cmd('FLOW_CAL_APPLY');self.assertEqual(80.,sv['ov_flow'])
 def test_all_16_live_pin_masks_remain_unchanged(self):
  from test_release98_retraction_priority import pin
  for mask in range(16):
   with self.subTest(mask=mask),run()as r:
    pins=pin(r,mask);self.calc(r);before=deepcopy(r.fr.get_status(0));r.cmd('FLOW_CAL_APPLY');self.assertEqual(before,r.fr.get_status(0));self.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction'])
 def test_setter_failure_before_or_after_first_write_has_no_success_tail(self):
  for after in (False,True):
   with run()as r:
    self.calc(r);old=r.g.gcode_handlers['SAVE_VARIABLE'];i=len(r.events)
    def broken(c):
     if after:old(c)
     raise r.g.error('injected save failure')
    r.register('SAVE_VARIABLE',broken,extended=True)
    with self.assertRaises(r.g.error):r.cmd('FLOW_CAL_APPLY')
    self.assertFalse(any(n=='M117'for n,p in r.events[i:]));self.assertEqual(after,'ov_flow'in r.p['save_variables']['variables'])
 def test_capture_failure_leaves_no_ram_witness_even_after_disk_effect(self):
  for after in (False,True):
   with run()as r:
    self.calc(r);old=r.g.gcode_handlers['SAVE_VARIABLE']
    def broken(c):
     if c.get('VARIABLE')=='flow_cal_context':
      if after:old(c)
      raise r.g.error('injected context save failure')
     old(c)
    r.register('SAVE_VARIABLE',broken,extended=True)
    with self.assertRaises(r.g.error):r.cmd('FLOW_CAL MEASURE=0.4 TARGET=0.4')
    self.assertEqual({},r.p['gcode_macro FLOW_CAL']['result']);self.blocked(r)
 def test_apply_changes_baseline_and_requires_intentional_recalculation(self):
  with run()as r:
   self.calc(r);r.cmd('FLOW_CAL_APPLY');self.blocked(r);r.cmd('FLOW_CAL MEASURE=0.4 TARGET=0.4');r.cmd('FLOW_CAL_APPLY');self.assertEqual(80.,r.p['save_variables']['variables']['ov_flow'])
 def test_manual_calculation_makes_no_job_or_physical_origin_claim(self):
  with run()as r:
   self.calc(r);snap=r.p['save_variables']['variables']['flow_cal_context'];self.assertNotIn('job',snap);self.assertEqual('manual_wall',snap['kind']);self.assertFalse(r.moves);self.assertFalse(r.f['active'])

 def test_historical_evidence_restores_exact_original_ledgers(self):
  from restore_evidence_delta import restore
  for version in ('80','81'):
   p=ROOT/('docs-notes/verification-26.'+version+'/workflow-06.txt.gz.delta.xz');blob=restore(p)
   expected=next(line.split()[0]for line in (p.parent/'SHA256SUMS').read_text().splitlines()if line.split()[-1]=='workflow-06.txt.gz')
   self.assertEqual(expected,hashlib.sha256(blob).hexdigest())

if __name__=='__main__':unittest.main(verbosity=2)
