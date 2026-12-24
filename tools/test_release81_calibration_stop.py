#!/usr/bin/env python3
"""Cancellation failure injection with real pinned SD/dispatch and simulated devices.

A failing native cancel is NOT a confirmed stop. Do not certify hardware safety.
"""
import tempfile
import unittest
from test_release80_calibration_heat import CASES,rig,Rig,artifact,results


def break_cancel(r):
    native=r.g.gcode_handlers['CANCEL_PRINT_BASE'];r.stop_event_index=len(r.events)
    def fail(c):
        r.events.append(('TEST_CANCEL_FAILURE',dict(hot=r.p['extruder']['target'],bed=r.p['heater_bed']['target'],
            pending=r.f['abort_pending'],moves=len(r.moves))))
        raise r.g.error('injected native cancel failure')
    r.register('CANCEL_PRINT_BASE',fail,extended=True)
    return native


def last_cancel(r):return [p for n,p in r.events if n=='TEST_CANCEL_FAILURE'][-1]


class StopLatch(unittest.TestCase):
    def stopped_pending(self,r):
        self.assertTrue(r.f['abort_pending']);self.assertTrue(r.f['user_pause']);self.assertFalse(r.f['auto_wait'])
        self.assertEqual('Stopp angefordert',r.f['stage']);self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertEqual((0,0,True),(last_cancel(r)['hot'],last_cancel(r)['bed'],last_cancel(r)['pending']))
        self.assertFalse(any(results(r).values()));self.assertEqual(0,r.timers['_FLOW_SD_HEAT_TICK'])
        self.assertFalse(any(n=='RESTORE_GCODE_STATE'for n,p in r.events[r.stop_event_index:]))

    def test_all_four_s0_commands_turn_off_before_failed_cancel_for_all_six_tools(self):
        for case in CASES:
            for cmd in ('M104 S0','M109 S0','M140 S0','M190 S0'):
                with self.subTest(tool=case[0],command=cmd),rig(case)as r:
                    break_cancel(r);count=len(r.moves)
                    with self.assertRaises(r.g.error):r.cmd(cmd)
                    self.stopped_pending(r);self.assertEqual(count,len(r.moves));self.assertTrue(r.f['active'])

    def test_resume_m24_continue_and_tick_cannot_clear_unacknowledged_stop(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                count=len(r.moves);events=len(r.events)
                r.cmd('RESUME\nM24\n_FLOW_SD_CONTINUE');r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
                self.stopped_pending(r);self.assertEqual('paused',r.stats.state);self.assertIsNone(r.sd.work_timer)
                self.assertEqual(count,len(r.moves));self.assertFalse(any(n=='CLEAR_PAUSE'for n,p in r.events[events:]))

    def test_pending_stop_blocks_all_guarded_file_operations_even_if_stage_changes(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                r.stats.note_start() # isolated status mutation, not a resumed reader
                for cmd,stage in (('_FLOW_SD_STAGE NAME=Druck','Druck'),('_FLOW_SD_HOME','Homing'),
                                  ('_FLOW_SD_MESH','Mesh'),('_FLOW_SD_HEAT STAGE=hotend','Druck'),
                                  ('_FLOW_SD_CLEANUP RESULT=Fertig','Druck'),('_FLOW_SD_MOVE Z=5 F=300','Druck'),('_FLOW_SD_LAYER N=1','Druck'),('_FLOW_SD_FINISH','Druck')):
                    r.f['stage']=stage;count=len(r.moves);layer=r.stats.current_layer
                    with self.assertRaises(r.g.error):r.cmd(cmd)
                    self.assertEqual(count,len(r.moves));self.assertEqual(layer,r.stats.current_layer)
                    self.assertTrue(r.f['abort_pending']);self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])

    def test_timeout_at_bed_and_hotend_keeps_heaters_off_when_native_cancel_raises(self):
        for case in CASES:
            for stage in ('bed','hotend'):
                with self.subTest(tool=case[0],stage=stage),tempfile.TemporaryDirectory()as d:
                    s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);r.start(p)
                    try:
                        r.run()
                        if stage=='hotend':r.heat();r.run()
                        self.assertEqual(stage,r.f['heat_stage']);break_cancel(r);r.f['heat_ticks']=900
                        with self.assertRaises(r.g.error):r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
                        self.stopped_pending(r)
                    finally:
                        if r.sd.current_file is not None:r.sd.current_file.close()

    def test_sd_error_hook_latches_failed_cancel_and_does_not_restore_success(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                break_cancel(r);count=len(r.moves)
                with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_ERROR')
                self.stopped_pending(r);self.assertEqual(count,len(r.moves))

    def test_retry_after_native_cancel_recovery_acknowledges_and_cleans_without_motion(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                self.stopped_pending(r);count=len(r.moves)
                r.g.gcode_handlers['CANCEL_PRINT_BASE']=native;r.cmd('CANCEL_PRINT')
                self.assertEqual('cancelled',r.stats.state);self.assertFalse(r.f['active']);self.assertFalse(r.f['abort_pending'])
                self.assertEqual('Abgebrochen',r.f['stage']);self.assertEqual(count,len(r.moves));self.assertFalse(any(results(r).values()))
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                self.assertAlmostEqual(.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.06,r.p['extruder']['smooth_time'])

    def test_running_cancel_failure_cannot_dispatch_any_subsequent_file_motion(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                break_cancel(r)
                with self.assertRaises(r.g.error):
                    r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'M104 S0')
                self.stopped_pending(r);self.assertEqual('error',r.stats.state)
                self.assertEqual(last_cancel(r)['moves'],len(r.moves));self.assertIsNone(r.sd.work_timer)

    def test_resume_remains_blocked_if_other_cleanup_already_cleared_active(self):
        with rig(CASES[0])as r:
            break_cancel(r)
            with self.assertRaises(r.g.error):r.cmd('M104 S0')
            r.f['active']=False # controlled partial-cleanup status mutation
            r.cmd('RESUME\nM24');self.assertTrue(r.f['abort_pending']);self.assertIsNone(r.sd.work_timer)
            r.cmd('SET_LIVE_HOTEND_TEMP T=240\nM104 S240');self.assertEqual(0,r.p['extruder']['target'])

    def test_latch_only_cancel_retry_and_direct_tool_helpers(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                native=break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('M104 S0')
                r.f['stage']='Druck';r.f['user_pause']=False;r.stats.note_start()
                tool=case[0]
                if tool!='Flow':
                    with self.assertRaises(r.g.error):r.cmd('_'+tool.upper()+'_SD_FINISH')
                    value={'Smooth':'TIME=0.04 PA=0.05 N=1','PA':'ADVANCE=0.05 TIME=0.04 N=1',
                           'Retract':'LENGTH=1 N=1','Temp':'TEMP=200 N=1','Iron':'N=1 FLOW=10 SPEED=20'}[tool]
                    with self.assertRaises(r.g.error):r.cmd('_'+tool.upper()+'_SD_VALUE '+value)
                count=len(r.moves);r.cmd('FLOW_SD_Z DZ=0.01');self.assertEqual(count,len(r.moves))
                r.f['active']=False
                r.g.gcode_handlers['CANCEL_PRINT_BASE']=native;r.cmd('CANCEL_PRINT')
                self.assertFalse(r.f['abort_pending']);self.assertEqual('cancelled',r.stats.state)
                self.assertFalse(any(results(r).values()));self.assertEqual(count,len(r.moves))

    def test_m24_respects_real_user_pause_and_bed_heat_gate(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);r.start(p)
                try:
                    r.run();self.assertEqual('paused',r.stats.state);self.assertTrue(r.f['auto_wait'])
                    r.cmd('M24');self.assertIsNone(r.sd.work_timer);r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
                    self.assertIsNone(r.sd.work_timer);self.assertTrue(r.f['auto_wait']);self.assertFalse(r.moves)
                    r.heat();r.run();r.heat();r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_successful_streams_leave_no_stop_latch(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                r.finish();self.assertEqual('complete',r.stats.state);self.assertFalse(r.f['abort_pending'])
                self.assertFalse(r.f['active']);self.assertTrue(all(results(r).values()))

    def test_old_cancel_before_heaters_off_mutation_exposes_warm_heaters(self):
        with rig(CASES[0])as r:
            break_cancel(r)
            r.cfg.set('gcode_macro _FLOW_SD_ABORT','gcode','CANCEL_PRINT_BASE\n_FLOW_SD_CLEANUP RESULT=Abgebrochen')
            with self.assertRaises(r.g.error):r.cmd('M104 S0')
            self.assertGreater(r.p['extruder']['target'],0);self.assertGreater(r.p['heater_bed']['target'],0)
            self.assertFalse(r.f['abort_pending']) # negative witness of the historical order

    def test_old_raw_m24_mutation_bypasses_bed_gate(self):
        case=CASES[0]
        with tempfile.TemporaryDirectory()as d:
            s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);r.start(p)
            try:
                r.run();self.assertTrue(r.f['auto_wait']);self.assertIsNone(r.sd.work_timer)
                r.cfg.set('gcode_macro M24','gcode','M9924');r.cmd('M24')
                self.assertIsNotNone(r.sd.work_timer) # negative witness; no real worker is advanced
            finally:
                if r.sd.current_file is not None:r.sd.current_file.close()


if __name__=='__main__':unittest.main(verbosity=2)
