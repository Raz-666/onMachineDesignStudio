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
  from test_release98_retraction_priority import install
  r.fr=install(r);r.p['save_variables']['variables']['material']='PLA';r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
  r.register('NOTIFY',lambda c:None,extended=True)
  r.register('M117',lambda c:r.events.append(('M117',{'raw':c.get_raw_command_parameters()})))
  if old:
   b=(ROOT/'testfixtures/retract_result_26_98.cfg.xz').read_bytes();assert hashlib.sha256(b).hexdigest()=='bb49c5cfea1a031ec99e2d575ac66838c59ca420b41c5bdd2466b303877d277b'
   c=configparser.RawConfigParser(interpolation=None);c.read_string(lzma.decompress(b).decode())
   for s in c.sections():r.cfg.set(s,'gcode',c.get(s,'gcode'))
  if configure:configure(r)
  spec,req,_=artifact(CASES[3]);path,_=CASES[3][2].publish(d,spec,req);r.start(path);r.body()
  try:
   if finish:r.finish()
   yield r
  finally:
   if r.sd.current_file is not None:r.sd.current_file.close()

def state(r):
 return deepcopy((r.p['save_variables']['variables'],r.p['extruder'],r.f,r.moves,r.fr.get_status(0),r.p['gcode_macro _STATE']))

