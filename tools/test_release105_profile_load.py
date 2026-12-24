#!/usr/bin/env python3
"""Shared profile-load boundary on real pinned dispatch/SD; devices simulated."""
from copy import deepcopy
from contextlib import contextmanager
from pathlib import Path
import ast,configparser,hashlib,lzma,tempfile,unittest
from test_release98_retraction_priority import install,pin
from test_release88_unretract_extra import Rig,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
ROOT=Path(__file__).resolve().parents[1]
NAMES=('LOAD_DEFAULT_PRESET','LOAD_DEPOT_PRESET','FILE_PROFILE_LOAD','FILE_PROFILE_AUTO','_PROFILE_APPLY','_OPT_BAKED','_OPT_APPLY_PICKED')
MESSAGE='Kalib SD: Profil-Laden eingefroren - keine Aenderung'
COMMANDS=('LOAD_DEFAULT_PRESET N=1','LOAD_DEPOT_PRESET','FILE_PROFILE_LOAD FILE=part.gcode WHICH=pre','FILE_PROFILE_AUTO FILE=part.gcode','_PROFILE_APPLY SRC=default N=1','_PROFILE_APPLY SRC=depot','_PROFILE_APPLY SRC=file WHICH=post FILE=part.gcode','_PROFILE_APPLY SRC=opt',"_OPT_BAKED SNAP=\"{'material':'ABS','flow':88}\"",'_OPT_APPLY_PICKED IDX=1')

def historic(r):
 blob=(ROOT/'testfixtures/profile_load_26_102.cfg.xz').read_bytes();assert hashlib.sha256(blob).hexdigest()=='99264139888f12f5f6fbe23e842cafdc07996daeaa8638c26492912618405f71'
 c=configparser.RawConfigParser(interpolation=None);c.read_string(lzma.decompress(blob).decode())
 for name in NAMES:r.cfg.set('gcode_macro '+name,'gcode',c.get('gcode_macro '+name,'gcode'))

def seed(r):
 d=dict(material='PETG',overrides=5,bed=72,bed_on=True,hotend_first=235,hotend_first_on=True,pa=.04,pa_on=True,flow=109,flow_on=True,retract_len=2,retract_len_on=True,retract_speed=27,retract_speed_on=True,unretract_speed=29,unretract_speed_on=True,zh_on=True,zh_height=.6,drive='BOWDEN',feats={'wallouter':[True,78,1500,99,.055],'c9':[True,65,700,102]})
 sv=r.p['save_variables']['variables'];sv.update(material='PLA',default_preset_1=deepcopy(d),depot_preset=deepcopy(d),opt_baked=deepcopy(d),preview_file='part.gcode',file_profiles={'part.gcode':dict(pre=deepcopy(d),post=dict(deepcopy(d),flow=111),pre_ep=7,post_ep=9)},file_profiles_on=True)
 r.p['gcode_macro _SDM']={'opt_list':'part_opt.gcode|other.gcode'}
 return sv

def snapshot(r,fr):return deepcopy((status(r,fr),r.timers))

@contextmanager
def idle(old=False):
 with tempfile.TemporaryDirectory()as d:
  r=Rig(d);fr=install(r);seed(r)
  if old:historic(r)
  try:yield r,fr
  finally:
   if r.sd.current_file is not None:r.sd.current_file.close()

