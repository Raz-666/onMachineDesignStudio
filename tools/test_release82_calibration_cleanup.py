#!/usr/bin/env python3
"""Transactional SD cleanup with pinned dispatch/readers and simulated devices.

A software restore exception must not release the calibration locks. No hardware
certificate: native handlers and device status are simulated exactly as in .79.
"""
from pathlib import Path
import configparser
import hashlib
import unittest
from copy import deepcopy
from test_release80_calibration_heat import CASES,rig,results
from test_release81_calibration_stop import break_cancel

FAILPOINTS=('_PRINT_CLEANUP','M99106','RESTORE_GCODE_STATE',
            'SET_PRESSURE_ADVANCE_BASE','BASE_SET_VELOCITY_LIMIT','CLEAR_PAUSE')


def break_restore(r,name='RESTORE_GCODE_STATE',after=False,condition=None):
    native=r.g.gcode_handlers[name]
    def fail(c):
        if condition is not None and not condition(c.get_command_parameters()):return native(c)
        if after:native(c)
        r.events.append(('TEST_RESTORE_FAILURE',dict(command=name,active=r.f['active'],
            pending=r.f.get('cleanup_pending',False),stage=r.f['stage'],moves=len(r.moves))))
        raise r.g.error('injected cleanup failure at '+name)
    r.register(name,fail,extended=True)
    return native


