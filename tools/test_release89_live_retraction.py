#!/usr/bin/env python3
"""Live four-field retraction with original Klipper native handlers; no hardware.

The saved-profile/normal-file priority contract is separate: this setter changes
current native state and RAM only. Device/transport and normal print states are
recordings/doubles, not physical extrusion or full normal-reader acceptance.
"""
import configparser
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from test_release88_unretract_extra import Rig,install,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode

ROOT=Path(__file__).resolve().parents[1]
FIELDS={'LENGTH':('retract_length',1.2),'SPEED':('retract_speed',25.),
        'UNRETRACT_SPEED':('unretract_speed',28.),'EXTRA':('unretract_extra_length',.05)}
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'


def historical(r):
    p=ROOT/'testfixtures/live_retraction_26_86.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='debaea3c6dc1d0ed10849d852998dba73a15c8230fd4775d94e4aecf35f8c388'
    c=configparser.RawConfigParser(interpolation=None);c.read(p)
    r.cfg.set('gcode_macro SET_LIVE_RETRACTION','gcode',c.get('gcode_macro SET_LIVE_RETRACTION','gcode'))


class LiveRetraction(unittest.TestCase):
    def mirrors(self,r,fr):
        for key,native in [('ret_len','retract_length'),('ret_spd','retract_speed'),('ret_unret','unretract_speed'),('ret_unretx','unretract_extra_length')]:
            self.assertEqual(getattr(fr,native),r.p['gcode_macro _STATE'][key],key)

    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events)
        r.cmd('SET_LIVE_RETRACTION LENGTH=1.2 SPEED=25 UNRETRACT_SPEED=28 EXTRA=0.05')
        self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events[start:])

    def reject(self,r,fr,par):
        before=status(r,fr);start=len(r.events);r.cmd('SET_LIVE_RETRACTION '+par)
        self.assertEqual(before,status(r,fr));self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events[start:]))
        self.assertTrue(any(n=='RESPOND'and 'ungueltig' in p['MSG']for n,p in r.events[start:]))

    def test_each_single_field_in_normal_idle_printing_paused_preserves_omitted_native_values(self):
        for mode in ('idle','printing','paused'):
            for key,(native,value)in FIELDS.items():
                with self.subTest(mode=mode,key=key),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);r.stats.state=mode;r.stats.filename='Flow/user.gcode';r.p['gcode_macro _STATE']['mode']=mode
                    before=fr.get_status(0);saved=deepcopy(r.p['save_variables']);r.cmd('SET_LIVE_RETRACTION '+key+'='+str(value))
                    expected=dict(before,**{native:value});self.assertEqual(expected,fr.get_status(0));self.mirrors(r,fr)
                    calls=[p for n,p in r.events if n=='SET_RETRACTION_BASE'];self.assertEqual([{native.upper():str(value)}],calls)
                    self.assertEqual(saved,r.p['save_variables'])

    def test_all_fields_native_before_ram_and_no_automatic_saved_profile_write(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);saved=deepcopy(r.p['save_variables'])
            r.cmd('SET_LIVE_RETRACTION LENGTH=1.2 SPEED=25 UNRETRACT_SPEED=28 EXTRA=0.05')
            self.mirrors(r,fr);self.assertEqual(saved,r.p['save_variables']);self.assertTrue(r.p['gcode_macro _STATE']['live_retract_on'])
            self.assertEqual('SET_RETRACTION_BASE',r.events[0][0])
            self.assertFalse(any(n=='SAVE_VARIABLE'for n,p in r.events))
            self.assertTrue(any(n=='RESPOND'and 'LIVE priority per supplied key' in p['MSG']for n,p in r.events))

    def test_actual_native_g10_g11_emit_selected_lengths_feeds_and_restore_gcode_state(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);r.cmd('SET_LIVE_RETRACTION LENGTH=1.2 SPEED=25 UNRETRACT_SPEED=28 EXTRA=0.05')
            before=deepcopy(r.p['gcode_move']);r.cmd('G10\nG11')
            self.assertEqual([-1.2,1.25],[float(m['E'])for m in r.moves]);self.assertEqual([1500,1680],[int(m['F'])for m in r.moves])
            self.assertEqual(before,r.p['gcode_move']);self.assertFalse(fr.is_retracted)

    def test_text_nan_inf_unknown_keys_and_mixed_invalid_fields_reject_atomically(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for key in FIELDS:
                for value in ('bad','nan','inf','-inf'):
                    with self.subTest(key=key,value=value):self.reject(r,fr,key+'='+value)
            for par in ('TYPO=2','LENGTH=1.2 TYPO=2','LENGTH=1.2 SPEED=nan','SPEED=25 EXTRA=bad'):
                self.reject(r,fr,par)

    def test_native_minima_are_respected_without_new_software_maxima_or_clamping(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for par in ('LENGTH=-0.01','EXTRA=-0.01','SPEED=0','SPEED=0.99','UNRETRACT_SPEED=0.99'):
                self.reject(r,fr,par)
            r.cmd('SET_LIVE_RETRACTION LENGTH=0 SPEED=1 UNRETRACT_SPEED=1 EXTRA=0')
            self.assertEqual(dict(retract_length=0.,retract_speed=1.,unretract_speed=1.,unretract_extra_length=0.),fr.get_status(0));self.mirrors(r,fr)
            # Software API acceptance is not a machine/filament recommendation.
            r.cmd('SET_LIVE_RETRACTION LENGTH=4 SPEED=85 UNRETRACT_SPEED=90 EXTRA=2')
            self.assertEqual(4.,fr.retract_length);self.assertEqual(2.,fr.unretract_extra_length)

    def test_valid_first_field_invalid_later_field_cannot_partially_change_native_state(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for par in ('LENGTH=2 SPEED=0','LENGTH=2 UNRETRACT_SPEED=0','LENGTH=2 EXTRA=-1'):
                self.reject(r,fr,par)

    def test_native_exception_before_acceptance_leaves_ram_and_preferences_unchanged(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);before=status(r,fr)
            def fail(c):raise r.g.error('injected native retraction failure')
            r.register('SET_RETRACTION_BASE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SET_LIVE_RETRACTION LENGTH=1.2')
            self.assertEqual(before,status(r,fr));self.assertEqual([],r.events)

    def test_exception_after_native_effect_is_not_claimed_as_rollback_or_ram_success(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);before=deepcopy(r.p['gcode_macro _STATE']);native=r.g.gcode_handlers['SET_RETRACTION_BASE']
            def fail(c):native(c);raise r.g.error('injected exception after native effect')
            r.register('SET_RETRACTION_BASE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SET_LIVE_RETRACTION LENGTH=1.2')
            self.assertEqual(1.2,fr.retract_length);self.assertEqual(before,r.p['gcode_macro _STATE'])
            start=len(r.events);r.cmd('SET_LIVE_RETRACTION')
            self.assertTrue(any(n=='RESPOND'and 'L1.2' in p['MSG']for n,p in r.events[start:]))
            self.assertEqual(before,r.p['gcode_macro _STATE'])

    def test_missing_firmware_retraction_never_fabricates_defaults_or_changes_ram(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None);before=deepcopy(r.p['gcode_macro _STATE'])
            for par in ('LENGTH=1.2','SPEED=25','UNRETRACT_SPEED=28','EXTRA=0.05',''):
                start=len(r.events);r.cmd('SET_LIVE_RETRACTION '+par);self.assertEqual(before,r.p['gcode_macro _STATE'])
                self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events[start:]))
                self.assertTrue(any(n=='RESPOND'and 'firmware_retraction' in p['MSG']for n,p in r.events[start:]))

    def test_no_parameter_query_preserves_retracted_flag_and_reads_actual_status(self):
        for missing in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);fr.is_retracted=True
                if missing:r.p.pop('gcode_macro _FLOW_SD')
                before=deepcopy(r.p['gcode_macro _STATE']);r.cmd('SET_LIVE_RETRACTION')
                self.assertTrue(fr.is_retracted);self.assertEqual(before,r.p['gcode_macro _STATE'])
                self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))
                self.assertTrue(any(n=='RESPOND'and 'aktuell' in p['MSG']for n,p in r.events))

    def test_missing_or_nonfinite_current_status_is_not_replaced_with_invented_geometry(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for field,value in (('retract_length',None),('retract_speed',float('nan')),('unretract_extra_length',float('inf'))):
                old=getattr(fr,field);setattr(fr,field,value);before=deepcopy(r.p['gcode_macro _STATE']);start=len(r.events)
                r.cmd('SET_LIVE_RETRACTION UNRETRACT_SPEED=28')
                self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events[start:]))
                setattr(fr,field,old)

    def test_finite_inputs_with_overflowing_unretract_sum_are_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);self.reject(r,fr,'LENGTH=1e308 EXTRA=1e308')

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
                r.interrupt(boundary,'SET_LIVE_RETRACTION LENGTH=1.2\nPAUSE')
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
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('SET_LIVE_RETRACTION LENGTH=1.2')
                    self.assertEqual(1.2,fr.retract_length);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('SET_LIVE_RETRACTION LENGTH=nan TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],render_gcode(r.cfg.get('gcode_macro SET_LIVE_RETRACTION','gcode'),r.p))

    def test_all_four_shipped_lcd_inputs_execute_native_single_field_commands(self):
        c=configparser.RawConfigParser(interpolation=None);c.read(ROOT/'menus/lcd_menues.cfg')
        for suffix,key in (('__lret','LENGTH'),('__lretspd','SPEED'),('__lunret','UNRETRACT_SPEED'),('__lunretx','EXTRA')):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);native,value=FIELDS[key]
                section='menu __main __live __lmo __lrm '+suffix
                code=c.get(section,'gcode')
                from test_release43_flow_sd import ENV
                out=ENV.from_string(code).render(printer=r.p,menu=SimpleNamespace(input=value))
                r.cmd(out);self.assertEqual(value,getattr(fr,native));self.mirrors(r,fr)

    def test_historical_invalid_later_value_mutates_native_and_ram_and_text_becomes_zero(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r)
            with self.assertRaises(r.g.error):r.cmd('SET_LIVE_RETRACTION LENGTH=2 SPEED=0')
            self.assertEqual(2,fr.retract_length);self.assertEqual(2,r.p['gcode_macro _STATE']['ret_len']);self.assertEqual(0,r.p['gcode_macro _STATE']['ret_spd'])
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);r.cmd('SET_LIVE_RETRACTION LENGTH=bad')
            self.assertEqual(0,fr.retract_length);self.assertEqual(0,r.p['gcode_macro _STATE']['ret_len'])


if __name__=='__main__':unittest.main(verbosity=2)