class RetractContext(unittest.TestCase):
 def blocked(self,r,command='RETRACT_SD_RESULT BLOCK=2'):
  before=state(r);n=len(r.events);r.cmd(command);self.assertEqual(before,state(r))
  self.assertTrue(any(name=='RESPOND' for name,p in r.events[n:]));self.assertFalse(any(name in ('SET_RETRACTION_BASE','SAVE_VARIABLE','G1','M117') for name,p in r.events[n:]))
 def test_historical_dispatch_accepts_previous_material(self):
  with run(old=True)as r:
   r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertEqual(1.,r.p['save_variables']['variables']['ov_retract_len'])
 def test_same_context_applies_frozen_math_after_cooldown_and_sweep_edits(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['retract_sd_result']);self.assertEqual(1,snap['schema']);self.assertEqual('PLA',snap['context']['material']);self.assertEqual((210.,60.),(snap['test']['hot'],snap['test']['bed']));sv.update(rt_start=5,rt_step=2,rt_nb=15)
   self.assertEqual(0,r.p['extruder']['target']);r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertEqual(1.,sv['ov_retract_len']);self.assertEqual(snap,sv['retract_sd_result']);r.cmd('RETRACT_SD_RESULT BLOCK=1');self.assertEqual(.5,sv['ov_retract_len'])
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
   for key,value in (('ov_drive','BOWDEN'),('rt_hotend',230),('rt_bed',75),('ov_hotend_first',225),('ov_hotend_after_on',True),('ov_bed',70),('ov_bed_after_on',True),('ov_fan',70),('ov_fan_on',True),('mat_pla_hot1',225),('mat_pla_fan',50),('ov_pa_smooth',.08),('ov_pa_smooth_on',True),('mat_pla_pasmooth',.08),('ov_pa',.12),('ov_retract_speed',30),('ov_retract_speed_on',True),('ov_unretract_speed',29),('rt_rspeed',28),('mat_pla_retlen',2),('mat_pla_retspd',29),('mat_pla_unret',28)):
    sv.clear();sv.update(deepcopy(old));sv[key]=value;self.blocked(r)
 def test_missing_material_or_rotation_distance_cannot_create_auto_apply_trust(self):
  for key in ('material','rotation_distance'):
   with run(finish=False)as r:
    # Changing/removing it after BEGIN also must not re-label the original run.
    target=r.p['save_variables']['variables'] if key=='material'else r.p['configfile']['settings']['extruder'];target.pop(key);r.finish();self.blocked(r)
 def test_manual_fan_change_is_latched_even_when_restored(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=50\nFLOW_SD_FAN PCT=0');r.cmd('RESUME');r.finish();self.assertTrue(r.p['save_variables']['variables']['retract_sd_result']['fan_changed']);self.blocked(r)
 def test_no_effect_fan_command_does_not_invalidate(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=0');r.cmd('RESUME');r.finish();r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertEqual(1.,r.p['save_variables']['variables']['ov_retract_len'])
 def test_old_corrupt_or_disk_edited_snapshots_are_never_applied(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['retract_sd_result'])
   for payload in ({},None,[],42,'bad',dict(start=.5,step=.5,blocks=2),dict(snap,schema=2),dict(snap,start=9.),dict(snap,blocks=True),dict(snap,context={}),dict(snap,step=float('nan'))):
    sv['retract_sd_result']=deepcopy(payload);self.blocked(r)
 def test_restart_without_ram_completion_witness_rejects_saved_result(self):
  with run()as r:
   r.f['retract_result']={};self.blocked(r)
 def test_line_selection_rejects_fractional_nonfinite_and_missing(self):
  with run()as r:
   for value in ('','0','-1','1.5','nan','inf','abc','3','True'):
    self.blocked(r,'RETRACT_SD_RESULT'+(' BLOCK='+value if value else ''))
 def test_active_abort_cleanup_native_and_virtual_sd_gates_precede_apply(self):
  with run()as r:
   for flag in ('active','abort_pending','cleanup_pending'):
    r.f[flag]=True;self.blocked(r);r.f[flag]=False
   r.stats.state='paused';self.blocked(r);r.stats.state='printing';self.blocked(r);r.stats.state='complete'
   timer=r.sd.work_timer;r.sd.work_timer=object();self.blocked(r);r.sd.work_timer=timer
   r.p['gcode_macro _STATE']['mode']='waiting';self.blocked(r)
 def test_direct_capture_helper_cannot_relabel_completed_result(self):
  with run()as r:
   before=state(r)
   with self.assertRaises(r.g.error):r.cmd('_RETRACT_SD_CONTEXT CAPTURE=1')
   self.assertEqual(before,state(r))
 def test_public_result_rejects_capture_and_other_extra_parameters(self):
  for finish in (False,True):
   with run(finish=finish)as r:
    self.blocked(r,'RETRACT_SD_RESULT BLOCK=2 CAPTURE=1');self.blocked(r,'RETRACT_SD_RESULT BLOCK=2 FORCE=1')
 def test_capture_cannot_repeat_during_heat_window_before_first_measurement(self):
  with run(finish=False)as r:
   before=state(r)
   with self.assertRaises(r.g.error):r.cmd('_RETRACT_SD_CONTEXT CAPTURE=1')
   self.assertEqual(before,state(r))
 def test_unknown_context_before_begin_produces_only_historical_result(self):
  def missing(r):r.p['save_variables']['variables'].pop('material')
  def corrupt(r):r.p['save_variables']['variables']['ov_fan']=float('nan')
  for configure in (missing,corrupt):
   with run(configure=configure)as r:
    self.assertFalse(r.p['save_variables']['variables']['retract_sd_result']['trusted']);self.blocked(r)
 def test_changed_builtin_material_defaults_are_stale(self):
  with run()as r:
   r.p['gcode_macro _MATERIALS']['presets']['PLA']['fan2']=70;self.blocked(r)
 def test_motion_signature_change_between_measurement_blocks_is_latched(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0 and r.f['test_line']>0,'PAUSE')
   r.cmd('SET_PRESSURE_ADVANCE_BASE ADVANCE=.12\nRESUME');r.finish()
   self.assertTrue(r.p['save_variables']['variables']['retract_sd_result']['motion_changed']);self.blocked(r)
 def test_native_failure_does_not_persist_or_claim_rollback(self):
  for after in (False,True):
   with run()as r:
    before=deepcopy(r.p['save_variables']['variables']);offset=len(r.events);old=r.g.gcode_handlers['SET_RETRACTION_BASE']
    def broken(c):
     if after:old(c)
     raise r.g.error('simulated native Retract failure')
    r.register('SET_RETRACTION_BASE',broken,extended=True)
    with self.assertRaises(r.g.error):r.cmd('RETRACT_SD_RESULT BLOCK=2')
    self.assertEqual(before,r.p['save_variables']['variables']);self.assertFalse(any(n in ('SAVE_VARIABLE','M117','NOTIFY')for n,p in r.events[offset:]))
    self.assertAlmostEqual(1. if after else .75,r.fr.retract_length)
 def test_all_live_pin_masks_win_while_result_only_changes_saved_length_preference(self):
  from test_release98_retraction_priority import pin
  for mask in range(16):
   with self.subTest(mask=mask),run()as r:
    pins=pin(r,mask);before=deepcopy(r.fr.get_status(0));r.cmd('RETRACT_SD_RESULT BLOCK=2')
    expected=dict(before)
    if 'RETRACT_LENGTH'not in pins:expected['retract_length']=1.
    self.assertEqual(expected,r.fr.get_status(0));self.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction']);self.assertEqual(1.,r.p['save_variables']['variables']['ov_retract_len'])
 def test_missing_native_module_is_write_free_and_never_claims_best(self):
  with run()as r:
   r.sync();sync=r.sync;r.sync=lambda:None;r.p.pop('firmware_retraction');self.blocked(r);r.sync=sync
 def test_invalid_live_map_or_effective_preference_cannot_claim_best_or_save(self):
  with run()as r:
   r.p['gcode_macro _STATE']['live_retraction']={'TYPO':1};before=state(r);i=len(r.events);r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertEqual(before,state(r))
   self.assertFalse(any(n in ('SET_RETRACTION_BASE','SAVE_VARIABLE')for n,p in r.events[i:]));self.assertNotIn('ov_retract_len',r.p['save_variables']['variables'])
   # Capturing the actual raw display text catches the old unconditional Best tail.
   messages=[];r.register('M117',lambda c:messages.append(c.get_raw_command_parameters()));r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertFalse(any('Best' in m for m in messages))
 def test_historical_missing_native_module_still_claims_best(self):
  with run(old=True)as r:
   r.sync();r.sync=lambda:None;r.p.pop('firmware_retraction');messages=[];r.register('M117',lambda c:messages.append(c.get_raw_command_parameters()))
   r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertNotIn('ov_retract_len',r.p['save_variables']['variables']);self.assertTrue(any('Best' in m for m in messages))
 def test_original_workflow_gzips_restore_exact(self):
  for version in ('82','83'):
   p=ROOT/('docs-notes/verification-26.'+version+'/workflow-06.txt.gz.delta.xz');blob=restore(p)
   expected=next(line.split()[0]for line in (p.parent/'SHA256SUMS').read_text().splitlines()if line.split()[-1]=='workflow-06.txt.gz')
   self.assertEqual(expected,hashlib.sha256(blob).hexdigest())

if __name__=='__main__':unittest.main(verbosity=2)