class CleanupLatch(unittest.TestCase):
    def pending(self,r):
        self.assertTrue(r.f['active']);self.assertTrue(r.f['cleanup_pending'])
        self.assertFalse(r.f['abort_pending']);self.assertTrue(r.f['user_pause']);self.assertFalse(r.f['auto_wait'])
        self.assertEqual('Wiederherstellung',r.f['stage']);self.assertFalse(any(results(r).values()))
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertEqual(0,r.timers['_FLOW_SD_HEAT_TICK']);self.assertIsNone(r.sd.work_timer)

    def cleaned(self,r,state='cancelled'):
        self.assertFalse(r.f['active']);self.assertFalse(r.f['cleanup_pending']);self.assertFalse(r.f['abort_pending'])
        self.assertEqual('Abgebrochen',r.f['stage']);self.assertEqual(state,r.stats.state)
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertAlmostEqual(r.f['saved']['pa'],r.p['extruder']['pressure_advance'])
        self.assertAlmostEqual(r.f['saved']['smooth'],r.p['extruder']['smooth_time'])
        self.assertAlmostEqual(r.f['saved']['velocity'],r.p['toolhead']['max_velocity'])
        self.assertAlmostEqual(r.f['saved']['accel'],r.p['toolhead']['max_accel'])
        self.assertFalse(any(results(r).values()))

    def test_cancel_cleanup_failures_keep_active_latch_and_allow_complete_retry(self):
        for case in CASES:
            for name in FAILPOINTS:
                with self.subTest(tool=case[0],command=name),rig(case)as r:
                    native=break_restore(r,name);count=len(r.moves);saved=deepcopy(r.f['saved'])
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.pending(r);self.assertEqual('cancelled',r.stats.state)
                    self.assertEqual(saved,r.f['saved']);self.assertEqual(count,len(r.moves))
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT')
                    self.cleaned(r);self.assertEqual(count,len(r.moves))

    def test_partial_device_return_then_exception_can_retry_idempotently(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_restore(r,after=True);count=len(r.moves)
                with self.assertRaises(r.g.error):r.cmd('M140 S0')
                self.pending(r);r.g.gcode_handlers['RESTORE_GCODE_STATE']=native;r.cmd('CANCEL_PRINT')
                self.cleaned(r);self.assertEqual(count,len(r.moves))

    def test_resume_m24_heat_poll_and_live_fields_cannot_unlock_failed_cleanup(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                break_restore(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                count=len(r.moves);events=len(r.events)
                r.cmd('PAUSE\nRESUME\nM24\n_FLOW_SD_CONTINUE\nSET_LIVE_HOTEND_TEMP T=240\nSET_LIVE_BED_TEMP T=75\nM104 S240\nM109 S240\nM140 S75\nM190 S75')
                r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode');self.pending(r)
                self.assertEqual(count,len(r.moves));self.assertFalse(any(n=='CLEAR_PAUSE'for n,p in r.events[events:]))

    def test_guarded_helpers_reject_cleanup_latch_even_with_changed_phase_and_pause(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                break_restore(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                r.stats.note_start();r.f['user_pause']=False # isolated robustness mutation, not reader resume
                for cmd,stage in (('_FLOW_SD_HOME','Homing'),('_FLOW_SD_MESH','Mesh'),('_FLOW_SD_HEAT STAGE=hotend','Druck'),
                                  ('_FLOW_SD_STAGE NAME=Druck','Druck'),('_FLOW_SD_MOVE Z=5 F=300','Druck'),
                                  ('_FLOW_SD_LAYER N=1','Druck'),('_FLOW_SD_FINISH','Druck')):
                    r.f['stage']=stage;count=len(r.moves)
                    with self.assertRaises(r.g.error):r.cmd(cmd)
                    self.assertEqual(count,len(r.moves));self.assertTrue(r.f['cleanup_pending'])
                count=len(r.moves);r.cmd('FLOW_SD_Z DZ=0.01');self.assertEqual(count,len(r.moves))
                if case[0]!='Flow':
                    with self.assertRaises(r.g.error):r.cmd('_'+case[0].upper()+'_SD_FINISH')
                self.assertFalse(any(results(r).values()));self.assertEqual(0,r.p['extruder']['target'])

    def test_failed_success_cleanup_in_real_reader_publishes_no_result_then_cancel_recovers(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                native=break_restore(r);r.finish()
                self.assertEqual('error',r.stats.state);self.pending(r);count=len(r.moves)
                r.g.gcode_handlers['RESTORE_GCODE_STATE']=native;r.cmd('CANCEL_PRINT')
                self.cleaned(r,state='error');self.assertEqual(count,len(r.moves))

    def test_native_temperature_error_with_failed_error_cleanup_remains_locked(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_restore(r);count=len(r.moves)
                r.cmd('SET_HEATER_TEMPERATURE HEATER=extruder TARGET=240\nRESUME');r.finish()
                self.assertEqual('error',r.stats.state);self.pending(r);self.assertEqual(count,len(r.moves))
                r.g.gcode_handlers['RESTORE_GCODE_STATE']=native;r.cmd('CANCEL_PRINT');self.cleaned(r,state='error')

    def test_cancel_failure_during_cleanup_retry_preserves_both_latches(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                restore=break_restore(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                cancel=break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('CANCEL_PRINT')
                self.assertTrue(r.f['abort_pending']);self.assertTrue(r.f['cleanup_pending'])
                r.cmd('RESUME\nM24');self.assertEqual(0,r.p['extruder']['target']);self.assertIsNone(r.sd.work_timer)
                r.g.gcode_handlers['CANCEL_PRINT_BASE']=cancel;r.g.gcode_handlers['RESTORE_GCODE_STATE']=restore
                r.cmd('CANCEL_PRINT');self.cleaned(r)

    def test_cleanup_latch_alone_blocks_live_resume_and_retries_saved_restore(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_restore(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                r.f['active']=False # controlled partial status mutation
                before=deepcopy(r.p['save_variables']['variables']);pa=r.p['extruder']['pressure_advance'];smooth=r.p['extruder']['smooth_time']
                count=len(r.moves)
                r.cmd('PAUSE\nRESUME\nM24\nSET_LIVE_HOTEND_TEMP T=240\nM104 S240\nSET_LIVE_PRESSURE_ADVANCE VALUE=.1\nSET_LIVE_PA_SMOOTH TIME=.1\nSET_PRESSURE_ADVANCE ADVANCE=.1 SMOOTH_TIME=.1')
                self.assertEqual(count,len(r.moves));self.assertEqual(before,r.p['save_variables']['variables']);self.assertEqual(pa,r.p['extruder']['pressure_advance']);self.assertEqual(smooth,r.p['extruder']['smooth_time'])
                self.assertTrue(r.f['cleanup_pending']);self.assertEqual(0,r.p['extruder']['target'])
                r.g.gcode_handlers['RESTORE_GCODE_STATE']=native;r.cmd('CANCEL_PRINT');self.cleaned(r)

    def test_failed_cleanup_cannot_be_relabelled_success_by_direct_retry(self):
        with rig(CASES[0])as r:
            native=break_restore(r)
            with self.assertRaises(r.g.error):r.cmd('M104 S0')
            r.g.gcode_handlers['RESTORE_GCODE_STATE']=native
            with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_CLEANUP RESULT=Fertig')
            self.pending(r)

    def test_complete_streams_release_both_latches_after_all_restore_commands(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                native=r.g.gcode_handlers['CLEAR_PAUSE']
                def observed(c):
                    r.events.append(('CLEAR_PAUSE',{}));return native(c)
                r.register('CLEAR_PAUSE',observed,extended=True)
                r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))
                self.assertFalse(r.f['active']);self.assertFalse(r.f['cleanup_pending']);self.assertFalse(r.f['abort_pending'])
                release=next(i for i,(n,p)in enumerate(r.events)if n=='SET_GCODE_VARIABLE'and p.get('MACRO')=='_FLOW_SD'and p.get('VARIABLE')=='active'and p.get('VALUE')=='False')
                self.assertTrue(any(n=='RESTORE_GCODE_STATE'for n,p in r.events[:release]))
                self.assertTrue(any(n=='CLEAR_PAUSE'for n,p in r.events[:release]))

    def test_completed_cleanup_is_idempotent_and_does_not_repeat_restore(self):
        with rig(CASES[0])as r:
            r.cmd('M104 S0');count=len(r.moves);events=len(r.events)
            r.cmd('_FLOW_SD_CLEANUP RESULT=Abgebrochen');self.cleaned(r)
            self.assertFalse(any(n=='RESTORE_GCODE_STATE'for n,p in r.events[events:]));self.assertEqual(count,len(r.moves))

    def test_mcr_restore_failure_after_velocity_restore_can_retry(self):
        for case in CASES[2:]:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_restore(r,'BASE_SET_VELOCITY_LIMIT',condition=lambda p:'MINIMUM_CRUISE_RATIO'in p)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                self.pending(r);self.assertAlmostEqual(r.f['saved']['velocity'],r.p['toolhead']['max_velocity'])
                r.g.gcode_handlers['BASE_SET_VELOCITY_LIMIT']=native;r.cmd('CANCEL_PRINT');self.cleaned(r)
                self.assertAlmostEqual(r.f['saved']['mcr'],r.p['toolhead']['minimum_cruise_ratio'])

    def test_state_watcher_does_not_retry_or_bypass_failure_latches(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_restore(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                r.g.gcode_handlers['RESTORE_GCODE_STATE']=native # fault gone, still require explicit Cancel
                events=len(r.events);r.render('_STATE_WATCHER',kind='delayed_gcode');self.pending(r)
                self.assertFalse(any(n=='RESTORE_GCODE_STATE'for n,p in r.events[events:]))
                self.assertEqual(1,r.timers['_STATE_WATCHER'])
                break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('CANCEL_PRINT')
                r.f['active']=False;r.render('_STATE_WATCHER',kind='delayed_gcode')
                self.assertTrue(r.f['cleanup_pending']);self.assertTrue(r.f['abort_pending']);self.assertEqual(1,r.timers['_STATE_WATCHER'])

    def test_previous_79_cleanup_mutation_releases_live_heating_before_restore(self):
        old=configparser.RawConfigParser(interpolation=None)
        fixture=Path(__file__).resolve().parents[1]/'testfixtures/calibration_cleanup_26_79.cfg'
        self.assertEqual('49614f20fc5d945e432a9bf815c861ed8e6418b72951daf830de502f91bd5265',hashlib.sha256(fixture.read_bytes()).hexdigest())
        old.read(fixture)
        with rig(CASES[0])as r:
            r.cfg.set('gcode_macro _FLOW_SD_CLEANUP','gcode',old.get('gcode_macro _FLOW_SD_CLEANUP','gcode'))
            break_restore(r)
            with self.assertRaises(r.g.error):r.cmd('M104 S0')
            self.assertFalse(r.f['active']);self.assertFalse(r.f.get('cleanup_pending',False))
            r.cmd('SET_LIVE_HOTEND_TEMP T=240');self.assertGreater(r.p['extruder']['target'],0)


if __name__=='__main__':unittest.main(verbosity=2)
