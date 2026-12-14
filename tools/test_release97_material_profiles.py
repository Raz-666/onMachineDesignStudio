#!/usr/bin/env python3
"""Material selection/profile capture cannot bypass a frozen SD calibration.
Real pinned GCode/VirtualSD/PauseResume/retraction; simulated transport/UI.
"""
from copy import deepcopy
import ast,configparser,hashlib,json,lzma,tempfile,unittest
from pathlib import Path
from test_release96_clear_overrides import install as retraction,seed as preferences
from test_release88_unretract_extra import Rig,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Material-Praeferenzen eingefroren - keine Aenderung'
COMMANDS=('SET_MATERIAL MATERIAL=PETG','SET_MATERIAL MATERIAL=ABS APPLY_PRESET=0','SET_MATERIAL MATERIAL=TPU APPLY_PRESET=1','SAVE_MATERIAL_TEMPS','SAVE_MATERIAL_TEMPS MATERIAL=ASA')
NAMES=('SET_MATERIAL','SAVE_MATERIAL_TEMPS')

def fixture():
 p=ROOT/'testfixtures/material_profiles_26_94.cfg.xz';meta=json.loads((ROOT/'docs-notes/verification-26.95/fixture.json').read_text());raw=lzma.decompress(p.read_bytes());assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['compressed_sha256']and hashlib.sha256(raw).hexdigest()==meta['sha256'];c=configparser.RawConfigParser(interpolation=None);c.read_string(raw.decode());return c

def context(r):
 raw=r.cfg.get('gcode_macro _MATERIALS','variable_presets');r.p['gcode_macro _MATERIALS']['presets']=ast.literal_eval('\n'.join(x for x in raw.splitlines()if not x.lstrip().startswith('#')));r.register('G4',lambda c:r.device('G4',c))

def install(r):
 fr=retraction(r);context(r);return fr

def seed(r):
 sv=preferences(r);sv.update(material='PLA',mat_petg_retlen=1.23,mat_petg_retspd=27.,mat_petg_unret=29.,mat_petg_hot1=237.,mat_petg_hot2=232.,mat_petg_pasmooth=.052);return sv

def historical(r):
 c=fixture()
 for name in NAMES:r.cfg.set('gcode_macro '+name,'gcode',c.get('gcode_macro '+name,'gcode'))

def lines(r,name,params):
 return render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),r.p,params)

