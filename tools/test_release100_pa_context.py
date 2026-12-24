#!/usr/bin/env python3
"""Pinned dispatch/SD-reader context regression; thermal/motor devices simulated."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import configparser,hashlib,json,lzma,tempfile,unittest
from test_release80_calibration_heat import CASES,artifact,Rig
from restore_evidence_delta import restore
ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def run(old=False,finish=True,configure=None):
 with tempfile.TemporaryDirectory()as d:
  r=Rig(d)
  from test_release97_material_profiles import context
  context(r);r.p['save_variables']['variables']['material']='PLA';r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
  r.register('NOTIFY',lambda c:None,extended=True)
  if old:
   b=(ROOT/'testfixtures/pa_result_26_97.cfg.xz').read_bytes();assert hashlib.sha256(b).hexdigest()=='c11b935c6d913a3919a864a2056e7541f9b43af2ef03e943e3a0ad52b1cb723c'
   c=configparser.RawConfigParser(interpolation=None);c.read_string(lzma.decompress(b).decode())
   for s in c.sections():r.cfg.set(s,'gcode',c.get(s,'gcode'))
  if configure:configure(r)
  spec,req,_=artifact(CASES[2]);path,_=CASES[2][2].publish(d,spec,req);r.start(path);r.body()
  try:
   if finish:r.finish()
   yield r
  finally:
   if r.sd.current_file is not None:r.sd.current_file.close()

def state(r):
 return deepcopy((r.p['save_variables']['variables'],r.p['extruder'],r.f,r.moves))

class PAContext(unittest.TestCase):
 def blocked(self,r,command='PA_SD_RESULT SEG=2'):
  before=state(r);n=len(r.events);r.cmd(command);self.assertEqual(before,state(r))
  self.assertTrue(any(name=='RESPOND' for name,p in r.events[n:]));self.assertFalse(any(name in ('SET_PRESSURE_ADVANCE_BASE','SAVE_VARIABLE','G1','M117') for name,p in r.events[n:]))
 def test_historical_dispatch_accepts_previous_material(self):
  with run(old=True)as r:
   r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');r.cmd('PA_SD_RESULT SEG=2');self.assertEqual(.005,r.p['save_variables']['variables']['ov_pa'])
 def test_same_context_applies_frozen_math_after_cooldown_and_sweep_edits(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['pa_sd_result']);self.assertEqual(1,snap['schema']);self.assertEqual('PLA',snap['context']['material']);self.assertEqual((210.,60.),(snap['test']['hot'],snap['test']['bed']));sv.update(pa_cal_start=.1,pa_cal_step=.04)
   self.assertEqual(0,r.p['extruder']['target']);r.cmd('PA_SD_RESULT SEG=2');self.assertEqual(.005,sv['ov_pa']);self.assertEqual(snap,sv['pa_sd_result']);r.cmd('PA_SD_RESULT SEG=3');self.assertEqual(.01,sv['ov_pa'])
 def test_changed_material_is_write_free(self):
  with run()as r:
   r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');self.blocked(r)
 def test_changed_physical_extruder_config_is_write_free(self):
  with run()as r:
   cfg=r.p['configfile']['settings']['extruder'];old=deepcopy(cfg)
   for key,value in (('nozzle_diameter',.6),('filament_diameter',2.85),('rotation_distance',34),('gear_ratio','50:10')):
    cfg.clear();cfg.update(old);cfg[key]=value;self.blocked(r)
 def test_selected_temperature_fan_and_profile_preference_changes_are_stale(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];old=deepcopy(sv)
   for key,value in (('pa_cal_hotend',230),('pa_cal_bed',75),('ov_hotend_first',225),('ov_hotend_after_on',True),('ov_bed',70),('ov_bed_after_on',True),('ov_fan',70),('ov_fan_on',True),('mat_pla_hot1',225),('mat_pla_fan',50),('ov_pa_smooth',.08),('ov_pa_smooth_on',True),('mat_pla_pasmooth',.08)):
    sv.clear();sv.update(deepcopy(old));sv[key]=value;self.blocked(r)
 def test_missing_material_or_rotation_distance_cannot_create_auto_apply_trust(self):
  for key in ('material','rotation_distance'):
   with run(finish=False)as r:
    # Changing/removing it after BEGIN also must not re-label the original run.
    target=r.p['save_variables']['variables'] if key=='material'else r.p['configfile']['settings']['extruder'];target.pop(key);r.finish();self.blocked(r)
 def test_manual_fan_change_is_latched_even_when_restored(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=50\nFLOW_SD_FAN PCT=0');r.cmd('RESUME');r.finish();self.assertTrue(r.p['save_variables']['variables']['pa_sd_result']['fan_changed']);self.blocked(r)
 def test_no_effect_fan_command_does_not_invalidate(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=0');r.cmd('RESUME');r.finish();r.cmd('PA_SD_RESULT SEG=2');self.assertEqual(.005,r.p['save_variables']['variables']['ov_pa'])
 def test_old_corrupt_or_disk_edited_snapshots_are_never_applied(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['pa_sd_result'])
   for payload in ({},None,[],42,'bad',dict(start=.02,step=.01,lines=3),dict(snap,schema=2),dict(snap,start=.19),dict(snap,lines=True),dict(snap,context={}),dict(snap,step=float('nan'))):
    sv['pa_sd_result']=deepcopy(payload);self.blocked(r)
 def test_restart_without_ram_completion_witness_rejects_saved_result(self):
  with run()as r:
   r.f['pa_result']={};self.blocked(r)
 def test_line_selection_rejects_fractional_nonfinite_and_missing(self):
  with run()as r:
   for value in ('','0','-1','1.5','nan','inf','abc','4','True'):
    self.blocked(r,'PA_SD_RESULT'+(' SEG='+value if value else ''))
 def test_active_abort_cleanup_native_and_virtual_sd_gates_precede_apply(self):
  with run()as r:
   for flag in ('active','abort_pending','cleanup_pending'):
    r.f[flag]=True;self.blocked(r);r.f[flag]=False
   r.stats.state='paused';self.blocked(r);r.stats.state='printing';self.blocked(r);r.stats.state='complete'
   r.p['gcode_macro _STATE']['mode']='waiting';self.blocked(r)
 def test_direct_capture_helper_cannot_relabel_completed_result(self):
  with run()as r:
   before=state(r)
   with self.assertRaises(r.g.error):r.cmd('_PA_SD_CONTEXT CAPTURE=1')
   self.assertEqual(before,state(r))
 def test_public_result_rejects_capture_and_other_extra_parameters(self):
  for finish in (False,True):
   with run(finish=finish)as r:
    self.blocked(r,'PA_SD_RESULT SEG=2 CAPTURE=1');self.blocked(r,'PA_SD_RESULT SEG=2 FORCE=1')
 def test_capture_cannot_repeat_during_heat_window_before_first_measurement(self):
  with run(finish=False)as r:
   before=state(r)
   with self.assertRaises(r.g.error):r.cmd('_PA_SD_CONTEXT CAPTURE=1')
   self.assertEqual(before,state(r))
 def test_unknown_context_before_begin_produces_only_historical_result(self):
  def missing(r):r.p['save_variables']['variables'].pop('material')
  def corrupt(r):r.p['save_variables']['variables']['ov_fan']=float('nan')
  for configure in (missing,corrupt):
   with run(configure=configure)as r:
    self.assertFalse(r.p['save_variables']['variables']['pa_sd_result']['trusted']);self.blocked(r)
 def test_changed_builtin_material_defaults_are_stale(self):
  with run()as r:
   r.p['gcode_macro _MATERIALS']['presets']['PLA']['fan2']=70;self.blocked(r)
 def test_smoothing_time_change_between_measurement_lines_is_latched(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0 and r.f['test_line']>0,'PAUSE')
   # Fault injection into the real subsequent dispatcher, not a policy double.
   name='gcode_macro _PA_SD_VALUE';body=r.cfg.get(name,'gcode');r.cfg.set(name,'gcode',body.replace('set t = params.TIME|default(-1)|float','set t = 0.12'))
   r.cmd('RESUME');r.finish()
   self.assertTrue(r.p['save_variables']['variables']['pa_sd_result']['smooth_changed']);self.blocked(r)
 def test_native_failure_does_not_persist_or_claim_rollback(self):
  for after in (False,True):
   with run()as r:
    before=deepcopy(r.p['save_variables']['variables']);offset=len(r.events)
    def broken(c):
     if after:r.device('SET_PRESSURE_ADVANCE_BASE',c)
     raise r.g.error('simulated native PA failure')
    r.register('SET_PRESSURE_ADVANCE_BASE',broken,extended=True)
    with self.assertRaises(r.g.error):r.cmd('PA_SD_RESULT SEG=2')
    self.assertEqual(before,r.p['save_variables']['variables']);self.assertFalse(any(n in ('SAVE_VARIABLE','M117','NOTIFY')for n,p in r.events[offset:]))
    self.assertAlmostEqual(.005 if after else .077,r.p['extruder']['pressure_advance'])
 def test_original_85_workflow_gzip_restores_exact(self):
  p=ROOT/'docs-notes/verification-26.85/workflow-06.txt.gz.delta.xz';blob=restore(p)
  expected=next(line.split()[0]for line in (p.parent/'SHA256SUMS').read_text().splitlines()if line.split()[-1]=='workflow-06.txt.gz')
  self.assertEqual(expected,hashlib.sha256(blob).hexdigest())

if __name__=='__main__':unittest.main(verbosity=2)
