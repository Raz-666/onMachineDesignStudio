#!/usr/bin/env python3
"""SD-frozen preference writers on pinned Klipper dispatch, devices simulated."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import configparser,hashlib,lzma,tempfile,unittest,re
import test_release105_profile_load as loads
from test_release98_retraction_priority import install,pin
from test_release88_unretract_extra import Rig,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
ROOT=Path(__file__).resolve().parents[1]
NAMES=('SAVE_DEFAULT_PRESET','DELETE_DEFAULT_PRESET','SAVE_DEPOT_PRESET','DELETE_DEPOT_PRESET','SAVE_FILE_PROFILE','FILE_PROFILE_DELETE','_PROFILE_SAVE','_PROFILE_WRITE','_OPT_RESTORE_BASELINE','_OPT_PROMPT_RESOLVE','_OPT_PROMPT_NO','_OPT_PROMPT_YES','_OPT_SAVE_LATER','_OPT_QUEUE_JOB','_PROF_ARM')
COMMANDS=('SAVE_DEFAULT_PRESET','DELETE_DEFAULT_PRESET N=1','SAVE_DEPOT_PRESET','DELETE_DEPOT_PRESET','SAVE_FILE_PROFILE FILE=part.gcode','FILE_PROFILE_DELETE FILE=part.gcode WHICH=all','_PROFILE_SAVE WHICH=depot','_PROFILE_WRITE WHICH=depot','_OPT_RESTORE_BASELINE','_OPT_PROMPT_RESOLVE','_OPT_PROMPT_NO','_OPT_PROMPT_YES','_OPT_SAVE_LATER','_OPT_QUEUE_JOB','_PROF_ARM KEY=psd WHICH=save')
MESSAGE='Kalib SD: Profil-Writer eingefroren - keine Aenderung'

def seed(r):
 # Target macros contain replace(';', '') expressions. The shared SD Rig's
 # unconditional semicolon split corrupts these BEFORE Jinja. Match pinned
 # Klipper configfile.py: strip #, then ConfigParser inline comments only
 # at whitespace boundaries. Dispatch and command handlers remain original.
 if not getattr(r,'writer_render_installed',False):
  from test_release43_flow_sd import ENV
  original=r.render
  def render(name,gcmd=None,kind='gcode_macro'):
   if name not in NAMES:return original(name,gcmd,kind)
   r.sync();body=r.cfg.get(kind+' '+name,'gcode');body='\n'.join(line.split('#',1)[0]for line in body.splitlines())
   cfg=configparser.RawConfigParser(strict=False,inline_comment_prefixes=(';','#'));cfg.read_string('[template]\ngcode:\n'+'\n'.join(' '+line for line in body.splitlines()));body=cfg.get('template','gcode')
   def fail(message):raise r.g.error(message)
   output=ENV.from_string(body).render(printer=deepcopy(r.p),params=gcmd.get_command_parameters()if gcmd else {},rawparams=gcmd.get_raw_command_parameters()if gcmd else '',action_raise_error=fail)
   r.g.run_script_from_command(output)
  r.render=render;r.writer_render_installed=True
 r.register('_GEN_QUEUE_INTAKE',lambda c:r.events.append(('_GEN_QUEUE_INTAKE',dict(c.get_command_parameters()))),extended=True)
 sv=loads.seed(r);d=deepcopy(sv['depot_preset']);sv.update(pending_snap=dict(d,flow=87),opt_snap=deepcopy(d),opt_file='part.gcode');s=r.p['gcode_macro _STATE'];s.update(opt_baseline=deepcopy(d),opt_pending=True,gen_arm='existing');return sv

def historical(r):
 blob=(ROOT/'testfixtures/profile_writers_26_103.cfg.xz').read_bytes();assert hashlib.sha256(blob).hexdigest()=='0f15a5e8e41f59362b3e7469ddf2e40a6f1cf20ff3b552ca18295d1f0222fa38'
 c=configparser.RawConfigParser(interpolation=None);c.read_string(lzma.decompress(blob).decode())
 for n in NAMES:r.cfg.set('gcode_macro '+n,'gcode',c.get('gcode_macro '+n,'gcode'))

@contextmanager
def idle(old=False):
 with loads.idle()as(r,fr):
  seed(r)
  if old:historical(r)
  yield r,fr

def snap(r,fr):return loads.snapshot(r,fr)

# Only the four intentionally added machine fields differ from the historic
# profile writer. Keep the byte/order oracle for every other field and command.
def without_machine_fields(value):
 if isinstance(value,dict):return {k:without_machine_fields(v) for k,v in value.items() if k not in ('machine_velocity','machine_mcr','machine_scv','machine_accel_cap')}
 if isinstance(value,list):return [without_machine_fields(v) for v in value]
 if isinstance(value,tuple):return tuple(without_machine_fields(v) for v in value)
 if isinstance(value,str):return re.sub(r"'machine_(?:velocity|mcr|scv|accel_cap)': [^,}]+,\s*",'',value)
 return value

class ProfileWriters(unittest.TestCase):
 def blocked(self,r,fr,commands=COMMANDS):
  before=snap(r,fr);i=len(r.events)
  for cmd in commands:r.cmd(cmd)
  self.assertEqual(before,snap(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*len(commands),r.events[i:])
 def test_historical_all15_entries_write_or_disarm_pending_state_during_active_sd(self):
  for cmd in COMMANDS:
   with self.subTest(cmd=cmd),idle(old=True)as(r,fr):
    r.f['active']=True;before=snap(r,fr);r.cmd(cmd);self.assertNotEqual(before,snap(r,fr))
 def test_active_abort_cleanup_each_guard_all15_before_any_effect(self):
  for flag in ('active','abort_pending','cleanup_pending'):
   with idle()as(r,fr):r.f[flag]=True;self.blocked(r,fr)
 def test_native_printing_paused_prefixes_before_begin_all_six(self):
  for family in ('Flow','Smooth','PA','Retract','Temp','Iron'):
   for mode in ('printing','paused'):
    with idle()as(r,fr):r.stats.state=mode;r.stats.filename=family+'/'+family+'-V1.gcode';self.blocked(r,fr)
 def test_guard_precedes_missing_saved_state_and_invalid_params(self):
  with idle()as(r,fr):
   r.f['abort_pending']=True
   for k in ('save_variables','gcode_macro _STATE','gcode_macro _MATERIALS'):r.p.pop(k)
   for n in NAMES:
    self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Kein Profil'],render_gcode(r.cfg.get('gcode_macro '+n,'gcode'),r.p,dict(FORCE='1',CONFIRM='1',N='bad',FILE='')));r.cmd(n+' FORCE=1 CONFIRM=1 N=bad')
   self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*15,r.events)
 def test_force_confirm_as_sliced_and_quiet_cannot_bypass(self):
  with idle()as(r,fr):
   r.f['active']=True;r.p['gcode_macro _STATE']['ignore_overrides']=True
   for extra in (' FORCE=1',' CONFIRM=1',' QUIET=1'):
    self.blocked(r,fr,tuple(cmd+extra for cmd in COMMANDS))
 def test_unlocked_plans_equal_original_all_modes_and_parameters(self):
  with idle()as(r,fr),idle(old=True)as(o,fo):
   for state in ('idle','printing','paused','finished'):
    for x in(r,o):x.stats.state=state;x.stats.filename='Flow/user.gcode';x.p['gcode_macro _STATE']['mode']=state
    for n in NAMES:
     if n in ('_OPT_QUEUE_JOB','_OPT_PROMPT_RESOLVE','_OPT_PROMPT_NO'):continue # deliberate queue/restore-order changes tested separately
     for params in ({},{'N':'1','WHICH':'depot','FILE':'part.gcode'},{'N':'2','CONFIRM':'1','FORCE':'1','QUIET':'1'}):
      self.assertEqual(without_machine_fields(render_gcode(o.cfg.get('gcode_macro '+n,'gcode'),o.p,params)),without_machine_fields(render_gcode(r.cfg.get('gcode_macro '+n,'gcode'),r.p,params)))
 def test_unlocked_actual_dispatch_and_save_order_equal_original(self):
  for cmd in COMMANDS:
   if cmd in ('_OPT_PROMPT_YES','_OPT_SAVE_LATER','_OPT_QUEUE_JOB','_OPT_PROMPT_RESOLVE','_OPT_PROMPT_NO'):continue # deliberate queue/restore-order changes tested separately
   with self.subTest(cmd=cmd),idle()as(r,fr),idle(old=True)as(o,fo):
    before=fr.get_status(0);r.cmd(cmd);o.cmd(cmd);self.assertEqual(without_machine_fields(o.events),without_machine_fields(r.events));self.assertEqual(without_machine_fields(snap(o,fo)),without_machine_fields(snap(r,fr)));self.assertEqual(before,fr.get_status(0))
 def test_optimized_queue_dispatches_frozen_source_without_legacy_nonce(self):
  for cmd in ('_OPT_PROMPT_YES','_OPT_SAVE_LATER','_OPT_QUEUE_JOB'):
   with self.subTest(cmd=cmd),idle()as(r,fr):
    before=fr.get_status(0);old_nonce=r.p['save_variables']['variables'].get('opt_nonce')
    r.cmd(cmd)
    intake=[p for n,p in r.events if n=='_GEN_QUEUE_INTAKE']
    self.assertEqual([{'KIND':'optimized','SOURCE':'part.gcode'}],intake)
    self.assertEqual(old_nonce,r.p['save_variables']['variables'].get('opt_nonce'))
    self.assertEqual(before,fr.get_status(0))
 def test_confirm_first_arm_then_guard_preserves_arm_and_after_release_second_saves(self):
  with idle()as(r,fr):
   r.cmd('SAVE_DEPOT_PRESET CONFIRM=1');self.assertEqual('psd',r.p['gcode_macro _STATE']['gen_arm']);self.assertEqual(10,r.timers['_GEN_ARM_CLEAR']);r.f['active']=True;self.blocked(r,fr,('SAVE_DEPOT_PRESET CONFIRM=1',));r.f['active']=False;r.cmd('SAVE_DEPOT_PRESET CONFIRM=1');self.assertEqual('',r.p['gcode_macro _STATE']['gen_arm']);self.assertEqual(0,r.timers['_GEN_ARM_CLEAR'])
 def test_all_six_paused_and_initial_heat_gates_immutable(self):
  for case in CASES:
   with rig(case)as r:fr=install(r);seed(r);self.blocked(r,fr)
   with tempfile.TemporaryDirectory()as d:
    s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);seed(r);r.start(p)
    try:
     for stage in ('bed','hotend'):r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
     r.finish();self.assertEqual('complete',r.stats.state)
    finally:
     if r.sd.current_file is not None:r.sd.current_file.close()
 def test_pre_begin_first_native_reactor_yield_all_six(self):
  for case in CASES:
   with tempfile.TemporaryDirectory()as d:
    s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);seed(r);r.start(p)
    try:
     native=r.reactor.pause;seen=[]
     def first(*args):
      r.reactor.pause=native;self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active']);self.blocked(r,fr);seen.append(True);return native(*args)
     r.reactor.pause=first;r.finish();self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
    finally:
     if r.sd.current_file is not None:r.sd.current_file.close()
 def test_running_extrusion_boundary_all_six_completes_after_refusal(self):
  for case in CASES:
   with rig(case,paused=False)as r:
    fr=install(r);seed(r);at={}
    def boundary(n,p):
     if n=='G1'and float(p.get('E',0))>0:at['v']=snap(r,fr);return True
     return False
    r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE');after=snap(r,fr)
    for k in ('saved','native','moves'):self.assertEqual(at['v'][0][k],after[0][k])
    r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))
 def test_abort_cleanup_failure_and_retry_all_six(self):
  for case in CASES:
   for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
    with rig(case)as r:
     fr=install(r);seed(r);original=fault(r)
     with self.assertRaises(r.g.error):r.cmd('M104 S0')
     self.blocked(r,fr);self.assertFalse(any(results(r).values()));r.g.gcode_handlers[name]=original;r.cmd('CANCEL_PRINT');r.cmd('SAVE_DEPOT_PRESET');self.assertFalse(r.f['active']);self.assertTrue(any(n=='RESPOND'and 'Depot profile saved'in p.get('MSG','')for n,p in r.events))
 def test_all16_live_masks_and_retracted_latch_survive_all_writers(self):
  for mask in range(16):
   with idle()as(r,fr):
    pins=pin(r,mask);r.cmd('G10');before=deepcopy(fr.get_status(0))
    for cmd in COMMANDS:r.cmd(cmd);self.assertEqual(pins,r.p['gcode_macro _STATE']['live_retraction']);self.assertEqual(before,fr.get_status(0));self.assertTrue(fr.is_retracted)
    r.cmd('G11');self.assertFalse(fr.is_retracted)
 def test_baseline_restore_partial_storage_failure_is_not_transaction(self):
  with idle()as(r,fr):
   r.cmd('_OPT_RESTORE_BASELINE');steps=[p for n,p in r.events if n=='SAVE_VARIABLE']
  self.assertGreater(len(steps),150)
  for which in (1,len(steps)//2,len(steps)):
   for after in (False,True):
    with idle()as(r,fr):
     import ast
     expected=deepcopy(r.p['save_variables']['variables']);expected.update((p['VARIABLE'],ast.literal_eval(p['VALUE']))for p in steps[:which if after else which-1]);native=r.g.gcode_handlers['SAVE_VARIABLE'];seen=[]
     def fail(c):
      seen.append(True)
      if len(seen)==which:
       if after:native(c)
       raise r.g.error('injected writer failure')
      native(c)
     r.register('SAVE_VARIABLE',fail,extended=True)
     with self.assertRaises(r.g.error):r.cmd('_OPT_PROMPT_NO')
     self.assertEqual(expected,r.p['save_variables']['variables']);self.assertTrue(r.p['gcode_macro _STATE']['opt_pending']);self.assertFalse(any(n=='RESPOND'and 'restored'in p.get('MSG','')for n,p in r.events))
 def test_nozzle_guidance_is_explicit_not_relabelling_old_archives(self):
  from r2_brick_fit import brick_fit
  fit=brick_fit(.2,.12);self.assertGreater(fit['stud_d'],0)
  with self.assertRaises(ValueError):brick_fit(.2,.2)
  text=(ROOT/'docs-notes/PARTS-NOZZLE-BLOCKS-26.104.md').read_text();self.assertIn('0,2-mm-Duese empfohlen',text);self.assertIn('32607',text);self.assertIn('93061',text);self.assertIn('0,3-mm',text)
  for name in ('MANUAL.md','README.md','tools/make_bricks_pdf.py'):self.assertIn('0.2', (ROOT/name).read_text())

if __name__=='__main__':unittest.main(verbosity=2)
