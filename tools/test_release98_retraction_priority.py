#!/usr/bin/env python3
"""Per-key LIVE retraction precedence through pinned native/SD handlers; no hardware claim."""
from copy import deepcopy
from pathlib import Path
import configparser,hashlib,json,lzma,tempfile,unittest
from test_release88_unretract_extra import Rig,install as native,status
from test_release93_retraction_start import setup
from test_release91_apply_retraction import arm
from test_release97_material_profiles import context
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from restore_evidence_delta import restore
ROOT=Path(__file__).resolve().parents[1]
FIELDS=(('LENGTH','RETRACT_LENGTH',1.7),('SPEED','RETRACT_SPEED',22.),('UNRETRACT_SPEED','UNRETRACT_SPEED',24.),('EXTRA','UNRETRACT_EXTRA_LENGTH',.15))
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'
def install(r):
 fr=native(r);context(r);r.register('_SOUND_LIB',lambda c:None,extended=True);return fr
def pin(r,mask=15):
 words=[a+'='+str(v)for i,(a,n,v)in enumerate(FIELDS)if mask&(1<<i)]
 if words:r.cmd('SET_LIVE_RETRACTION '+' '.join(words))
 return {n:v for i,(a,n,v)in enumerate(FIELDS)if mask&(1<<i)}
def historical(r):
 meta=json.loads((ROOT/'docs-notes/verification-26.96/fixture.json').read_text());raw=lzma.decompress((ROOT/meta['file']).read_bytes());assert hashlib.sha256(raw).hexdigest()==meta['sha256'];c=configparser.RawConfigParser(interpolation=None);c.read_string(raw.decode())
 for name in ('SET_RETRACTION','SET_LIVE_RETRACTION'):r.cfg.set('gcode_macro '+name,'gcode',c.get('gcode_macro '+name,'gcode'))
