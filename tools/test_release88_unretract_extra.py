#!/usr/bin/env python3
"""Legacy extra-unretract setter against pinned actual firmware_retraction.

Real Klipper dispatch, SET_RETRACTION and G10/G11 handlers. Status/config/motor
transport is simulated; emitted E words are not physical extrusion evidence.
"""
import configparser
from copy import deepcopy
import hashlib
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from test_release80_calibration_heat import CASES,rig,Rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode

ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'


def install(r):
    path=ROOT/'analyse/klipper-referenz/firmware_retraction.py'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='87d9ad3fe69bf5e563b5e1a68fad6d9346b4e128d3eb08b233347d757e4d4010'
    spec=importlib.util.spec_from_file_location('reference_firmware_retraction',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    # Only construction/config transport is doubled, never the handlers.
    fr=mod.FirmwareRetraction.__new__(mod.FirmwareRetraction)
    fr.gcode=r.g;fr.retract_length=.75;fr.retract_speed=35.;fr.unretract_speed=40.
    fr.unretract_extra_length=.08;fr.unretract_length=.83;fr.is_retracted=False
    sync=r.sync
    def refresh():sync();r.p['firmware_retraction']=fr.get_status(0)
    r.sync=refresh
    def native(c):
        r.events.append(('SET_RETRACTION_BASE',dict(c.get_command_parameters())))
        fr.cmd_SET_RETRACTION(c)
    r.register('SET_RETRACTION_BASE',native,extended=True)
    r.register('G10',fr.cmd_G10);r.register('G11',fr.cmd_G11)
    r.register('G91',lambda c:r.device('G91',c))
    r.sync();return fr


def status(r,fr):
    return deepcopy(dict(native=fr.get_status(0),retracted=fr.is_retracted,
        state=r.p['gcode_macro _STATE'],saved=r.p['save_variables']['variables'],
        frozen=r.f,moves=r.moves,hot=r.p['extruder'],bed=r.p['heater_bed'],motion=r.p['gcode_move']))


def historical(r):
    p=ROOT/'testfixtures/unretract_extra_26_85.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='256f5ea23adc38727d5b5a3eb02f0da4280c3721aceb4d81023d511d38205e2d'
    c=configparser.RawConfigParser(interpolation=None);c.read(p)
    r.cfg.set('gcode_macro SET_UNRETRACT_EXTRA','gcode',c.get('gcode_macro SET_UNRETRACT_EXTRA','gcode'))


class UnretractExtra(unittest.TestCase):
    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events)
        r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.15')
        self.assertEqual(before,status(r,fr))
        self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events[start:])

    def test_valid_extra_actually_reaches_native_handler_before_saved_and_mirrored(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for value in (0,.05,3):
                before=fr.get_status(0);start=len(r.events);r.cmd('SET_UNRETRACT_EXTRA EXTRA='+str(value))
                self.assertEqual(value,fr.unretract_extra_length);self.assertEqual(.75+value,fr.unretract_length)
                self.assertEqual(value,r.p['save_variables']['variables']['ov_unretract_extra'])
                self.assertEqual(value,r.p['gcode_macro _STATE']['ret_unretx'])
                after=fr.get_status(0);before.pop('unretract_extra_length');after.pop('unretract_extra_length');self.assertEqual(before,after)
                events=r.events[start:];self.assertEqual(('SET_RETRACTION_BASE',{'UNRETRACT_EXTRA_LENGTH':str(float(value))}),events[0])
                self.assertLess(next(i for i,(n,p)in enumerate(events)if n=='SET_RETRACTION_BASE'),next(i for i,(n,p)in enumerate(events)if n=='SAVE_VARIABLE'))

    def test_actual_g10_g11_emit_length_plus_extra_and_current_feeds(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for value in (0,.05,3):
                r.cmd('SET_UNRETRACT_EXTRA EXTRA='+str(value));start=len(r.moves);position=deepcopy(r.p['gcode_move'])
                r.cmd('G10\nG11')
                e=[float(m['E'])for m in r.moves[start:]];self.assertEqual([-.75,round(.75+value,5)],e)
                self.assertEqual([2100,2400],[int(m['F'])for m in r.moves[start:]])
                self.assertFalse(fr.is_retracted);self.assertEqual(position,r.p['gcode_move'])

    def test_query_uses_actual_native_status_not_a_stale_saved_preference(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);r.p['save_variables']['variables']['ov_unretract_extra']=2.5
            for cmd in ('SET_UNRETRACT_EXTRA','SET_UNRETRACT_EXTRA EXTRA=-1','SET_UNRETRACT_EXTRA EXTRA=-0.5'):
                before=status(r,fr);start=len(r.events);r.cmd(cmd);self.assertEqual(before,status(r,fr))
                self.assertTrue(any(n=='RESPOND'and '0.08' in p['MSG']and 'aktuell' in p['MSG']for n,p in r.events[start:]))
                self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events[start:]))

    def test_nonfinite_text_unknown_and_out_of_existing_range_are_atomic_rejections(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for par in ('EXTRA=nan','EXTRA=inf','EXTRA=-inf','EXTRA=bad','EXTRA=-1.001','EXTRA=3.001','EXTRA=0.1 TYPO=1','TYPO=1'):
                with self.subTest(par=par):
                    before=status(r,fr);start=len(r.events);r.cmd('SET_UNRETRACT_EXTRA '+par)
                    self.assertEqual(before,status(r,fr));self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events[start:]))
                    self.assertTrue(any(n=='RESPOND'and 'ungueltig' in p['MSG']for n,p in r.events[start:]))

    def test_absent_firmware_retraction_never_saves_or_claims_effective_extra(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None)
            for cmd in ('SET_UNRETRACT_EXTRA EXTRA=0.1','SET_UNRETRACT_EXTRA'):
                saved=deepcopy(r.p['save_variables']);state=deepcopy(r.p['gcode_macro _STATE']);start=len(r.events)
                r.cmd(cmd);self.assertEqual(saved,r.p['save_variables']);self.assertEqual(state,r.p['gcode_macro _STATE'])
                self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events[start:]))
                self.assertTrue(any(n=='RESPOND'and 'firmware_retraction' in p['MSG']for n,p in r.events[start:]))

    def test_native_handler_exception_prevents_success_persistence_and_mirror_writes(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);before=status(r,fr);start=len(r.events)
            def fail(c):raise r.g.error('injected native retraction failure')
            r.register('SET_RETRACTION_BASE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.1')
            self.assertEqual(before,status(r,fr));self.assertEqual([],r.events[start:])

    def test_save_failure_is_not_claimed_as_cross_device_disk_atomicity_and_query_stays_true(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);r.p['save_variables']['variables']['ov_unretract_extra']=2.5
            def fail(c):raise r.g.error('injected preference write failure')
            r.register('SAVE_VARIABLE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.05')
            self.assertEqual(.05,fr.unretract_extra_length)
            self.assertEqual(2.5,r.p['save_variables']['variables']['ov_unretract_extra'])
            start=len(r.events);r.cmd('SET_UNRETRACT_EXTRA')
            self.assertTrue(any(n=='RESPOND'and 'aktuell: 0.05' in p['MSG']for n,p in r.events[start:]))

    def test_historical_wrong_key_is_silently_ignored_while_saved_value_and_success_lie(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.05')
            self.assertEqual(.05,r.p['save_variables']['variables']['ov_unretract_extra'])
            self.assertEqual(.08,fr.unretract_extra_length)
            self.assertTrue(any(n=='RESPOND'and 'ON - every unretract adds 0.05' in p['MSG']for n,p in r.events))
            r.cmd('G10\nG11');self.assertEqual(.83,float(r.moves[-1]['E']))

    def test_all_six_paused_block_before_native_state_persistence_or_moves(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:fr=install(r);self.blocked(r,fr)

    def test_running_reader_keeps_native_config_and_preferences_at_real_move_boundary(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                fr=install(r);at={}
                def boundary(n,p):
                    if n=='G1'and float(p.get('E',0))>0:at['value']=status(r,fr);return True
                    return False
                r.interrupt(boundary,'SET_UNRETRACT_EXTRA EXTRA=0.15\nPAUSE')
                self.assertEqual('paused',r.stats.state)
                for k in ('native','saved','moves'):self.assertEqual(at['value'][k],status(r,fr)[k])
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))

    def test_initial_heat_gates_keep_extra_unchanged_for_all_six(self):
        for case in CASES:
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);path,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(path)
                try:
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_stop_cleanup_fault_latches_reject_until_successful_cancel_retry(self):
        for case in CASES:
            for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
                with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                    fr=install(r);native=fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.blocked(r,fr);self.assertFalse(any(results(r).values()))
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.15')
                    self.assertEqual(.15,fr.unretract_extra_length);self.assertFalse(r.f['active'])

    def test_native_pre_begin_first_reactor_yield_blocks_in_all_six_file_families(self):
        for case in CASES:
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);path,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(path)
                try:
                    native=r.reactor.pause;seen=[];errors=[]
                    def first(*a):
                        r.reactor.pause=native
                        try:
                            self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active'])
                            self.blocked(r,fr);seen.append(True)
                        except BaseException as e:errors.append(e)
                        return native(*a)
                    r.reactor.pause=first;r.finish()
                    if errors:raise errors[0]
                    self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_each_pending_flag_and_missing_old_context_reject_before_parameters(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('SET_UNRETRACT_EXTRA EXTRA=nan UNKNOWN=bad')
                self.assertEqual(.08,fr.unretract_extra_length);self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],
                    render_gcode(r.cfg.get('gcode_macro SET_UNRETRACT_EXTRA','gcode'),r.p,dict(EXTRA='nan')))

    def test_normal_idle_printing_paused_and_missing_optional_sd_status_still_set_actual_extra(self):
        for mode in ('idle','printing','paused'):
            for missing in (False,True):
                with tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);r.stats.state=mode;r.p['gcode_macro _STATE']['mode']=mode
                    r.stats.filename='Flow/user.gcode'
                    if missing:r.p.pop('gcode_macro _FLOW_SD')
                    r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.05');self.assertEqual(.05,fr.unretract_extra_length)
                    self.assertEqual(.05,r.p['save_variables']['variables']['ov_unretract_extra'])


if __name__=='__main__':unittest.main(verbosity=2)
