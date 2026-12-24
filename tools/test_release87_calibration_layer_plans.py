#!/usr/bin/env python3
"""Legacy layer plans cannot leak into/out of six SD calibrations.

Real pinned dispatch/readers, simulated status/recording devices. No hardware
stop/temperature/motor certificate. Historical fixtures need no Git history.
"""
import configparser
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest
from test_release80_calibration_heat import CASES,rig,Rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_release86_calibration_tower_hooks import observe
from test_calibration_and_pause_guards import render_gcode

ROOT=Path(__file__).resolve().parents[1]
NAMES=('SET_STOP_AT_LAYER','_END_AT_LAYER','PAUSE_NEXT_LAYER','PAUSE_AT_LAYER')
COMMANDS=('SET_STOP_AT_LAYER LAYER=6','SET_STOP_AT_LAYER LAYER=0','_END_AT_LAYER LAYER=6',
          'PAUSE_NEXT_LAYER REASON=test','PAUSE_AT_LAYER LAYER=6')
MESSAGE='Kalib SD: Layerplaene gesperrt - direkte SD Pause/Abbruch verwenden'


def historical():
    p=ROOT/'testfixtures/calibration_layer_plans_26_84.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='272f2642f10bba42c7a1338d27d911db00b1d48f668057ba0f50acb0c77d0462'
    c=configparser.RawConfigParser(interpolation=None);c.read(p);return c


def seed(r):
    r.p['gcode_macro _STATE'].update(stop_at_layer=8,pause_planned_reason='ordinary file')
    r.p['save_variables']['variables'].update(pause_next_layer=True,pause_at_layer=9)


