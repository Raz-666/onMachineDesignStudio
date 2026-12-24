#!/usr/bin/env python3
"""Old tower/layer hooks cannot mutate a native calibration stream.

Pinned real dispatch/VirtualSD/PauseResume, recording/status devices only.
No physical heater/MCU/motor certification. Old bodies are SHA-pinned test data.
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
from test_calibration_and_pause_guards import render_gcode

ROOT=Path(__file__).resolve().parents[1]
FILES={'TEMP_TOWER_START':'macros/12_maintenance.cfg',
       'TEMP_TOWER_STOP':'macros/12_maintenance.cfg','LAYER_MARK':'macros/06_temp_controls.cfg'}
COMMANDS=('TEMP_TOWER_START START=240 END=260 STEP=5 BAND=2','TEMP_TOWER_STOP','LAYER_MARK')
MESSAGE='Kalib SD: alte Tower/Layer-Steuerung gesperrt - SD-Ablauf bleibt eingefroren'


def historical():
    p=ROOT/'testfixtures/calibration_tower_hooks_26_83.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='611ad5e73bc8cad4d721db7c471da8f9f92cb05b54539ba6365b8e94e090d1f7'
    c=configparser.RawConfigParser(interpolation=None);c.read(p);return c


def old_bodies(r):
    c=historical()
    for name in FILES:r.cfg.set('gcode_macro '+name,'gcode',c.get('gcode_macro '+name,'gcode'))


def observe(r):
    return deepcopy(dict(state=r.p['gcode_macro _STATE'],saved=r.p['save_variables']['variables'],
        frozen=r.f,moves=r.moves,hot=r.p['extruder'],bed=r.p['heater_bed'],
        fan=r.p['fan'],motion=r.p['gcode_move'],native=r.stats.get_status(0),timers=r.timers))


def armed(r):
    # Existing ordinary-file tower settings: must survive a calibration unchanged.
    r.p['save_variables']['variables'].update(tt_active=True,tt_start=245.,tt_end=265.,tt_step=5.,tt_band=1)
    r.p['gcode_macro _STATE'].update(mode='printing',layer=3)


class TowerHookGuard(unittest.TestCase):
    def blocked(self,r,commands=COMMANDS):
        before=observe(r);start=len(r.events)
        for cmd in commands:r.cmd(cmd);self.assertEqual(before,observe(r),cmd)
        new=r.events[start:]
        self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*len(commands),new)

    def test_all_six_paused_reject_before_any_heat_layer_preference_or_mirror_write(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:armed(r);self.blocked(r)

    def test_running_reader_rejects_at_real_extrusion_boundary_and_completes(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                armed(r);at={}
                def boundary(n,p):
                    if n=='G1'and float(p.get('E',0))>0:
                        at.update(hot=r.p['extruder']['target'],layer=r.stats.current_layer,saved=deepcopy(r.p['save_variables']['variables']));return True
                    return False
                start=len(r.events);r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE')
                self.assertEqual('paused',r.stats.state);self.assertEqual(at['hot'],r.p['extruder']['target'])
                self.assertEqual(at['layer'],r.stats.current_layer);self.assertEqual(at['saved'],r.p['save_variables']['variables'])
                self.assertEqual(3,sum(n=='RESPOND'and p.get('MSG')==MESSAGE for n,p in r.events[start:]))
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))

    def test_initial_bed_and_hotend_waits_block_even_with_stale_legacy_tower_enabled(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);path,_=case[2].publish(d,s,q);r=Rig(d);r.start(path)
                try:
                    r.p['save_variables']['variables'].update(tt_active=True,tt_start=245.,tt_end=265.,tt_step=5.,tt_band=1)
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);armed(r);self.blocked(r);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_pre_begin_native_start_window_reserves_all_six_file_families(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);path,_=case[2].publish(d,s,q);r=Rig(d);r.start(path)
                try:
                    # Native work_handler calls note_start(), then yields after its
                    # first read, BEFORE dispatching any line. Inject at that real
                    # reactor boundary, not by fabricating print_stats=printing.
                    native=r.reactor.pause;seen=[];errors=[]
                    def first_yield(*args):
                        r.reactor.pause=native
                        try:
                            self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active'])
                            self.blocked(r);seen.append(True)
                        except BaseException as e:errors.append(e)
                        return native(*args)
                    r.reactor.pause=first_yield
                    r.finish()
                    if errors:raise errors[0]
                    self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_temp_mid_tower_heat_and_cool_gates_still_use_frozen_targets(self):
        for step in (-5,5):
            case=CASES[4];case=case[:3]+(dict(case[3],step=step,start=215),)
            with self.subTest(step=step),tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);path,_=case[2].publish(d,s,q);r=Rig(d);r.start(path)
                try:
                    r.block_gate(2);armed(r);self.blocked(r)
                    self.assertEqual(215+step,r.p['extruder']['target'])
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_stop_and_cleanup_exceptions_keep_hooks_blocked_until_successful_retry(self):
        for case in CASES:
            for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
                with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                    armed(r);native=fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.blocked(r);self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                    self.assertFalse(any(results(r).values()))
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');self.assertFalse(r.f['active'])
                    r.cmd('TEMP_TOWER_STOP');self.assertFalse(r.p['save_variables']['variables']['tt_active'])

    def test_isolated_pending_latches_block_even_without_active_or_native_print(self):
        for flag in ('abort_pending','cleanup_pending'):
            with self.subTest(flag=flag),tempfile.TemporaryDirectory()as d:
                r=Rig(d);armed(r);r.f['active']=False;r.f[flag]=True;self.blocked(r)

    def test_early_guard_needs_no_old_tower_values_or_layer_parameter_context(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.f['active']=True
            r.p.pop('gcode_macro _STATE');r.p['save_variables']['variables'].clear()
            before=deepcopy(r.p)
            r.cmd('TEMP_TOWER_START START=nan END=inf BAND=bad')
            r.cmd('TEMP_TOWER_STOP\nLAYER_MARK')
            self.assertEqual(before['save_variables'],r.p['save_variables'])
            self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*3,r.events)

    def test_historical_start_directly_changes_target_and_stop_writes_preferences(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                armed(r);old_bodies(r);self.assertNotEqual(240,r.p['extruder']['target'])
                r.cmd(COMMANDS[0]);self.assertEqual(240,r.p['extruder']['target'])
                self.assertEqual(240,r.p['save_variables']['variables']['tt_start'])
                r.cmd('TEMP_TOWER_STOP');self.assertFalse(r.p['save_variables']['variables']['tt_active'])

    def test_historical_layer_marker_emits_native_heat_even_bypassing_m104(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);armed(r);r.f['active']=True;c=historical()
            lines=render_gcode(c.get('gcode_macro LAYER_MARK','gcode'),r.p)
            self.assertIn('SET_HEATER_TEMPERATURE HEATER=extruder TARGET=260.0',lines)
            self.assertIn('_SYNC_OV_FEAT',lines);self.assertIn('SET_PRINT_STATS_INFO CURRENT_LAYER=4',lines)
            lines=render_gcode(r.cfg.get('gcode_macro LAYER_MARK','gcode'),r.p)
            self.assertEqual(['RESPOND MSG="'+MESSAGE+'"'],lines)

    def test_no_calibration_or_missing_optional_status_keeps_every_ordinary_body_identical(self):
        old=historical()
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.sync()
            for missing in ('none','sd','stats','both'):
                for mode in ('idle','printing','paused'):
                    for filename in ('ordinary.gcode','Flow/user.gcode','Temp/Temp-not-versioned.gcode'):
                        p=deepcopy(r.p);p['gcode_macro _STATE'].update(mode=mode,layer=3)
                        # Parity assumes an already-enabled tower heater. The
                        # current layer hook intentionally must not reheat a
                        # zero target, unlike the pinned historical body.
                        p['extruder']['target']=200.
                        p['save_variables']['variables'].update(tt_active=True,tt_start=200.,tt_step=5.,tt_end=230.,tt_band=10)
                        p['print_stats'].update(state=mode,filename=filename)
                        if missing in ('sd','both'):p.pop('gcode_macro _FLOW_SD')
                        if missing in ('stats','both'):p.pop('print_stats')
                        for name in FILES:
                            par=dict(START='200',END='230',STEP='5',BAND='10')
                            with self.subTest(missing=missing,mode=mode,file=filename,macro=name):
                                self.assertEqual(render_gcode(old.get('gcode_macro '+name,'gcode'),p,par),
                                    render_gcode(r.cfg.get('gcode_macro '+name,'gcode'),p,par))

    def test_zero_target_layer_hook_does_not_reheat_ordinary_tower(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.sync();p=deepcopy(r.p)
            p['gcode_macro _STATE'].update(mode='printing',layer=3)
            p['save_variables']['variables'].update(tt_active=True,tt_start=200.,tt_step=5.,tt_end=230.,tt_band=10)
            p['extruder']['target']=0
            old=render_gcode(historical().get('gcode_macro LAYER_MARK','gcode'),p)
            current=render_gcode(r.cfg.get('gcode_macro LAYER_MARK','gcode'),p)
            self.assertTrue(any(line.startswith('SET_HEATER_TEMPERATURE HEATER=extruder') for line in old))
            self.assertFalse(any(line.startswith('SET_HEATER_TEMPERATURE HEATER=extruder') for line in current))
            self.assertIn('SET_PRINT_STATS_INFO CURRENT_LAYER=4',current)

    def test_ordinary_start_and_stop_still_persist_and_set_temperature_when_printing(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.stats.state='printing';r.p['gcode_macro _STATE']['mode']='printing'
            r.cmd(COMMANDS[0]);self.assertEqual(240,r.p['extruder']['target'])
            self.assertTrue(r.p['save_variables']['variables']['tt_active'])
            r.cmd('TEMP_TOWER_STOP');self.assertFalse(r.p['save_variables']['variables']['tt_active'])
            self.assertEqual(240,r.p['extruder']['target'])

    def test_watcher_existing_guard_and_native_sd_layer_accounting_remain_separate(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                armed(r);before=observe(r);start=len(r.events)
                r.render('_STATE_WATCHER',kind='delayed_gcode')
                self.assertEqual(before['hot'],observe(r)['hot']);self.assertEqual(before['saved'],observe(r)['saved'])
                self.assertFalse(any(n=='SET_HEATER_TEMPERATURE'for n,p in r.events[start:]))
                layer=r.stats.current_layer;r.cmd('_FLOW_SD_LAYER N='+str(layer+1));self.assertEqual(layer+1,r.stats.current_layer)
                self.blocked(r)


if __name__=='__main__':unittest.main(verbosity=2)
