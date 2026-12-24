#!/usr/bin/env python3
"""Pinned GCode/VirtualSD result reporting. Devices simulated; no physical certificate."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import configparser,hashlib,lzma,tempfile,unittest
from test_release80_calibration_heat import Rig
from test_release79_iron_sd import artifact
import r2_iron_sd as iron
ROOT=Path(__file__).resolve().parents[1]

@contextmanager
def run(old=False,finish=True,configure=None,cards=2):
 with tempfile.TemporaryDirectory()as d:
  r=Rig(d)
  from test_release98_retraction_priority import install
  r.fr=install(r);r.p['save_variables']['variables']['material']='PLA';r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
  r.register('NOTIFY',lambda c:None,extended=True)
  r.register('M117',lambda c:r.events.append(('M117',{'raw':c.get_raw_command_parameters()})))
  if old:
   blob=(ROOT/'testfixtures/iron_result_26_101.cfg.xz').read_bytes();assert hashlib.sha256(blob).hexdigest()=='c29b224d224e0890afaba1bf0a72c2f34b553266bcd3ad932231a4ff4313b7d3'
   cfg=configparser.RawConfigParser(interpolation=None);cfg.read_string(lzma.decompress(blob).decode())
   for s in cfg.sections():r.cfg.set(s,'gcode',cfg.get(s,'gcode'))
  if configure:configure(r)
  spec,req,_,_=artifact(cards=cards,base=1,length=12,depth=2);path,_=iron.publish(d,spec,req);r.start(path);r.body()
  try:
   if finish:r.finish()
   yield r
  finally:
   if r.sd.current_file is not None:r.sd.current_file.close()

def state(r):
 return deepcopy((r.p['save_variables']['variables'],r.p['extruder'],r.p['heater_bed'],r.p['gcode_move'],r.p['fan'],r.f,r.moves,r.fr.get_status(0),r.p['gcode_macro _STATE']))

def reports(r,offset=0):return [p.get('MSG','')for n,p in r.events[offset:]if n=='RESPOND'and 'Ironing card 'in p.get('MSG','')]

class IronContext(unittest.TestCase):
 def blocked(self,r,command='IRON_SD_RESULT CARD=2'):
  before=state(r);i=len(r.events);r.cmd(command);self.assertEqual(before,state(r));self.assertFalse(reports(r,i));self.assertTrue(any(n=='RESPOND'for n,p in r.events[i:]));self.assertFalse(any(n!='RESPOND'for n,p in r.events[i:]))
 def reported(self,r,card=2):
  before=state(r);i=len(r.events);r.cmd('IRON_SD_RESULT CARD='+str(card));self.assertEqual(before,state(r));self.assertEqual(1,len(reports(r,i)));self.assertTrue(all(n in ('RESPOND','M117')for n,p in r.events[i:]));return reports(r,i)[0]
 def test_historical_material_switch_still_reports_old_values_without_warning(self):
  with run(old=True)as r:
   r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');self.assertIn('flow 15.0% of full line, speed 30.0mm/s',self.reported(r))
 def test_same_context_reports_absolute_frozen_pair_without_any_state_writes(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['iron_sd_result']);self.assertEqual(1,snap['schema']);self.assertEqual('PLA',snap['context']['material']);self.assertEqual((200.,60.),(snap['test']['hot'],snap['test']['bed']));self.assertIn('no overrides applied',self.reported(r));self.assertIn('flow 10.0%',self.reported(r,1));self.assertEqual(snap,sv['iron_sd_result'])
 def test_all_six_cards_preserve_frozen_values_after_editor_changes(self):
  with run(cards=6)as r:
   sv=r.p['save_variables']['variables'];sv.update(iron_cal_cards=1,iron_cal_f1=99,iron_cal_s1=170,iron_cal_sl=9,iron_cal_layer=.3)
   for n,pair in enumerate(sv['iron_sd_result']['values'],1):
    self.assertIn('flow '+str(pair[0])+'% of full line, speed '+str(pair[1])+'mm/s',self.reported(r,n))
 def test_single_card_result_is_valid_and_has_no_second_card(self):
  with run(cards=1)as r:self.reported(r,1);self.blocked(r)
 def test_changed_material_refuses_current_card_report(self):
  with run()as r:r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');self.blocked(r)
 def test_changed_hardware_and_thermal_or_motion_config_are_stale(self):
  with run()as r:
   cfg=r.p['configfile']['settings'];old=deepcopy(cfg)
   for section,key,value in (('extruder','nozzle_diameter',.6),('extruder','filament_diameter',2.85),('extruder','rotation_distance',34),('extruder','gear_ratio','50:10'),('extruder','min_extrude_temp',190),('extruder','max_temp',260),('heater_bed','max_temp',100),('printer','max_velocity',250),('printer','max_accel',3500)):
    cfg.clear();cfg.update(deepcopy(old));cfg[section][key]=value;self.blocked(r)
 def test_missing_extruder_bed_or_printer_sections_refuse_without_template_error(self):
  with run()as r:
   cfg=r.p['configfile']['settings'];old=deepcopy(cfg)
   for name in ('extruder','heater_bed','printer'):
    cfg.clear();cfg.update(deepcopy(old));cfg.pop(name);self.blocked(r)
 def test_selected_temperature_fan_material_motion_preferences_are_stale(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];old=deepcopy(sv)
   for key,value in (('iron_cal_temp',230),('pa_cal_accel',2500),('ov_velocity',180),('ov_velocity_on',True),('ov_accel',4000),('ov_square_corner',7),('ov_min_cruise',.2),('ov_drive','BOWDEN'),('ov_hotend_first',230),('ov_hotend_after_on',True),('ov_bed',70),('ov_fan',70),('ov_pa_smooth',.08),('ov_pa',.12),('ov_flow',107),('ov_retract_len',1.5),('ov_retract_speed',30),('ov_unretract_speed',29),('mat_pla_flow',105),('mat_pla_retlen',2),('mat_pla_hot1',225),('mat_pla_fan',50)):
    sv.clear();sv.update(deepcopy(old));sv[key]=value;self.blocked(r)
 def test_realistic_acceleration_preferences_do_not_become_unknown_by_wrong_units(self):
  def configure(r):r.p['save_variables']['variables'].update(pa_cal_accel=3000,ov_accel=5000,ov_accel_on=True,ov_velocity=250,ov_velocity_on=True)
  with run(configure=configure)as r:self.reported(r)
 def test_missing_or_corrupt_context_before_begin_never_gains_trust(self):
  def missing(r):r.p['save_variables']['variables'].pop('material')
  def corrupt(r):r.p['save_variables']['variables']['ov_fan']=float('nan')
  def rotation(r):r.p['configfile']['settings']['extruder'].pop('rotation_distance')
  for configure in (missing,corrupt,rotation):
   with run(configure=configure)as r:self.assertFalse(r.p['save_variables']['variables']['iron_sd_result']['trusted']);self.blocked(r)
 def test_context_removed_after_begin_cannot_relabel_completed_result(self):
  for key in ('material','rotation_distance'):
   with run(finish=False)as r:
    dest=r.p['save_variables']['variables']if key=='material'else r.p['configfile']['settings']['extruder'];dest.pop(key);r.finish();self.blocked(r)
 def test_manual_effective_fan_change_latches_even_after_restoring(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=50\nFLOW_SD_FAN PCT=0\nRESUME');r.finish();self.assertTrue(r.p['save_variables']['variables']['iron_sd_result']['fan_changed']);self.blocked(r)
 def test_no_effect_fan_command_keeps_result_valid(self):
  with run(finish=False)as r:
   r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE');r.cmd('FLOW_SD_FAN PCT=0\nRESUME');r.finish();self.assertFalse(r.p['save_variables']['variables']['iron_sd_result']['fan_changed']);self.reported(r)
 def test_pa_smoothing_and_global_flow_changes_at_card_boundaries_latch(self):
  for cmd in ('SET_PRESSURE_ADVANCE_BASE ADVANCE=.12','SET_PRESSURE_ADVANCE_BASE SMOOTH_TIME=.08','M99221 S107'):
   with run(finish=False)as r:
    r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0 and r.f['test_line']==1,'PAUSE');r.cmd(cmd+'\nRESUME');r.finish();self.assertTrue(r.p['save_variables']['variables']['iron_sd_result']['motion_changed']);self.blocked(r)
 def test_corrupt_old_and_disk_edited_snapshots_are_not_reported_as_current(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['iron_sd_result'])
   for payload in ({},None,[],42,'bad',dict(cards=2,values=[[10,20],[15,30]]),dict(snap,schema=2),dict(snap,cards=True),dict(snap,context={}),dict(snap,values=[[99,200],[15,30]])):
    sv['iron_sd_result']=deepcopy(payload);self.blocked(r)
 def test_restart_without_ram_completion_witness_is_historical_only(self):
  with run()as r:r.f['iron_result']={};self.blocked(r)
 def test_card_selection_is_strictly_bounded_integer(self):
  with run()as r:
   for v in ('','0','-1','1.5','nan','inf','abc','3','True'):
    self.blocked(r,'IRON_SD_RESULT'+(' CARD='+v if v else ''))
 def test_active_abort_cleanup_native_and_virtual_sd_gates_precede_reporting(self):
  with run()as r:
   for flag in ('active','abort_pending','cleanup_pending'):
    r.f[flag]=True;self.blocked(r);r.f[flag]=False
   for status in ('printing','paused'):
    r.stats.state=status;self.blocked(r)
   r.stats.state='complete';timer=r.sd.work_timer;r.sd.work_timer=object();self.blocked(r);r.sd.work_timer=timer;r.p['gcode_macro _STATE']['mode']='waiting';self.blocked(r)
 def test_public_extra_parameters_cannot_capture_or_apply(self):
  for finish in (False,True):
   with run(finish=finish)as r:
    for extra in ('CAPTURE=1','FORCE=1','APPLY=1'):
     self.blocked(r,'IRON_SD_RESULT CARD=2 '+extra)
 def test_internal_capture_cannot_repeat_or_relabel_completed_run(self):
  for finish in (False,True):
   with run(finish=finish)as r:
    before=state(r)
    with self.assertRaises(r.g.error):r.cmd('_IRON_SD_CONTEXT CAPTURE=1')
    self.assertEqual(before,state(r))
 def test_changed_builtin_material_defaults_are_stale(self):
  with run()as r:r.p['gcode_macro _MATERIALS']['presets']['PLA']['hot1']=225;self.blocked(r)
 def test_all_16_native_live_pin_masks_are_retained_without_preference_changes(self):
  from test_release98_retraction_priority import pin
  for mask in range(16):
   with self.subTest(mask=mask),run()as r:
    pins=pin(r,mask);before=deepcopy(r.fr.get_status(0));self.reported(r);self.assertEqual(before,r.fr.get_status(0));self.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction'])
 def test_successful_report_cannot_call_any_mutating_command(self):
  with run()as r:
   def forbidden(c):raise AssertionError('report attempted mutation: '+c.get_command())
   for name in ('SET_OVERRIDE_VALUE','SAVE_VARIABLE','SET_GCODE_VARIABLE','SET_HEATER_TEMPERATURE','SET_RETRACTION_BASE'):
    r.register(name,forbidden,extended=True)
   self.reported(r)
 def test_report_failure_before_or_after_first_message_does_not_write_state(self):
  for after in (False,True):
   with run()as r:
    before=state(r);native=r.g.gcode_handlers['RESPOND'];i=len(r.events)
    def broken(c):
     if after:native(c)
     raise r.g.error('injected display failure')
    r.register('RESPOND',broken,extended=True)
    with self.assertRaises(r.g.error):r.cmd('IRON_SD_RESULT CARD=2')
    self.assertEqual(before,state(r));self.assertFalse(any(n=='M117'for n,p in r.events[i:]));self.assertEqual(int(after),len(reports(r,i)))
 def test_matching_ram_admin_corruption_still_exercises_shape_and_numeric_gates(self):
  with run()as r:
   sv=r.p['save_variables']['variables'];snap=deepcopy(sv['iron_sd_result'])
   for updates in (dict(cards=0),dict(cards=True),dict(cards=7),dict(values=None),dict(values='bad'),dict(values={}),dict(values=[[10,20]]),dict(values=[42,[15,30]]),dict(values=[[10],[15,30]]),dict(values=[[True,20],[15,30]]),dict(values=[[float('nan'),20],[15,30]]),dict(values=[[10,float('inf')],[15,30]]),dict(values=[[101,20],[15,30]]),dict(values=[[10,301],[15,30]])):
    bad=dict(deepcopy(snap),**updates);sv['iron_sd_result']=bad;r.f['iron_result']=deepcopy(bad);self.blocked(r)
 def test_historical_evidence_restores_exact_original_gzip_containers(self):
  from restore_evidence_delta import restore
  for version in ('76','77'):
   p=ROOT/('docs-notes/verification-26.'+version+'/workflow-06.txt.gz.delta.xz');blob=restore(p);expected=next(line.split()[0]for line in (p.parent/'SHA256SUMS').read_text().splitlines()if line.split()[-1]=='workflow-06.txt.gz');self.assertEqual(expected,hashlib.sha256(blob).hexdigest())

if __name__=='__main__':unittest.main(verbosity=2)