class LayerPlanGuard(unittest.TestCase):
    def blocked(self,r,commands=COMMANDS):
        before=observe(r);start=len(r.events)
        for cmd in commands:r.cmd(cmd);self.assertEqual(before,observe(r),cmd)
        self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*len(commands),r.events[start:])

    def test_all_six_paused_block_every_plan_before_writes_or_native_cancel(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:seed(r);self.blocked(r)

    def test_running_real_extrusion_boundary_keeps_reader_and_future_plans_unchanged(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                seed(r);at={}
                def boundary(n,p):
                    if n=='G1'and float(p.get('E',0))>0:at['value']=observe(r);return True
                    return False
                start=len(r.events);r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE')
                self.assertEqual('paused',r.stats.state)
                for k in ('saved','hot','bed','moves'):self.assertEqual(at['value'][k],observe(r)[k],k)
                self.assertEqual(5,sum(n=='RESPOND'and p.get('MSG')==MESSAGE for n,p in r.events[start:]))
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))

    def test_bed_and_hotend_initial_gates_do_not_arm_or_erase_old_plans(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);r.start(p)
                try:
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);seed(r);self.blocked(r);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_native_first_reactor_yield_before_begin_reserves_all_six_families(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);r.start(p)
                try:
                    native=r.reactor.pause;seen=[];errors=[]
                    def first(*a):
                        r.reactor.pause=native
                        try:
                            self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active'])
                            self.blocked(r);seen.append(True)
                        except BaseException as e:errors.append(e)
                        return native(*a)
                    r.reactor.pause=first;r.finish()
                    if errors:raise errors[0]
                    self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_stop_and_cleanup_exceptions_cannot_be_bypassed_or_erase_latches(self):
        for case in CASES:
            for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
                with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                    native=fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    seed(r);self.blocked(r);self.assertFalse(any(results(r).values()))
                    self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');self.assertFalse(r.f['active'])
                    r.cmd('SET_STOP_AT_LAYER LAYER=6');self.assertEqual(6,r.p['gcode_macro _STATE']['stop_at_layer'])

    def test_each_pending_latch_alone_without_active_or_print_is_sufficient(self):
        for flag in ('abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);r.f[flag]=True;self.assertFalse(r.f['active']);seed(r);self.blocked(r)

    def test_guard_precedes_old_context_and_invalid_parameter_parsing(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.f['active']=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
            for name in NAMES:
                r.cmd(name+' LAYER=nan REASON=bad')
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Pause/Abbruch'],
                    render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),r.p,dict(LAYER='nan')))
            self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*4,r.events)

    def test_normal_body_outputs_equal_pinned_84_with_optional_status_absent(self):
        old=historical()
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.sync()
            for missing in ('none','sd','stats','both'):
                for mode in ('idle','printing','paused'):
                    for file in ('ordinary.gcode','Flow/user.gcode','Temp/Temp-not-versioned.gcode'):
                        p=deepcopy(r.p);p['gcode_macro _STATE']['mode']=mode;p['print_stats'].update(state=mode,filename=file)
                        if missing in ('sd','both'):p.pop('gcode_macro _FLOW_SD')
                        if missing in ('stats','both'):p.pop('print_stats')
                        for name in NAMES:
                            for layer in ('0','1','6'):
                                with self.subTest(missing=missing,mode=mode,file=file,name=name,layer=layer):
                                    par=dict(LAYER=layer,REASON='test')
                                    self.assertEqual(render_gcode(old.get('gcode_macro '+name,'gcode'),p,par),
                                        render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),p,par))

    def test_historical_layer_plan_writes_would_leak_into_preferences(self):
        with rig(CASES[0])as r:
            old=historical()
            for name in NAMES:r.cfg.set('gcode_macro '+name,'gcode',old.get('gcode_macro '+name,'gcode'))
            r.cmd('PAUSE_NEXT_LAYER REASON=old\nPAUSE_AT_LAYER LAYER=6\nSET_STOP_AT_LAYER LAYER=7')
            self.assertTrue(r.p['save_variables']['variables']['pause_next_layer'])
            self.assertEqual(6,r.p['save_variables']['variables']['pause_at_layer'])
            self.assertEqual(7,r.p['gcode_macro _STATE']['stop_at_layer'])

    def test_historical_internal_end_calls_native_cancel_before_heaters_off_or_stop_latch(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                c=historical();r.cfg.set('gcode_macro _END_AT_LAYER','gcode',c.get('gcode_macro _END_AT_LAYER','gcode'))
                break_cancel(r)
                with self.assertRaises(r.g.error):r.cmd('_END_AT_LAYER LAYER=6')
                self.assertGreater(r.p['extruder']['target'],0);self.assertGreater(r.p['heater_bed']['target'],0)
                self.assertFalse(r.f['abort_pending']);self.assertTrue(r.f['active'])

    def test_ordinary_plan_controls_still_update_and_internal_end_keeps_legacy_order(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.cmd('PAUSE_NEXT_LAYER REASON=ordinary\nPAUSE_AT_LAYER LAYER=6\nSET_STOP_AT_LAYER LAYER=7')
            self.assertTrue(r.p['save_variables']['variables']['pause_next_layer'])
            self.assertEqual(6,r.p['save_variables']['variables']['pause_at_layer'])
            self.assertEqual(7,r.p['gcode_macro _STATE']['stop_at_layer'])
            # Native stop and normal end are recording transport here, not a real ordinary print.
            calls=[]
            for name in ('CANCEL_PRINT_BASE','PRINT_END'):r.register(name,lambda c,n=name:calls.append(n),extended=True)
            r.cmd('_END_AT_LAYER LAYER=7');self.assertEqual(['CANCEL_PRINT_BASE','PRINT_END'],calls)
            self.assertEqual(0,r.p['gcode_macro _STATE']['stop_at_layer'])

    def test_direct_sd_pause_resume_and_abort_remain_available_instead_of_false_plans(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                self.blocked(r);r.cmd('RESUME');r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE')
                self.assertEqual('paused',r.stats.state);self.blocked(r)
                r.cmd('_FLOW_SD_ABORT');self.assertEqual('cancelled',r.stats.state)
                self.assertFalse(r.f['active']);self.assertFalse(any(results(r).values()))
                self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))

    def test_temp_intermediate_heat_and_cool_gates_reject_planned_actions(self):
        for step in (-5,5):
            case=CASES[4];case=case[:3]+(dict(case[3],step=step,start=215),)
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);r.start(p)
                try:
                    r.block_gate(2);seed(r);self.blocked(r);self.assertEqual(215+step,r.p['extruder']['target'])
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()


if __name__=='__main__':unittest.main(verbosity=2)
