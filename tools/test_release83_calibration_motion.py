#!/usr/bin/env python3
"""Freeze public motion/flow live setters during SD calibration; no hardware claim.

Real pinned Klipper dispatch/VirtualSD/PauseResume, simulated devices. Explicit
native aliases and raw SET_VELOCITY_LIMIT are not an access-control boundary.
"""
import configparser
import hashlib
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from test_release80_calibration_heat import CASES,rig,Rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore

ROOT=Path(__file__).resolve().parents[1]
COMMANDS=('SET_GLOBAL_SPEED PERCENT=175','SET_GLOBAL_ACCEL ACCEL=777',
          'SET_GLOBAL_ACCEL_PERCENT PERCENT=160','SET_LIVE_ACCEL ACCEL=888',
          'SET_LIVE_VELOCITY VELOCITY=140','SET_LIVE_VELOCITY PERCENT=160',
          'SET_LIVE_VELOCITY VELOCITY=150 PERCENT=170',
          'SET_LIVE_MINIMUM_CRUISE_RATIO VALUE=0.8','SET_LIVE_SQUARE_CORNER VALUE=13',
          'SET_FLOW_RATE PERCENT=135','SET_INFILL_SPEED PERCENT=180','SET_INFILL_ACCEL ACCEL=999')
SETTERS=tuple(dict.fromkeys(c.split()[0]for c in COMMANDS))
MESSAGE='Kalib SD: Bewegung/Flow eingefroren - keine Live-Aenderung'


def tuning(r):
    s=r.p['gcode_macro _STATE']
    return deepcopy(dict(limits={k:r.p['toolhead'][k]for k in ('max_velocity','max_accel','square_corner_velocity','minimum_cruise_ratio')},
        factors={k:r.p['gcode_move'][k]for k in ('speed_factor','extrude_factor')},
        state={k:s.get(k)for k in ('live_velocity','l1_speed_user','live_accel','live_accel_cap','a_global','global_flow','live_flow','f_infill','a_infill','m204_last','g_speed_clean','flow')},
        saved=r.p['save_variables']['variables'],frozen={k:r.f[k]for k in ('flow','speed','hot','bed','saved','test_line','test_value','test_speed')}))


def messages(r):return sum(n=='RESPOND'and p.get('MSG','')==MESSAGE for n,p in r.events)


def old_setters(r):
    cfg=configparser.RawConfigParser(interpolation=None)
    fixture=ROOT/'testfixtures/calibration_live_setters_26_80.cfg'
    assert hashlib.sha256(fixture.read_bytes()).hexdigest()=='d2ebed8289df23867e473496d2675cefe600027ee24109fc255721decdef0b6a'
    cfg.read(fixture)
    for name in SETTERS:r.cfg.set('gcode_macro '+name,'gcode',cfg.get('gcode_macro '+name,'gcode'))


