#!/usr/bin/env python3
"""Retract preference toggle guards, real pinned Klipper dispatch/native status.
No physical transport; UI click is recorded, never played on the host.
"""
from copy import deepcopy
import configparser,hashlib,json,tempfile,unittest
from pathlib import Path
from test_release88_unretract_extra import Rig,install as native,status
from test_release91_apply_retraction import arm
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
from test_override_flow_regressions import ENV,Obj,KEYS,printer,active_lines,template
ROOT=Path(__file__).resolve().parents[1]
NAMES=('retract_len','retract_speed','unretract_speed')
MESSAGE='Kalib SD: Retract eingefroren - keine Praeferenz-Aenderung'

def install(r):
    fr=native(r)
    r.register('_SOUND_LIB',lambda c:r.events.append(('SOUND',dict(c.get_command_parameters()))),extended=True)
    return fr

def historical(r):
    p=ROOT/'testfixtures/retract_toggle_26_92.cfg';meta=json.loads((ROOT/'docs-notes/verification-26.93/fixture.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256']
    cfg=configparser.RawConfigParser(interpolation=None);cfg.read(p);r.cfg.set('gcode_macro TOGGLE_OVERRIDE','gcode',cfg.get('gcode_macro TOGGLE_OVERRIDE','gcode'))

class RetractToggle(unittest.TestCase):
    def blocked(self,r,fr):
        for mask in (0,7):
            arm(r,mask);before=status(r,fr);start=len(r.events)
            for name in NAMES:r.cmd('TOGGLE_OVERRIDE NAME='+name)
            self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*3,r.events[start:])

    def test_each_key_mask_mode_ignore_changes_one_flag_only_never_native_or_retract_mirrors(self):
        for mode in ('idle','printing','paused'):
            for ignore in (False,True):
                for mask in range(8):
                    for bit,name in enumerate(NAMES):
                        with self.subTest(mode=mode,mask=mask,name=name),tempfile.TemporaryDirectory()as d:
                            r=Rig(d);fr=install(r);arm(r,mask);s=r.p['gcode_macro _STATE'];s.update(mode=mode,ignore_overrides=ignore);r.stats.state=mode;r.stats.filename='ordinary.gcode'
                            before=status(r,fr);r.cmd('TOGGLE_OVERRIDE NAME='+name.upper());after=status(r,fr)
                            expected=deepcopy(before['saved']);expected['ov_'+name+'_on']=not bool(mask&(1<<bit));self.assertEqual(expected,after['saved'])
                            for k in before:
                                if k!='saved':self.assertEqual(before[k],after[k])
                            self.assertEqual([{'VARIABLE':'ov_'+name+'_on','VALUE':str(expected['ov_'+name+'_on'])}],[p for n,p in r.events if n=='SAVE_VARIABLE'])
                            self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events));self.assertEqual(1,sum(n=='SOUND'for n,p in r.events));self.assertTrue(any(n=='RESPOND'and 'Praeferenz'in p['MSG']and 'unveraendert'in p['MSG']for n,p in r.events))

    def test_invalid_parameters_missing_flags_and_corrupt_flag_types_do_not_write(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,0)
            for command in ('TOGGLE_OVERRIDE NAME=retract_len TYPO=1','_TOGGLE_OV_RETRACT','_TOGGLE_OV_RETRACT NAME=flow','_TOGGLE_OV_RETRACT NAME=retract_len VALUE=1'):
                before=status(r,fr);r.cmd(command);self.assertEqual(before,status(r,fr))
            sv=r.p['save_variables']['variables']
            for flag in ('False','True',None,2,-1):
                sv['ov_retract_len_on']=flag;before=status(r,fr);r.cmd('TOGGLE_OVERRIDE NAME=retract_len');self.assertEqual(before,status(r,fr))
            del sv['ov_retract_len_on'];before=status(r,fr);r.cmd('TOGGLE_OVERRIDE NAME=retract_len');self.assertEqual(before,status(r,fr))
            self.assertFalse(any(n in ('SAVE_VARIABLE','SET_RETRACTION_BASE','SOUND','SET_GCODE_VARIABLE')for n,p in r.events))

    def test_enabling_invalid_or_missing_stored_value_is_rejected_without_clamping(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,0);sv=r.p['save_variables']['variables']
            for name in NAMES:
                for value in ('bad','nan','inf','-inf',None,-1)+( (0,.99)if name!='retract_len'else()):
                    sv['ov_'+name]=value;before=status(r,fr);r.cmd('TOGGLE_OVERRIDE NAME='+name);self.assertEqual(before,status(r,fr))
                del sv['ov_'+name];before=status(r,fr);r.cmd('TOGGLE_OVERRIDE NAME='+name);self.assertEqual(before,status(r,fr))
            self.assertFalse(any(n in ('SAVE_VARIABLE','SET_RETRACTION_BASE','SOUND','SET_GCODE_VARIABLE')for n,p in r.events))

    def test_off_can_disarm_corrupt_or_missing_values_without_a_native_module(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None);r.register('_SOUND_LIB',lambda c:None,extended=True);sv=r.p['save_variables']['variables']
            for name in NAMES:
                for val in ('bad',None):
                    sv['ov_'+name+'_on']=True
                    if val is None:sv.pop('ov_'+name,None)
                    else:sv['ov_'+name]=val
                    r.cmd('TOGGLE_OVERRIDE NAME='+name);self.assertIs(sv['ov_'+name+'_on'],False);self.assertEqual(val,sv.get('ov_'+name));self.assertNotIn('firmware_retraction',r.p)

    def test_on_with_valid_stored_preference_without_module_remains_preference_only(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None);r.register('_SOUND_LIB',lambda c:None,extended=True);sv=r.p['save_variables']['variables']
            for name,value in (('retract_len',0),('retract_speed',1),('unretract_speed',120)):
                sv.update({'ov_'+name:value,'ov_'+name+'_on':False});r.cmd('TOGGLE_OVERRIDE NAME='+name);self.assertIs(sv['ov_'+name+'_on'],True);self.assertNotIn('firmware_retraction',r.p)
            self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_native_g10_g11_values_and_retracted_latch_are_not_reset_by_preference_toggle(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,0);r.cmd('G10');self.assertTrue(fr.is_retracted)
            for name in NAMES:r.cmd('TOGGLE_OVERRIDE NAME='+name)
            self.assertTrue(fr.is_retracted);r.cmd('G11');self.assertEqual([-.75,.83],[float(m['E'])for m in r.moves]);self.assertEqual([2100,2400],[int(m['F'])for m in r.moves])

    def test_save_exception_before_or_after_effect_has_no_sync_sound_or_success_no_fake_rollback(self):
        for after in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);arm(r,0);old=r.g.gcode_handlers['SAVE_VARIABLE'];state=deepcopy(r.p['gcode_macro _STATE'])
                def fail(c):
                    if after:old(c)
                    raise r.g.error('injected toggle storage error')
                r.register('SAVE_VARIABLE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('TOGGLE_OVERRIDE NAME=retract_len')
                self.assertIs(r.p['save_variables']['variables']['ov_retract_len_on'],after);self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertEqual(.75,fr.retract_length)
                self.assertFalse(any(n in ('RESPOND','SOUND','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events))

    def test_historical_toggle_arms_invalid_preference_and_writes_during_sd_lock(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);arm(r,0);sv=r.p['save_variables']['variables'];sv['ov_retract_len']=-1;r.cmd('TOGGLE_OVERRIDE NAME=retract_len');self.assertIs(sv['ov_retract_len_on'],True)
            r.f['active']=True;r.cmd('TOGGLE_OVERRIDE NAME=retract_speed');self.assertIs(sv['ov_retract_speed_on'],True);self.assertEqual(.75,fr.retract_length)

    def test_all_non_retract_branches_render_identically_to_previous_source(self):
        old=template('testfixtures/retract_toggle_26_92.cfg','TOGGLE_OVERRIDE');new=template('macros/07_start_confirm.cfg','TOGGLE_OVERRIDE')
        for name in KEYS+('feat_on_wallouter','unknown',''):
            if name in NAMES:continue
            for val in (False,True,None):
                sv=Obj({'ov_'+name+'_on':val})if val is not None else Obj();context=dict(printer=printer(sv),params=Obj(NAME=name),rawparams='NAME='+name)
                self.assertEqual(active_lines(old.render(**context)),active_lines(new.render(**context)))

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
                r.interrupt(boundary,'TOGGLE_OVERRIDE NAME=retract_len\nPAUSE')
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
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');prior=r.p['save_variables']['variables']['ov_retract_len_on'];r.cmd('TOGGLE_OVERRIDE NAME=retract_len')
                    self.assertEqual(.75,fr.retract_length);self.assertIs(r.p['save_variables']['variables']['ov_retract_len_on'],not prior);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('TOGGLE_OVERRIDE NAME=retract_len TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Praeferenz fest'],render_gcode(r.cfg.get('gcode_macro _TOGGLE_OV_RETRACT','gcode'),r.p))


if __name__=='__main__':unittest.main(verbosity=2)