class ProfileLoadGuard(unittest.TestCase):
 def blocked(self,r,fr,commands=COMMANDS):
  before=snapshot(r,fr);i=len(r.events)
  for cmd in commands:r.cmd(cmd)
  self.assertEqual(before,snapshot(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*len(commands),r.events[i:])
 def test_historical_all_seven_entries_mutate_during_active_calibration(self):
  for cmd in COMMANDS:
   with self.subTest(cmd=cmd),idle(old=True)as(r,fr):
    r.f['active']=True;before=snapshot(r,fr);r.cmd(cmd);self.assertNotEqual(before,snapshot(r,fr));self.assertTrue(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE')for n,p in r.events))
 def test_all_entries_reject_before_saved_ram_native_timer_or_prompt_changes(self):
  with idle()as(r,fr):
   r.f['active']=True;r.p['gcode_macro _STATE']['opt_pending']=True;r.p['save_variables']['variables']['opt_baseline']={'flow':77};self.blocked(r,fr)
 def test_abort_and_cleanup_latches_independently_block_every_entry(self):
  for flag in ('abort_pending','cleanup_pending'):
   with idle()as(r,fr):r.f[flag]=True;self.blocked(r,fr)
 def test_reserved_native_printing_paused_filenames_block_before_begin(self):
  for family in ('Flow','Smooth','PA','Retract','Temp','Iron'):
   for state in ('printing','paused'):
    with idle()as(r,fr):r.stats.state=state;r.stats.filename=family+'/'+family+'-V1.gcode';self.assertFalse(r.f['active']);self.blocked(r,fr)
 def test_latch_guard_precedes_missing_saved_database_and_state(self):
  with idle()as(r,fr):
   r.f['active']=True
   for k in ('save_variables','gcode_macro _STATE','gcode_macro _MATERIALS','gcode_macro _SDM'):r.p.pop(k)
   for name in NAMES:
    self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Kein Profil'],render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),r.p,dict(FORCE='1',CONFIRM='1')))
    r.cmd(name+' FORCE=1 CONFIRM=1')
   self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*7,r.events)
 def test_force_confirmation_auto_off_and_as_sliced_cannot_bypass(self):
  with idle()as(r,fr):
   r.f['active']=True;r.p['gcode_macro _STATE']['ignore_overrides']=True;r.p['save_variables']['variables']['file_profiles_on']=False
   for extra in (' FORCE=1',' CONFIRM=1',' FORCE=1 CONFIRM=0'):
    self.blocked(r,fr,tuple(cmd+extra for cmd in COMMANDS))
 def test_unlocked_rendered_plans_equal_historic_all_modes_and_empty_profiles(self):
  with idle()as(r,fr),idle(old=True)as(o,fo):
   for empty in (False,True):
    if empty:
     for x in(r,o):x.p['save_variables']['variables'].clear()
    for mode in ('idle','printing','paused','finished'):
     for x in(r,o):x.stats.state=mode;x.stats.filename='Flow/user.gcode';x.p['gcode_macro _STATE']['mode']=mode
     for name in NAMES:
      # Load callers now clear confirmation/refresh display only after apply.
      if name in ('LOAD_DEPOT_PRESET','FILE_PROFILE_LOAD','FILE_PROFILE_AUTO'):continue
      for params in ({},{'N':'1','SRC':'default','FILE':'part.gcode','WHICH':'pre','SNAP':"{'material':'ABS'}",'IDX':'1'},{'CONFIRM':'1','FORCE':'1'}):
       self.assertEqual(render_gcode(o.cfg.get('gcode_macro '+name,'gcode'),o.p,params),render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),r.p,params))
 def test_unlocked_dispatch_write_order_values_and_ui_equal_historic(self):
  for cmd in COMMANDS:
   if cmd.startswith(('LOAD_DEPOT_PRESET','FILE_PROFILE_LOAD','FILE_PROFILE_AUTO')):continue
   with self.subTest(cmd=cmd),idle()as(r,fr),idle(old=True)as(o,fo):
    before=fr.get_status(0);r.cmd(cmd);o.cmd(cmd);self.assertEqual(o.events,r.events);self.assertEqual(snapshot(o,fo),snapshot(r,fr));self.assertEqual(before,fr.get_status(0))
 def test_confirm_first_press_arms_only_outside_guard_and_second_press_loads(self):
  for cmd,key in (('LOAD_DEPOT_PRESET','pld'),('FILE_PROFILE_LOAD FILE=part.gcode','plf')):
   with idle()as(r,fr):
    sv=deepcopy(r.p['save_variables']['variables']);r.cmd(cmd+' CONFIRM=1');self.assertEqual(key,r.p['gcode_macro _STATE']['gen_arm']);self.assertEqual(sv,r.p['save_variables']['variables']);self.assertEqual(10,r.timers['_GEN_ARM_CLEAR'])
    r.f['active']=True;self.blocked(r,fr,(cmd+' CONFIRM=1',));r.f['active']=False;r.cmd(cmd+' CONFIRM=1');self.assertEqual('',r.p['gcode_macro _STATE']['gen_arm']);self.assertEqual('PETG',r.p['save_variables']['variables']['material'])
 def test_all_six_paused_native_sd_families_keep_frozen_state(self):
  for case in CASES:
   with self.subTest(tool=case[0]),rig(case)as r:fr=install(r);seed(r);self.blocked(r,fr)
 def test_running_at_real_extrusion_boundary_all_six_finish_after_refusal(self):
  for case in CASES:
   with rig(case,paused=False)as r:
    fr=install(r);seed(r);at={}
    def boundary(n,p):
     if n=='G1'and float(p.get('E',0))>0:at['v']=snapshot(r,fr);return True
     return False
    r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE');after=snapshot(r,fr)
    for k in ('native','saved','moves'):self.assertEqual(at['v'][0][k],after[0][k])
    self.assertEqual('paused',r.stats.state);r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))
 def test_both_initial_heat_gates_and_pre_begin_reactor_yield_all_six(self):
  for case in CASES:
   with tempfile.TemporaryDirectory()as d:
    spec,q,_=artifact(case);path,_=case[2].publish(d,spec,q);r=Rig(d);fr=install(r);seed(r);r.start(path)
    try:
     original=r.reactor.pause;seen=[]
     def first(*a):
      r.reactor.pause=original;self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active']);self.blocked(r,fr);seen.append(True);return original(*a)
     r.reactor.pause=first
     for stage in('bed','hotend'):r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
     r.finish();self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
    finally:
     if r.sd.current_file is not None:r.sd.current_file.close()
 def test_abort_and_cleanup_failure_retry_all_six(self):
  for case in CASES:
   for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
    with rig(case)as r:
     fr=install(r);seed(r);original=fault(r)
     with self.assertRaises(r.g.error):r.cmd('M104 S0')
     self.blocked(r,fr);self.assertFalse(any(results(r).values()));r.g.gcode_handlers[name]=original;r.cmd('CANCEL_PRINT');r.cmd('LOAD_DEFAULT_PRESET N=1');self.assertEqual('PETG',r.p['save_variables']['variables']['material']);self.assertFalse(r.f['active'])
 def test_all16_native_live_pin_masks_survive_profile_preference_loads(self):
  for mask in range(16):
   with idle()as(r,fr):
    pins=pin(r,mask);before=deepcopy(fr.get_status(0))
    for cmd in COMMANDS:r.cmd(cmd);self.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction']);self.assertEqual(before,fr.get_status(0))
 def test_g10_g11_native_state_is_not_reset_by_profile_load(self):
  with idle()as(r,fr):
   r.cmd('G10');r.cmd('LOAD_DEFAULT_PRESET N=1');self.assertTrue(fr.is_retracted);r.cmd('G11');self.assertEqual([-.75,.83],[float(m['E'])for m in r.moves])
 def test_partial_storage_failure_before_after_first_middle_last_no_success_tail(self):
  with idle(old=True)as(r,fr):
   r.cmd('_PROFILE_APPLY SRC=depot FEEDBACK=1');steps=[(p['VARIABLE'],ast.literal_eval(p['VALUE']))for n,p in r.events if n=='SAVE_VARIABLE']
  self.assertGreater(len(steps),150)
  for which in (1,len(steps)//2,len(steps)):
   for after in (False,True):
    with idle()as(r,fr):
     sv=r.p['save_variables']['variables'];expected=deepcopy(sv);expected.update(steps[:which if after else which-1]);before=deepcopy(fr.get_status(0));original=r.g.gcode_handlers['SAVE_VARIABLE'];seen=[]
     def broken(c):
      seen.append(True)
      if len(seen)==which:
       if after:original(c)
       raise r.g.error('injected profile storage failure')
      original(c)
     r.register('SAVE_VARIABLE',broken,extended=True)
     with self.assertRaises(r.g.error):r.cmd('LOAD_DEFAULT_PRESET N=1')
     self.assertEqual(expected,sv);self.assertEqual(before,fr.get_status(0));self.assertFalse(any(n=='RESPOND'and ('[OK]'in p.get('MSG','')or 'LOADED'in p.get('MSG',''))for n,p in r.events))
 def test_optional_native_module_absence_does_not_block_preference_only_apply(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);seed(r);r.register('_SOUND_LIB',lambda c:None,extended=True);r.register('G4',lambda c:r.device('G4',c));r.p.pop('firmware_retraction',None)
   r.cmd('LOAD_DEFAULT_PRESET N=1');self.assertNotIn('firmware_retraction',r.p);self.assertEqual('PETG',r.p['save_variables']['variables']['material'])

if __name__=='__main__':unittest.main(verbosity=2)