class MotionFreeze(unittest.TestCase):
    def blocked(self,r):
        before=tuning(r);count=len(r.moves);seen=messages(r)
        for i,cmd in enumerate(COMMANDS,1):
            r.cmd(cmd);self.assertEqual(before,tuning(r),cmd);self.assertEqual(count,len(r.moves),cmd)
            self.assertEqual(seen+i,messages(r),cmd)

    def test_paused_all_six_reject_every_setter_without_state_or_preference_writes(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:self.blocked(r)

    def test_running_reader_rejects_setters_before_next_file_move(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                at={}
                def boundary(n,p):
                    if n=='G1'and float(p.get('E',0))>0:
                        at.update(tuning=tuning(r),moves=len(r.moves));return True
                    return False
                seen=messages(r);r.interrupt(boundary,'\n'.join(COMMANDS)+'\nPAUSE')
                self.assertEqual('paused',r.stats.state);self.assertEqual(at['tuning'],tuning(r))
                self.assertEqual(at['moves'],len(r.moves));self.assertEqual(seen+len(COMMANDS),messages(r))
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state)

    def test_bed_and_hotend_heat_gates_keep_motion_flow_and_preferences_frozen(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                spec,req,_=artifact(case);path,_=case[2].publish(d,spec,req);r=Rig(d);r.start(path)
                try:
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);self.assertTrue(r.f['auto_wait'])
                        self.blocked(r);self.assertIsNone(r.sd.work_timer);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_cancel_failure_latch_and_cleanup_failure_latch_reject_all_setters(self):
        for case in CASES:
            for fault in (break_cancel,break_restore):
                with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                    fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.blocked(r);self.assertFalse(any(results(r).values()))
                    self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])

    def test_either_pending_latch_alone_blocks_without_active_or_typical_phase(self):
        for flag in ('abort_pending','cleanup_pending'):
            with self.subTest(flag=flag),rig(CASES[0])as r:
                r.f['active']=False;r.f[flag]=True # isolated robustness mutation, not a native reader transition
                r.f['stage']='Idle';self.blocked(r)

    def test_legacy_infill_path_rejects_even_when_current_type_would_apply_immediately(self):
        for kind in ('','SPARSE-INFILL'):
            with self.subTest(current_type=kind),rig(CASES[0])as r:
                r.p['gcode_macro _STATE']['current_type']=kind;self.blocked(r)

    def test_inactive_calibration_keeps_ordinary_live_controls_and_persistence(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.cmd('SET_GLOBAL_SPEED PERCENT=175');self.assertEqual(175,r.p['gcode_macro _STATE']['live_velocity'])
            self.assertEqual(1.75,r.p['gcode_move']['speed_factor'])
            r.cmd('SET_FLOW_RATE PERCENT=135');self.assertEqual(135,r.p['gcode_macro _STATE']['global_flow']);self.assertAlmostEqual(1.35,r.p['gcode_move']['extrude_factor'])
            r.cmd('SET_GLOBAL_ACCEL ACCEL=777');self.assertEqual(777,r.p['toolhead']['max_accel'])
            r.cmd('SET_LIVE_ACCEL ACCEL=888');self.assertEqual(777,r.p['toolhead']['max_accel']);self.assertEqual(888,r.p['gcode_macro _STATE']['live_accel_cap'])
            r.cmd('SET_LIVE_VELOCITY VELOCITY=140 PERCENT=170');self.assertEqual(140,r.p['toolhead']['max_velocity']);self.assertEqual(170,r.p['gcode_macro _STATE']['live_velocity'])
            r.cmd('SET_LIVE_MINIMUM_CRUISE_RATIO VALUE=0.8\nSET_LIVE_SQUARE_CORNER VALUE=13')
            self.assertEqual(.8,r.p['toolhead']['minimum_cruise_ratio']);self.assertEqual(13,r.p['toolhead']['square_corner_velocity'])
            r.cmd('SET_GLOBAL_ACCEL_PERCENT PERCENT=160');self.assertEqual(160,r.p['save_variables']['variables']['ovf_accel_pct'])
            r.cmd('SET_INFILL_SPEED PERCENT=180\nSET_INFILL_ACCEL ACCEL=999')
            saved=r.p['save_variables']['variables']
            self.assertEqual(180,saved['ovf_infillsparse_spd']);self.assertEqual(999,saved['ovf_infillsparse_acc']);self.assertTrue(saved['ovf_infillsparse_on'])
            self.assertEqual(777,r.p['toolhead']['max_accel']) # idle feature selection does not override the current global candidate
            self.assertEqual(0,messages(r))

    def test_ordinary_printing_and_paused_non_calibration_keep_controls_live(self):
        for state in ('printing','paused'):
            with self.subTest(state=state),tempfile.TemporaryDirectory()as d:
                r=Rig(d);r.stats.note_start();r.p['gcode_macro _STATE'].update(mode=state,layer=3)
                if state=='paused':r.stats.note_pause()
                # Explicit normal-print status double, not a calibration reader.
                for cmd in COMMANDS:r.cmd(cmd)
                self.assertEqual(150,r.p['toolhead']['max_velocity']);self.assertEqual(777,r.p['toolhead']['max_accel'])
                saved=r.p['save_variables']['variables'];self.assertEqual(180,saved['ovf_infillsparse_spd']);self.assertEqual(999,saved['ovf_infillsparse_acc']);self.assertTrue(saved['ovf_infillsparse_on'])
                self.assertEqual(.8,r.p['toolhead']['minimum_cruise_ratio']);self.assertEqual(13,r.p['toolhead']['square_corner_velocity'])
                self.assertEqual(170,r.p['gcode_macro _STATE']['live_velocity']);self.assertEqual(135,r.p['gcode_macro _STATE']['global_flow'])
                self.assertEqual(160,r.p['save_variables']['variables']['ovf_accel_pct']);self.assertEqual(0,messages(r))

    def test_controls_release_after_normal_cancel_without_affecting_result(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                r.cmd('M104 S0');self.assertFalse(r.f['active']);self.assertEqual('cancelled',r.stats.state)
                self.assertFalse(r.f['abort_pending']);self.assertFalse(r.f['cleanup_pending'])
                r.cmd('SET_LIVE_VELOCITY VELOCITY=140\nSET_FLOW_RATE PERCENT=135')
                self.assertEqual(140,r.p['toolhead']['max_velocity']);self.assertAlmostEqual(1.35,r.p['gcode_move']['extrude_factor'])
                self.assertFalse(any(results(r).values()))

    def test_missing_sd_macro_keeps_existing_live_setter_contract(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);del r.p['gcode_macro _FLOW_SD']
            r.cmd('SET_LIVE_ACCEL ACCEL=888\nSET_LIVE_VELOCITY VELOCITY=140\nSET_FLOW_RATE PERCENT=135')
            self.assertEqual(888,r.p['toolhead']['max_accel']);self.assertEqual(140,r.p['toolhead']['max_velocity']);self.assertAlmostEqual(1.35,r.p['gcode_move']['extrude_factor'])

    def test_lcd_motion_rows_call_the_guarded_setters(self):
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        found=set()
        for sec in cfg.sections():
            if not sec.startswith('menu __main __live '):continue
            code=cfg.get(sec,'gcode',fallback='')
            for name in SETTERS:
                if any(line.strip().startswith(name+' ')for line in code.splitlines()):found.add(name)
        self.assertEqual(set(SETTERS)-{'SET_INFILL_SPEED','SET_INFILL_ACCEL'},found)

    def test_z_fan_and_successful_snapshot_result_remain_available(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                self.blocked(r);z=r.p['gcode_move']['homing_origin']['z']
                r.cmd('FLOW_SD_Z DZ=0.01\nFLOW_SD_FAN PCT=45')
                self.assertAlmostEqual(z+.01,r.p['gcode_move']['homing_origin']['z']);self.assertAlmostEqual(round(.45*255)/255,r.p['fan']['speed'])
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))
                self.assertFalse(r.f['active']);self.assertFalse(r.f['abort_pending']);self.assertFalse(r.f['cleanup_pending'])
                before=deepcopy(results(r));r.cmd('SET_LIVE_ACCEL ACCEL=888');self.assertEqual(888,r.p['toolhead']['max_accel']);self.assertEqual(before,results(r))

    def test_historical_80_motion_setters_mutation_changes_frozen_native_limits(self):
        with rig(CASES[0])as r:
            old_setters(r);before=tuning(r)
            r.cmd('SET_LIVE_ACCEL ACCEL=888\nSET_LIVE_VELOCITY VELOCITY=140\nSET_LIVE_MINIMUM_CRUISE_RATIO VALUE=0.8\nSET_LIVE_SQUARE_CORNER VALUE=13')
            self.assertNotEqual(before['limits'],tuning(r)['limits'])
            self.assertEqual(dict(max_velocity=140,max_accel=888,square_corner_velocity=13,minimum_cruise_ratio=.8),tuning(r)['limits'])

    def test_historical_80_state_first_mutation_writes_preferences_behind_m_guard(self):
        with rig(CASES[0])as r:
            old_setters(r);before=tuning(r)
            r.cmd('SET_GLOBAL_SPEED PERCENT=175\nSET_FLOW_RATE PERCENT=135\nSET_GLOBAL_ACCEL_PERCENT PERCENT=160')
            self.assertEqual(before['factors'],tuning(r)['factors']) # M220/M221 alone were already blocked
            self.assertEqual(175,r.p['gcode_macro _STATE']['live_velocity']);self.assertEqual(135,r.p['gcode_macro _STATE']['global_flow'])
            self.assertEqual(160,r.p['save_variables']['variables']['ovf_accel_pct'])
            self.assertNotEqual(before['state'],tuning(r)['state']);self.assertNotEqual(before['saved'],tuning(r)['saved'])


if __name__=='__main__':unittest.main(verbosity=2)
