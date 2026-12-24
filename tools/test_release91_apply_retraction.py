#!/usr/bin/env python3
"""Apply saved retraction with original native handlers/SD reader; no hardware."""
import configparser
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest
from test_release88_unretract_extra import Rig,install as install_native,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode

ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'
FIELDS=(('RETRACT_LENGTH','ov_retract_len',1.2),('RETRACT_SPEED','ov_retract_speed',25.),('UNRETRACT_SPEED','ov_unretract_speed',28.))


def arm(r,mask):
    for bit,(key,pref,value)in enumerate(FIELDS):r.p['save_variables']['variables'].update({pref:value,pref+'_on':bool(mask&(1<<bit))})


def install(r):
    fr=install_native(r);arm(r,1);return fr


def historical(r):
    p=ROOT/'testfixtures/apply_retraction_26_88.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='3b3304bd992898e5fb051d6ebf6f3ba2ffef5526935e4c15a63de609cd745003'
    c=configparser.RawConfigParser(interpolation=None);c.read(p)
    r.cfg.set('gcode_macro _APPLY_OV_RETRACT','gcode',c.get('gcode_macro _APPLY_OV_RETRACT','gcode'))


class ApplyRetraction(unittest.TestCase):
    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events);r.cmd('_APPLY_OV_RETRACT')
        self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events[start:])

    def test_all_eight_masks_in_idle_printing_paused_only_forward_enabled_fields_and_mirror_after_acceptance(self):
        # This explicit internal application retains its existing mode/ignore policy.
        # Whole print-start decision ordering and LIVE priority are NOT accepted here.
        for mode in ('idle','printing','paused'):
            for ignore in (False,True):
                for mask in range(8):
                    with self.subTest(mode=mode,ignore=ignore,mask=mask),tempfile.TemporaryDirectory()as d:
                        r=Rig(d);fr=install(r);arm(r,mask);s=r.p['gcode_macro _STATE'];s.update(mode=mode,ignore_overrides=ignore);r.stats.state=mode;r.stats.filename='Flow/user.gcode'
                        before=fr.get_status(0);saved=deepcopy(r.p['save_variables']);state=deepcopy(s);r.cmd('_APPLY_OV_RETRACT')
                        expected=dict(before);selected={}
                        for bit,(key,pref,value)in enumerate(FIELDS):
                            if mask&(1<<bit):expected[key.lower()]=value;selected[key]=str(value)
                        self.assertEqual(expected,fr.get_status(0));self.assertEqual(saved,r.p['save_variables'])
                        self.assertEqual([selected]if mask else[],[p for n,p in r.events if n=='SET_RETRACTION_BASE'])
                        if mask:
                            self.assertEqual('SET_RETRACTION_BASE',r.events[0][0])
                            for key,field in [('ret_len','retract_length'),('ret_spd','retract_speed'),('ret_unret','unretract_speed'),('ret_unretx','unretract_extra_length')]:self.assertEqual(expected[field],s[key])
                            for key in ('file_retract_len','file_retract_speed','live_retract_on'):self.assertEqual(state[key],s[key])
                        else:self.assertEqual(state,s)

    def test_no_enabled_override_is_a_real_noop_even_if_retracted_or_optional_status_missing(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,0);fr.is_retracted=True
            before=status(r,fr);r.cmd('_APPLY_OV_RETRACT');self.assertEqual(before,status(r,fr));self.assertEqual([],r.events)
        with tempfile.TemporaryDirectory()as d:
            # No native install/refresh wrapper: the module really stays absent.
            r=Rig(d);arm(r,0);r.p.pop('firmware_retraction',None);before=deepcopy(r.p['gcode_macro _STATE'])
            r.cmd('_APPLY_OV_RETRACT');self.assertNotIn('firmware_retraction',r.p)
            self.assertEqual([],r.events);self.assertEqual(before,r.p['gcode_macro _STATE'])

    def test_actual_native_g10_g11_emit_saved_lengths_feeds_and_preserved_extra(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,7);before=deepcopy(r.p['gcode_move']);r.cmd('_APPLY_OV_RETRACT\nG10\nG11')
            self.assertEqual([-1.2,1.28],[float(m['E'])for m in r.moves]);self.assertEqual([1500,1680],[int(m['F'])for m in r.moves])
            self.assertEqual(before,r.p['gcode_move']);self.assertFalse(fr.is_retracted);self.assertEqual(.08,fr.unretract_extra_length)

    def test_invalid_armed_preferences_reject_before_any_native_or_ram_write(self):
        for key,pref,value in FIELDS:
            for invalid in ('bad',None,float('nan'),float('inf'),-1)+((0,.99)if key!='RETRACT_LENGTH'else()):
                with self.subTest(pref=pref,invalid=invalid),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);arm(r,7);r.p['save_variables']['variables'][pref]=invalid
                    before=fr.get_status(0);state=deepcopy(r.p['gcode_macro _STATE']);r.cmd('_APPLY_OV_RETRACT')
                    self.assertEqual(before,fr.get_status(0));self.assertEqual(state,r.p['gcode_macro _STATE'])
                    self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events))
                    self.assertTrue(any(n=='RESPOND'and 'ungueltig'in p['MSG']for n,p in r.events))

    def test_valid_first_preference_and_invalid_later_preference_cannot_partially_change_native_length(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,7);r.p['save_variables']['variables']['ov_unretract_speed']=0
            before=status(r,fr);r.cmd('_APPLY_OV_RETRACT');self.assertEqual(before,status(r,fr));self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_minima_finite_sum_missing_needed_status_and_no_arbitrary_maxima(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,7);sv=r.p['save_variables']['variables']
            sv.update(ov_retract_len=0.,ov_retract_speed=1.,ov_unretract_speed=1.);r.cmd('_APPLY_OV_RETRACT')
            self.assertEqual(dict(retract_length=0.,retract_speed=1.,unretract_speed=1.,unretract_extra_length=.08),fr.get_status(0))
            sv.update(ov_retract_len=4.,ov_retract_speed=85.,ov_unretract_speed=90.);r.cmd('_APPLY_OV_RETRACT');self.assertEqual(4.,fr.retract_length)
            fr.unretract_extra_length=1e308;sv['ov_retract_len']=1e308;before=fr.get_status(0);r.events.clear();r.cmd('_APPLY_OV_RETRACT')
            self.assertEqual(before,fr.get_status(0));self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);fr.retract_speed=None;before=deepcopy(r.p['gcode_macro _STATE']);r.cmd('_APPLY_OV_RETRACT')
            self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_native_exception_before_and_after_effect_leaves_ram_and_preferences_without_claimed_rollback(self):
        for after in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);state=deepcopy(r.p['gcode_macro _STATE']);saved=deepcopy(r.p['save_variables']);native=r.g.gcode_handlers['SET_RETRACTION_BASE']
                def fail(c):
                    if after:native(c)
                    raise r.g.error('injected apply exception')
                r.register('SET_RETRACTION_BASE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('_APPLY_OV_RETRACT')
                self.assertEqual(1.2 if after else .75,fr.retract_length);self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertEqual(saved,r.p['save_variables'])
                start=len(r.events);r.cmd('SET_LIVE_RETRACTION');self.assertTrue(any(n=='RESPOND'and ('L1.2'if after else'L0.75')in p['MSG']for n,p in r.events[start:]))

    def test_missing_firmware_cannot_claim_stored_or_file_fix_success(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);arm(r,1);r.p.pop('firmware_retraction',None);before=deepcopy(r.p['gcode_macro _STATE']);r.cmd('_APPLY_OV_RETRACT')
            self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events))
            self.assertTrue(any(n=='RESPOND'and 'firmware_retraction'in p['MSG']and 'stored'not in p['MSG']and 'file fix'not in p['MSG']for n,p in r.events))

    def test_parameters_are_not_silently_ignored_by_internal_apply(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);before=status(r,fr)
            for params in ('LENGTH=1.2','TYPO=1','EXTRA=nan'):
                r.cmd('_APPLY_OV_RETRACT '+params);self.assertEqual(before,status(r,fr))
            self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_disabled_corrupt_preferences_are_not_used_and_native_extra_is_never_replaced_by_saved_extra(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);sv=r.p['save_variables']['variables'];sv.update(ov_retract_speed='bad',ov_unretract_speed=-1,ov_unretract_extra=2.5)
            r.cmd('_APPLY_OV_RETRACT');self.assertEqual(1.2,fr.retract_length);self.assertEqual(35.,fr.retract_speed);self.assertEqual(40.,fr.unretract_speed);self.assertEqual(.08,fr.unretract_extra_length)

    def test_previous_preference_save_is_not_rolled_back_when_apply_rejects(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);before=fr.get_status(0);state=deepcopy(r.p['gcode_macro _STATE'])
            r.cmd('SAVE_VARIABLE VARIABLE=ov_retract_len VALUE=-1\n_APPLY_OV_RETRACT')
            self.assertEqual(-1,r.p['save_variables']['variables']['ov_retract_len']);self.assertEqual(before,fr.get_status(0));self.assertEqual(state,r.p['gcode_macro _STATE'])

    def test_historical_noop_resets_retracted_and_invalid_later_value_partially_mutates_native(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);arm(r,0);fr.is_retracted=True;r.cmd('_APPLY_OV_RETRACT');self.assertFalse(fr.is_retracted)
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);arm(r,7);r.p['save_variables']['variables']['ov_unretract_speed']=0
            with self.assertRaises(r.g.error):r.cmd('_APPLY_OV_RETRACT')
            self.assertEqual(1.2,fr.retract_length);self.assertEqual(25.,fr.retract_speed)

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
                r.interrupt(boundary,'_APPLY_OV_RETRACT\nPAUSE')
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
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('_APPLY_OV_RETRACT')
                    self.assertEqual(1.2,fr.retract_length);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('_APPLY_OV_RETRACT TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],render_gcode(r.cfg.get('gcode_macro _APPLY_OV_RETRACT','gcode'),r.p))


if __name__=='__main__':unittest.main(verbosity=2)