class MaterialProfiles(unittest.TestCase):
 def blocked(self,r,fr):
  seed(r);before=status(r,fr);start=len(r.events)
  for cmd in COMMANDS:r.cmd(cmd)
  self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*len(COMMANDS),r.events[start:])

 def test_unlocked_render_equal_historical_for_all_materials_modes_and_apply_forms(self):
  with tempfile.TemporaryDirectory()as a,tempfile.TemporaryDirectory()as b:
   r=Rig(a);old=Rig(b);install(r);install(old);seed(r);seed(old);historical(old)
   for mode in ('idle','printing','paused'):
    for mat in ('PLA','PETG','ABS','ASA','TPU','unknown',''):
     for apply in ({},{'APPLY_PRESET':'0'},{'APPLY_PRESET':'1'},{'APPLY_PRESET':'bad'},{'APPLY_PRESET':'2','FORCE':'1'}):
      for x in (r,old):x.p['gcode_macro _STATE']['mode']=mode
      for name in NAMES:
       params=dict(MATERIAL=mat,**apply);self.assertEqual(lines(old,name,params),lines(r,name,params))

 def test_unlocked_real_dispatch_save_order_sync_and_native_state_equal_historical(self):
  for mode in ('idle','printing','paused'):
   for cmd in COMMANDS:
    with self.subTest(mode=mode,cmd=cmd),tempfile.TemporaryDirectory()as a,tempfile.TemporaryDirectory()as b:
     r=Rig(a);o=Rig(b);fr=install(r);fo=install(o);seed(r);seed(o);historical(o)
     for x in (r,o):x.p['gcode_macro _STATE']['mode']=mode;x.stats.state=mode;x.stats.filename='ordinary.gcode'
     before=fr.get_status(0);r.cmd(cmd);o.cmd(cmd);self.assertEqual(o.events,r.events);self.assertEqual(status(o,fo),status(r,fr));self.assertEqual(before,fr.get_status(0));self.assertEqual('NOTIFY',r.events[-1][0])

 def test_native_g10_g11_latch_preserved_and_optional_module_not_invented(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);seed(r);r.cmd('G10')
   for cmd in COMMANDS:r.cmd(cmd);self.assertTrue(fr.is_retracted)
   r.cmd('G11');self.assertEqual([-.75,.83],[float(m['E'])for m in r.moves]);self.assertEqual([2100,2400],[int(m['F'])for m in r.moves])
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);context(r);seed(r);r.p.pop('firmware_retraction',None)
   for cmd in COMMANDS:r.cmd(cmd);self.assertNotIn('firmware_retraction',r.p)

 def test_storage_failures_first_middle_last_before_after_are_partial_not_transactions(self):
  for cmd,count in (('SET_MATERIAL MATERIAL=PETG',23),('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0',1),('SAVE_MATERIAL_TEMPS MATERIAL=PETG',11)):
   for which in sorted({1,(count+1)//2,count}):
    for after in (False,True):
     with self.subTest(cmd=cmd,which=which,after=after),tempfile.TemporaryDirectory()as d:
      r=Rig(d);fr=install(r);sv=seed(r);name=cmd.split()[0];params=dict(x.split('=',1)for x in cmd.split()[1:]);saves=[x for x in lines(r,name,params)if x.startswith('SAVE_VARIABLE ')];self.assertEqual(count,len(saves));expected=dict(sv)
      for line in saves[:which if after else which-1]:
       args=dict(x.split('=',1)for x in line.split()[1:]);expected[args['VARIABLE']]=ast.literal_eval(args['VALUE'].strip("'"))
      state=deepcopy(r.p['gcode_macro _STATE']);native=r.g.gcode_handlers['SAVE_VARIABLE'];seen=[]
      def fail(c):
       seen.append(True)
       if len(seen)==which:
        if after:native(c)
        raise r.g.error('injected material storage failure')
       native(c)
      r.register('SAVE_VARIABLE',fail,extended=True)
      with self.assertRaises(r.g.error):r.cmd(cmd)
      self.assertEqual(expected,sv);self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertEqual(.75,fr.retract_length);self.assertFalse(any(n in ('NOTIFY','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events))

 def test_historical_source_reproduces_both_writer_bypasses_during_active_sd(self):
  for cmd in ('SET_MATERIAL MATERIAL=PETG','SAVE_MATERIAL_TEMPS MATERIAL=PETG'):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);seed(r);historical(r);r.f['active']=True;before=status(r,fr);r.cmd(cmd);self.assertNotEqual(before['saved'],status(r,fr)['saved']);self.assertEqual('NOTIFY',r.events[-1][0]);self.assertEqual(before['native'],status(r,fr)['native'])

 def test_reserved_printing_and_paused_prefixes_lock_both_writers_without_false_user_file_lock(self):
  for family in ('Flow','Smooth','PA','Retract','Temp','Iron'):
   for mode in ('printing','paused'):
    with tempfile.TemporaryDirectory()as d:
     r=Rig(d);fr=install(r);r.stats.state=mode;r.stats.filename=family+'/'+family+'-V1.gcode';r.f['active']=False;self.blocked(r,fr)
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);install(r);seed(r);r.stats.state='paused';r.stats.filename='Flow/user.gcode';r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0');self.assertEqual('PETG',r.p['save_variables']['variables']['material'])

 def test_isolated_latches_precede_missing_database_saved_state_and_parameters(self):
  for flag in ('active','abort_pending','cleanup_pending'):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);r.f[flag]=True
    for key in ('gcode_macro _STATE','gcode_macro _MATERIALS','save_variables'):r.p.pop(key)
    for name in NAMES:
     r.cmd(name+' MATERIAL=BAD FORCE=1 APPLY_PRESET=0');self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Kein Material'],render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),r.p))
    self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*2,r.events);self.assertEqual(.75,fr.retract_length)

 def test_unknown_material_unlocked_keeps_historical_no_save_error(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);seed(r);before=status(r,fr);r.cmd('SET_MATERIAL MATERIAL=not_a_material');self.assertEqual(before,status(r,fr));self.assertEqual('error',r.events[-1][1]['LEVEL']);self.assertFalse(any(n=='SAVE_VARIABLE'for n,p in r.events))

 def test_explicit_preset_capture_does_not_select_material_and_saved_values_win_on_reload(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);sv=seed(r);sv['ov_pa_smooth']=.04;r.cmd('SAVE_MATERIAL_TEMPS MATERIAL=PETG');self.assertEqual('PLA',sv['material']);self.assertEqual(42.,sv['mat_petg_retlen']);sv['ov_retract_len']=9.;r.cmd('SET_MATERIAL MATERIAL=petg');self.assertEqual('PETG',sv['material']);self.assertEqual(42.,sv['ov_retract_len']);self.assertEqual(.75,fr.retract_length)

 def test_all_six_paused_reject_without_native_ram_preference_or_move_changes(self):
     for case in CASES:
         with self.subTest(tool=case[0]),rig(case)as r:fr=install(r);self.blocked(r,fr)

 def test_running_native_sd_boundary_leaves_frozen_and_current_retraction_unchanged(self):
     for case in CASES:
         with self.subTest(tool=case[0]),rig(case,paused=False)as r:
             fr=install(r);at={}
             def boundary(n,p):
                 if n=='G1'and float(p.get('E',0))>0:at['v']=status(r,fr);return True
                 return False
             r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE')
             self.assertEqual('paused',r.stats.state)
             for k in ('native','saved','moves'):self.assertEqual(at['v'][k],status(r,fr)[k])
             r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))

 def test_both_initial_heat_gates_keep_every_live_field_locked_for_six_tools(self):
     for case in CASES:
         with tempfile.TemporaryDirectory()as d:
             s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(p)
             try:
                 for stage in ('bed','hotend'):
                     r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
                 r.finish();self.assertEqual('complete',r.stats.state)
             finally:
                 if r.sd.current_file is not None:r.sd.current_file.close()

 def test_native_pre_begin_first_reactor_yield_locks_all_six_file_families(self):
     for case in CASES:
         with tempfile.TemporaryDirectory()as d:
             s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(p)
             try:
                 native=r.reactor.pause;seen=[];errors=[]
                 def first(*a):
                     r.reactor.pause=native
                     try:
                         self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active']);self.blocked(r,fr);seen.append(True)
                     except BaseException as e:errors.append(e)
                     return native(*a)
                 r.reactor.pause=first;r.finish()
                 if errors:raise errors[0]
                 self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
             finally:
                 if r.sd.current_file is not None:r.sd.current_file.close()

 def test_cancel_cleanup_faults_cannot_change_live_values_until_successful_retry(self):
     for case in CASES:
         for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
             with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                 fr=install(r);native=fault(r)
                 with self.assertRaises(r.g.error):r.cmd('M104 S0')
                 self.blocked(r,fr);self.assertFalse(any(results(r).values()))
                 r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('SET_MATERIAL MATERIAL=PETG')
                 self.assertEqual(.75,fr.retract_length);self.assertTrue(r.p['save_variables']['variables']['ov_retract_len_on']);self.assertEqual(1.23,r.p['save_variables']['variables']['ov_retract_len']);self.assertFalse(r.f['active'])


if __name__=='__main__':unittest.main(verbosity=2)