def assertpins(test,r,pins):test.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction'])
class RetractionPriority(unittest.TestCase):
 def blocked(self,r,fr):
  before=status(r,fr);start=len(r.events)
  for cmd in ('SET_LIVE_RETRACTION LENGTH=1.1','SET_UNRETRACT_EXTRA EXTRA=.1','RELEASE_LIVE_RETRACTION FIELD=ALL'):r.cmd(cmd)
  self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*3,r.events[start:])
 def test_historical_file_overwrites_a_successful_explicit_live_setting(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);historical(r);pin(r,1);r.cmd('SET_RETRACTION RETRACT_LENGTH=2');self.assertEqual(2.,fr.retract_length)
 def test_file_live_saved_priority_all_16_masks_modes_ignore_and_raw_captures(self):
  for mode in ('idle','printing','paused'):
   for ignore in (False,True):
    for mask in range(16):
     with self.subTest(mode=mode,ignore=ignore,mask=mask),tempfile.TemporaryDirectory()as d:
      r=Rig(d);fr=install(r);arm(r,7);p=pin(r,mask);r.p['gcode_macro _STATE'].update(mode=mode,ignore_overrides=ignore);r.stats.state=mode;r.stats.filename='normal.gcode';r.cmd('SET_RETRACTION RETRACT_LENGTH=2 RETRACT_SPEED=45 UNRETRACT_SPEED=50 UNRETRACT_EXTRA_LENGTH=.2');expected=dict(RETRACT_LENGTH=2.,RETRACT_SPEED=45.,UNRETRACT_SPEED=50.,UNRETRACT_EXTRA_LENGTH=.2)
      if mode!='idle'and not ignore:expected.update(RETRACT_LENGTH=1.2,RETRACT_SPEED=25.,UNRETRACT_SPEED=28.)
      expected.update(p);self.assertEqual({k.lower():v for k,v in expected.items()},fr.get_status(0));assertpins(self,r,p);self.assertEqual((2.,45.),(r.p['gcode_macro _STATE']['file_retract_len'],r.p['gcode_macro _STATE']['file_retract_speed']))
 def test_omitted_file_fields_and_read_only_query_do_not_lose_pins_or_reset_latch(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);p=pin(r,9);r.cmd('SET_RETRACTION RETRACT_SPEED=33');self.assertEqual((1.7,33.,.15),(fr.retract_length,fr.retract_speed,fr.unretract_extra_length));r.cmd('G10');before=status(r,fr);r.cmd('SET_RETRACTION');r.cmd('SET_LIVE_RETRACTION');self.assertEqual(before,status(r,fr));assertpins(self,r,p)
 def test_incremental_live_changes_only_pin_supplied_keys_including_zero(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);p=pin(r,2);r.cmd('SET_LIVE_RETRACTION LENGTH=0 EXTRA=0');p.update(RETRACT_LENGTH=0.,UNRETRACT_EXTRA_LENGTH=0.);assertpins(self,r,p);self.assertEqual((0.,22.,40.,0.),tuple(fr.get_status(0)[n.lower()]for a,n,v in FIELDS))
 def test_apply_saved_all_8_masks_respects_pins_and_all_off_remains_true_noop(self):
  for mask in range(8):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);p=pin(r);arm(r,mask);r.cmd('G10');start=len(r.events);r.cmd('_APPLY_OV_RETRACT');self.assertEqual((1.7,22.,24.,.15),tuple(fr.get_status(0)[n.lower()]for a,n,v in FIELDS));assertpins(self,r,p)
    if mask==0:self.assertTrue(fr.is_retracted);self.assertEqual([],r.events[start:])
 def test_generic_preference_edit_saves_requested_value_not_the_overriding_live_value(self):
  for name,nativekey in (('retract_len','RETRACT_LENGTH'),('retract_speed','RETRACT_SPEED'),('unretract_speed','UNRETRACT_SPEED')):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);p=pin(r);arm(r,7);r.cmd('SET_OVERRIDE_VALUE NAME='+name+' VALUE=12');self.assertEqual(12.,r.p['save_variables']['variables']['ov_'+name]);self.assertEqual(p[nativekey],fr.get_status(0)[nativekey.lower()]);assertpins(self,r,p)
 def test_drive_profiles_save_their_defaults_but_never_overwrite_any_live_key(self):
  for mask in range(16):
   for typ,length,speed in (('DIRECT',.6,40.),('BOWDEN',4.5,30.)):
    with tempfile.TemporaryDirectory()as d:
     r=Rig(d);fr=install(r);p=pin(r,mask);r.cmd('SET_EXTRUDER_DRIVE TYPE='+typ);e=dict(RETRACT_LENGTH=length,RETRACT_SPEED=speed,UNRETRACT_SPEED=speed,UNRETRACT_EXTRA_LENGTH=.08);e.update(p);self.assertEqual({k.lower():v for k,v in e.items()},fr.get_status(0));assertpins(self,r,p);self.assertEqual(length,r.p['save_variables']['variables']['ov_retract_len'])
 def test_start_apply_matrix_check_only_and_extra_priority(self):
  for mask in range(16):
   for apply in (0,1):
    with tempfile.TemporaryDirectory()as d:
     r=Rig(d);fr=setup(r);p=pin(r,mask);before=status(r,fr);r.cmd('_START_RETRACTION APPLY='+str(apply)+' CHECK=1');self.assertEqual(before,status(r,fr));r.cmd('_START_RETRACTION APPLY='+str(apply));e=dict(RETRACT_LENGTH=1.2 if apply else .9,RETRACT_SPEED=25. if apply else 31.,UNRETRACT_SPEED=28. if apply else 47.,UNRETRACT_EXTRA_LENGTH=.08);e.update(p);self.assertEqual({k.lower():v for k,v in e.items()},fr.get_status(0));assertpins(self,r,p)
 def test_real_start_clears_pins_and_then_applies_selected_start_values(self):
  # c6e6fac intentionally scopes live edits to the job; PRINT_START calls
  # _LIVE_RESET. Release within a job still leaves native values unchanged.
  for decision in ('as_sliced','with_overrides','as_legacy'):
   with self.subTest(decision=decision),tempfile.TemporaryDirectory() as d:
    r=Rig(d);fr=setup(r);pin(r);before=fr.get_status(0)
    r.cmd('PRINT_START');assertpins(self,r,{})
    self.assertFalse(r.p['gcode_macro _STATE']['live_retract_on'])
    self.assertEqual(before,fr.get_status(0))
    r.p['save_variables']['variables']['start_decision']=decision
    r.render('_START_CONFIRM_WAITER',kind='delayed_gcode');assertpins(self,r,{})
    self.assertEqual((.9,31.,47.,.15) if decision=='as_sliced' else (1.2,25.,28.,.15),tuple(fr.get_status(0)[n.lower()] for a,n,v in FIELDS))
    r.cmd('_LIVE_RESET');assertpins(self,r,{})
 def test_release_single_all_invalid_and_g10_latch_without_native_or_storage_writes(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);p=pin(r);r.cmd('G10');before=fr.get_status(0);start=len(r.events);r.cmd('RELEASE_LIVE_RETRACTION FIELD=LENGTH');p.pop('RETRACT_LENGTH');assertpins(self,r,p);self.assertTrue(fr.is_retracted);self.assertEqual(before,fr.get_status(0));self.assertFalse(any(n in ('SET_RETRACTION_BASE','SAVE_VARIABLE')for n,x in r.events[start:]));r.cmd('SET_RETRACTION RETRACT_LENGTH=2');self.assertEqual(2.,fr.retract_length)
   for cmd in ('RELEASE_LIVE_RETRACTION','RELEASE_LIVE_RETRACTION FIELD=bad','RELEASE_LIVE_RETRACTION FIELD=ALL FORCE=1'):
    state=status(r,fr);r.cmd(cmd);self.assertEqual(state,status(r,fr))
   r.cmd('RELEASE_LIVE_RETRACTION FIELD=ALL');assertpins(self,r,{});self.assertFalse(r.p['gcode_macro _STATE']['live_retract_on'])
  doc=json.loads((ROOT/'web/menu_structure.json').read_text());nodes={}
  def walk(node):
   nodes[node['id']]=node
   for child in node.get('children',[]):walk(child)
  walk(doc['tree'])
  parent='__main __live __lmo __lrm __priority'
  cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
  for child,field,key in (('__free_len','LENGTH','RETRACT_LENGTH'),('__free_spd','SPEED','RETRACT_SPEED'),('__free_unret','UNRETRACT_SPEED','UNRETRACT_SPEED'),('__free_extra','EXTRA','UNRETRACT_EXTRA_LENGTH'),('__free_all','ALL',None)):
   with self.subTest(field=field),tempfile.TemporaryDirectory() as d:
    r=Rig(d);fr=install(r);p=pin(r);ident=parent+' '+child
    cmd=cfg.get('menu '+ident,'gcode').strip();self.assertEqual(cmd,'\n'.join(nodes[ident]['gcode']).strip())
    saved=deepcopy(r.p['save_variables']);before=fr.get_status(0);start=len(r.events)
    r.cmd(cmd)
    if key:p.pop(key)
    else:p.clear()
    assertpins(self,r,p);self.assertEqual(bool(p),r.p['gcode_macro _STATE']['live_retract_on'])
    self.assertEqual(before,fr.get_status(0));self.assertEqual(saved,r.p['save_variables'])
    self.assertFalse(any(n in ('SET_RETRACTION_BASE','SAVE_VARIABLE') for n,_ in r.events[start:]))
    if key:
     r.cmd('SET_RETRACTION '+key+'='+str(dict(RETRACT_LENGTH=2,RETRACT_SPEED=35,UNRETRACT_SPEED=37,UNRETRACT_EXTRA_LENGTH=.3)[key]))
     self.assertNotEqual(before[key.lower()],fr.get_status(0)[key.lower()])
 def test_native_failure_before_after_has_no_new_pins_mirrors_or_success(self):
  for after in (False,True):
   for cmd in ('SET_LIVE_RETRACTION LENGTH=1.1','SET_UNRETRACT_EXTRA EXTRA=.1'):
    with tempfile.TemporaryDirectory()as d:
     r=Rig(d);fr=install(r);p=pin(r,2);before=deepcopy(r.p['gcode_macro _STATE']);start=len(r.events);old=r.g.gcode_handlers['SET_RETRACTION_BASE']
     def fail(c):
      if after:old(c)
      raise r.g.error('native acceptance failure')
     r.register('SET_RETRACTION_BASE',fail,extended=True)
     with self.assertRaises(r.g.error):r.cmd(cmd)
     self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertFalse(any(n in ('SET_GCODE_VARIABLE','SAVE_VARIABLE','RESPOND')for n,x in r.events[start:]));assertpins(self,r,p)
 def test_extra_compatibility_edit_pins_after_acceptance_even_when_later_save_fails(self):
  for after in (False,True):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);p=pin(r,1);old=r.g.gcode_handlers['SAVE_VARIABLE']
    def fail(c):
     if after:old(c)
     raise r.g.error('storage failure')
    r.register('SAVE_VARIABLE',fail,extended=True)
    with self.assertRaises(r.g.error):r.cmd('SET_UNRETRACT_EXTRA EXTRA=.1')
    p['UNRETRACT_EXTRA_LENGTH']=.1;assertpins(self,r,p);r.cmd('SET_RETRACTION RETRACT_LENGTH=2 UNRETRACT_EXTRA_LENGTH=.2');self.assertEqual((1.7,.1),(fr.retract_length,fr.unretract_extra_length))
 def test_corrupt_live_maps_fail_closed_and_explicit_all_release_repairs_them(self):
  for value in (None,3,{'TYPO':1},{'RETRACT_LENGTH':-1},{'RETRACT_SPEED':'bad'},{'UNRETRACT_EXTRA_LENGTH':float('inf')},{'RETRACT_LENGTH':1e308,'UNRETRACT_EXTRA_LENGTH':1e308}):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);arm(r,7);r.p['gcode_macro _STATE']['live_retraction']=value
    for cmd in ('SET_RETRACTION RETRACT_SPEED=33','_APPLY_OV_RETRACT','SET_OVERRIDE_VALUE NAME=retract_len VALUE=2','SET_EXTRUDER_DRIVE TYPE=DIRECT','SET_LIVE_RETRACTION SPEED=23'):
     before=fr.get_status(0);start=len(r.events);r.cmd(cmd);self.assertEqual(before,fr.get_status(0));self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,x in r.events[start:]))
    r.cmd('RELEASE_LIVE_RETRACTION FIELD=ALL');assertpins(self,r,{})
 def test_invalid_raw_file_or_enabled_saved_value_is_rejected_even_if_live_would_mask_it(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);pin(r);arm(r,7);r.p['gcode_macro _STATE']['mode']='printing'
   for cmd in ('SET_RETRACTION RETRACT_LENGTH=-1','SET_OVERRIDE_VALUE NAME=retract_speed VALUE=0'):
    before=status(r,fr);r.cmd(cmd);self.assertEqual(before,status(r,fr))
   r.p['save_variables']['variables']['ov_retract_len']=-1;before=status(r,fr);r.cmd('SET_RETRACTION RETRACT_LENGTH=2');self.assertEqual(before,status(r,fr))
 def test_material_clear_and_toggle_are_preferences_not_a_live_priority_release(self):
  with tempfile.TemporaryDirectory()as d:
   r=Rig(d);fr=install(r);p=pin(r);before=fr.get_status(0)
   for cmd in ('SET_MATERIAL MATERIAL=PETG','SAVE_MATERIAL_TEMPS MATERIAL=PLA','CLEAR_OVERRIDES','TOGGLE_OVERRIDE NAME=retract_len'):
    r.cmd(cmd);assertpins(self,r,p);self.assertEqual(before,fr.get_status(0))
 def test_prior_evidence_delta_reconstructs_exact_historical_xz_and_matches_unchanged_ledger(self):

  for version,name in (('94','macro-first.txt.xz'),('94','native-dual-logs.tar.xz'),('93','native-dual-logs.tar.xz'),('92','native-dual-logs.tar.xz'),('91','native-dual-logs.tar.xz')):
   p=ROOT/('docs-notes/verification-26.'+version)/(name+'.delta.xz');blob=restore(p);ledger=(p.parent/'SHA256SUMS').read_text();self.assertIn(hashlib.sha256(blob).hexdigest()+'  '+name,ledger)
 def test_all_six_paused_readers_block_live_edits_extra_and_release(self):
  for case in CASES:
   with self.subTest(tool=case[0]),rig(case)as r:fr=install(r);r.p['gcode_macro _STATE']['live_retraction']={'RETRACT_LENGTH':.75};self.blocked(r,fr)
 def test_running_native_sd_boundary_preserves_pins_and_completes(self):
  for case in CASES:
   with rig(case,paused=False)as r:
    fr=install(r);r.p['gcode_macro _STATE']['live_retraction']={'RETRACT_LENGTH':.75};at={}
    def boundary(n,p):
     if n=='G1'and float(p.get('E',0))>0:at['v']=status(r,fr);return True
     return False
    r.interrupt(boundary,'RELEASE_LIVE_RETRACTION FIELD=ALL\nSET_LIVE_RETRACTION LENGTH=2\nPAUSE');self.assertEqual(at['v']['native'],fr.get_status(0));self.assertEqual(at['v']['state']['live_retraction'],r.p['gcode_macro _STATE']['live_retraction']);r.cmd('RESUME');r.finish();self.assertTrue(all(results(r).values()))
 def test_native_pre_begin_and_missing_context_latches_block_release(self):
  for case in CASES:
   with tempfile.TemporaryDirectory()as d:
    s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(p)
    try:
     native_pause=r.reactor.pause;errors=[];seen=[]
     def first(*a):
      r.reactor.pause=native_pause
      try:self.assertFalse(r.f['active']);self.blocked(r,fr);seen.append(True)
      except BaseException as e:errors.append(e)
      return native_pause(*a)
     r.reactor.pause=first;r.finish()
     if errors:raise errors[0]
     self.assertEqual([True],seen)
    finally:
     if r.sd.current_file is not None:r.sd.current_file.close()
  for case in CASES:
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);r.stats.state='paused';r.stats.filename=case[0]+'/'+case[0]+'-V1.gcode';self.blocked(r,fr)
  for flag in ('active','abort_pending','cleanup_pending'):
   with tempfile.TemporaryDirectory()as d:
    r=Rig(d);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.cmd('RELEASE_LIVE_RETRACTION FIELD=ALL');self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
 def test_both_heat_gates_block_policy_mutations_for_all_six_families(self):
  for case in CASES:
   with tempfile.TemporaryDirectory()as d:
    s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(p)
    try:
     for stage in ('bed','hotend'):r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
     r.finish();self.assertTrue(all(results(r).values()))
    finally:
     if r.sd.current_file is not None:r.sd.current_file.close()
 def test_cleanup_fault_latches_keep_policy_until_successful_retry_then_release(self):
  for case in CASES:
   for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
    with rig(case)as r:
     fr=install(r);r.p['gcode_macro _STATE']['live_retraction']={'RETRACT_LENGTH':.75};old=fault(r)
     with self.assertRaises(r.g.error):r.cmd('M104 S0')
     self.blocked(r,fr);r.g.gcode_handlers[name]=old;r.cmd('CANCEL_PRINT');r.cmd('RELEASE_LIVE_RETRACTION FIELD=ALL');assertpins(self,r,{})
if __name__=='__main__':unittest.main(verbosity=2)
