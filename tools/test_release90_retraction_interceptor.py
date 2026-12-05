#!/usr/bin/env python3
"""Native SET_RETRACTION interception; status/device transport doubles, no hardware."""
import configparser
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest
from test_release88_unretract_extra import Rig,install,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode

ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'
FIELDS={'RETRACT_LENGTH':(1.2,'ov_retract_len'), 'RETRACT_SPEED':(25.,'ov_retract_speed'),
        'UNRETRACT_SPEED':(28.,'ov_unretract_speed'),'UNRETRACT_EXTRA_LENGTH':(.05,None)}


def historical(r):
    p=ROOT/'testfixtures/retraction_interceptor_26_87.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='23f714e0f22176606d2b4d06c67fef33ef4fd52665a4240aae06870236159105'
    c=configparser.RawConfigParser(interpolation=None);c.read(p)
    r.cfg.set('gcode_macro SET_RETRACTION','gcode',c.get('gcode_macro SET_RETRACTION','gcode'))


class RetractionInterceptor(unittest.TestCase):
    def reject(self,r,fr,par):
        before=status(r,fr);start=len(r.events);r.cmd('SET_RETRACTION '+par)
        self.assertEqual(before,status(r,fr))
        self.assertTrue(any(n=='RESPOND'and 'ungueltig'in p['MSG']for n,p in r.events[start:]))
        self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events[start:]))

    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events)
        r.cmd('SET_RETRACTION RETRACT_LENGTH=1.2 RETRACT_SPEED=25 UNRETRACT_SPEED=28 UNRETRACT_EXTRA_LENGTH=0.05')
        self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events[start:])

    def test_extra_actually_reaches_original_native_handler(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05')
            self.assertEqual(.05,fr.unretract_extra_length)
            self.assertEqual([{'UNRETRACT_EXTRA_LENGTH':'0.05'}],[p for n,p in r.events if n=='SET_RETRACTION_BASE'])

    def test_each_field_in_idle_printing_paused_keeps_unsupplied_actual_native_values(self):
        for mode in ('idle','printing','paused'):
            for key,(value,_)in FIELDS.items():
                with self.subTest(mode=mode,key=key),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);r.p['gcode_macro _STATE']['mode']=mode;r.stats.state=mode;r.stats.filename='Flow/user.gcode'
                    sv=r.p['save_variables']['variables']
                    for _,pref in FIELDS.values():
                        if pref:sv[pref+'_on']=False
                    before=fr.get_status(0);r.cmd('SET_RETRACTION '+key+'='+str(value))
                    self.assertEqual(dict(before,**{key.lower():value}),fr.get_status(0))
                    self.assertEqual([{key:str(value)}],[p for n,p in r.events if n=='SET_RETRACTION_BASE'])

    def test_all_eight_override_masks_only_apply_enabled_keys_and_preserve_native_omissions(self):
        for mode in ('idle','printing','paused'):
            for ignore in (False,True):
                for mask in range(8):
                    with self.subTest(mode=mode,ignore=ignore,mask=mask),tempfile.TemporaryDirectory()as d:
                        r=Rig(d);fr=install(r);s=r.p['gcode_macro _STATE'];s['mode']=mode;s['ignore_overrides']=ignore
                        sv=r.p['save_variables']['variables'];expected=dict(fr.get_status(0),unretract_extra_length=.05);calls={'UNRETRACT_EXTRA_LENGTH':'0.05'}
                        for bit,(key,(value,pref))in enumerate(list(FIELDS.items())[:3]):
                            sv[pref+'_on']=bool(mask&(1<<bit));sv[pref]=value
                            if mode!='idle'and not ignore and sv[pref+'_on']:
                                expected[key.lower()]=value;calls[key]=str(value)
                        saved=deepcopy(sv);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05')
                        self.assertEqual(expected,fr.get_status(0));self.assertEqual(saved,sv)
                        self.assertEqual([calls],[p for n,p in r.events if n=='SET_RETRACTION_BASE'])

    def test_file_request_capture_after_native_acceptance_not_effective_override_value(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);s=r.p['gcode_macro _STATE'];s['mode']='printing'
            sv=r.p['save_variables']['variables'];sv.update(ov_retract_len_on=True,ov_retract_len=1.2,ov_retract_speed_on=True,ov_retract_speed=25.)
            r.cmd('SET_RETRACTION RETRACT_LENGTH=0.6 RETRACT_SPEED=33 UNRETRACT_SPEED=28 UNRETRACT_EXTRA_LENGTH=0.05')
            self.assertEqual(1.2,fr.retract_length);self.assertEqual(25.,fr.retract_speed)
            self.assertEqual(.6,s['file_retract_len']);self.assertEqual(33.,s['file_retract_speed'])
            self.assertEqual('SET_RETRACTION_BASE',r.events[0][0])
            for state,key in [('ret_len','retract_length'),('ret_spd','retract_speed'),('ret_unret','unretract_speed'),('ret_unretx','unretract_extra_length')]:self.assertEqual(getattr(fr,key),s[state])
            before=deepcopy(s);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.1')
            self.assertEqual(before['file_retract_len'],s['file_retract_len']);self.assertEqual(before['file_retract_speed'],s['file_retract_speed'])
            self.assertFalse(any(n=='SAVE_VARIABLE'for n,p in r.events))

    def test_invalid_raw_input_cannot_be_hidden_by_an_enabled_valid_override(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);r.p['gcode_macro _STATE']['mode']='printing';sv=r.p['save_variables']['variables']
            sv.update(ov_retract_len_on=True,ov_retract_len=1.2,ov_retract_speed_on=True,ov_retract_speed=25.)
            for key in FIELDS:
                for val in ('bad','nan','inf','-inf','-1'):
                    with self.subTest(key=key,val=val):self.reject(r,fr,key+'='+val)
            for par in ('RETRACT_LENGTH=2 RETRACT_SPEED=0','RETRACT_LENGTH=2 UNRETRACT_SPEED=0.99','RETRACT_LENGTH=2 UNRETRACT_EXTRA_LENGTH=-1','TYPO=1','RETRACT_LENGTH=2 TYPO=1','UNDO_EXTRA_RETRACT_LENGTH=0.05'):
                self.reject(r,fr,par)

    def test_effective_saved_overrides_are_validated_but_disabled_or_ignored_stale_values_are_not_used(self):
        for pref in ('ov_retract_len','ov_retract_speed','ov_unretract_speed'):
            for val in ('bad',float('nan'),float('inf'),-1,None)+((0,.99)if pref!='ov_retract_len'else()):
                with self.subTest(pref=pref,val=val),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);s=r.p['gcode_macro _STATE'];s['mode']='printing';sv=r.p['save_variables']['variables']
                    sv[pref+'_on']=True;sv[pref]=val
                    # NaN cannot be equality-compared; check all writes and native snapshot separately.
                    before=fr.get_status(0);state=deepcopy(s);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05')
                    self.assertEqual(before,fr.get_status(0));self.assertEqual(state,s)
                    self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events))
                    sv[pref+'_on']=False;r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05');self.assertEqual(.05,fr.unretract_extra_length)
                    sv[pref+'_on']=True;s['ignore_overrides']=True;r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.06');self.assertEqual(.06,fr.unretract_extra_length)

    def test_native_minima_and_finite_sum_without_invented_maxima(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);self.reject(r,fr,'RETRACT_LENGTH=1e308 UNRETRACT_EXTRA_LENGTH=1e308')
            r.cmd('SET_RETRACTION RETRACT_LENGTH=0 RETRACT_SPEED=1 UNRETRACT_SPEED=1 UNRETRACT_EXTRA_LENGTH=0')
            self.assertEqual(dict(retract_length=0.,retract_speed=1.,unretract_speed=1.,unretract_extra_length=0.),fr.get_status(0))
            r.cmd('SET_RETRACTION RETRACT_LENGTH=4 RETRACT_SPEED=85 UNRETRACT_SPEED=90 UNRETRACT_EXTRA_LENGTH=2')
            self.assertEqual(4.,fr.retract_length);self.assertEqual(2.,fr.unretract_extra_length)
            r.p['gcode_macro _STATE']['mode']='printing';r.p['save_variables']['variables'].update(ov_retract_len_on=True,ov_retract_len=1e308)
            self.reject(r,fr,'UNRETRACT_EXTRA_LENGTH=1e308')

    def test_query_with_overrides_enabled_does_not_reset_retracted_native_or_ram(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);fr.is_retracted=True;r.p['gcode_macro _STATE']['mode']='printing'
            r.p['save_variables']['variables'].update(ov_retract_len_on=True,ov_retract_len=2.)
            before=status(r,fr);r.cmd('SET_RETRACTION');self.assertEqual(before,status(r,fr))
            self.assertTrue(any(n=='RESPOND'and 'aktuell'in p['MSG']and '0.75'in p['MSG']for n,p in r.events))
            self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_missing_module_and_needed_status_never_fabricate_defaults(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None);before=deepcopy(r.p['gcode_macro _STATE']);r.cmd('SET_RETRACTION RETRACT_LENGTH=1.2')
            self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertTrue(any(n=='RESPOND'and 'firmware_retraction'in p['MSG']for n,p in r.events))
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);fr.retract_speed=None;before=deepcopy(r.p['gcode_macro _STATE']);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05')
            self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_native_exceptions_before_and_after_effect_do_not_capture_file_or_claim_rollback(self):
        for after in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);s=deepcopy(r.p['gcode_macro _STATE']);native=r.g.gcode_handlers['SET_RETRACTION_BASE']
                def fail(c):
                    if after:native(c)
                    raise r.g.error('injected native exception')
                r.register('SET_RETRACTION_BASE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('SET_RETRACTION RETRACT_LENGTH=1.2')
                self.assertEqual(s,r.p['gcode_macro _STATE']);self.assertEqual(1.2 if after else .75,fr.retract_length)
                r.cmd('SET_RETRACTION');self.assertEqual(s,r.p['gcode_macro _STATE'])

    def test_original_g10_g11_emit_requested_lengths_feeds_and_restore_state(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);before=deepcopy(r.p['gcode_move'])
            r.cmd('SET_RETRACTION RETRACT_LENGTH=1.2 RETRACT_SPEED=25 UNRETRACT_SPEED=28 UNRETRACT_EXTRA_LENGTH=0.05\nG10\nG11')
            self.assertEqual([-1.2,1.25],[float(m['E'])for m in r.moves]);self.assertEqual([1500,1680],[int(m['F'])for m in r.moves])
            self.assertEqual(before,r.p['gcode_move']);self.assertFalse(fr.is_retracted)

    def test_historical_extra_is_lost_partial_override_resets_unsupplied_values_and_invalid_file_capture_precedes_error(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05');self.assertEqual(.08,fr.unretract_extra_length)
            r.p['gcode_macro _STATE']['mode']='printing';r.p['save_variables']['variables'].update(ov_retract_len_on=True,ov_retract_len=1.2)
            r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05');self.assertEqual(35.,fr.unretract_speed) # Was 40, no request to change it.
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r)
            with self.assertRaises(r.g.error):r.cmd('SET_RETRACTION RETRACT_LENGTH=2 RETRACT_SPEED=0')
            self.assertEqual(2.,fr.retract_length);self.assertEqual(0.,r.p['gcode_macro _STATE']['file_retract_speed'])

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
                r.interrupt(boundary,'SET_RETRACTION RETRACT_LENGTH=1.2\nPAUSE')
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
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('SET_RETRACTION RETRACT_LENGTH=1.2')
                    self.assertEqual(1.2,fr.retract_length);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('SET_RETRACTION RETRACT_LENGTH=nan TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],render_gcode(r.cfg.get('gcode_macro SET_RETRACTION','gcode'),r.p))


if __name__=='__main__':unittest.main(verbosity=2)
