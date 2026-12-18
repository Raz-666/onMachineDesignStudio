#!/usr/bin/env python3
"""Machine limits, profiles and acceleration policy via pinned G-code parser.

Toolhead is a simulated status object. No actual Klipper instance or motion.
"""
import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from test_release43_flow_sd import Rig, ENV
import configparser

class MachineLimitSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.r = Rig(self.tmp.name)
        self.r.p['toolhead']['minimum_cruise_ratio'] = .5
        self.r.register('G4', lambda c:None)
        self.r.register('SET_VELOCITY_LIMIT', lambda c:self.r.render('SET_VELOCITY_LIMIT', c), extended=True)
        def native(c):
            # Exact pinned Klipper value domains; parse everything before mutation.
            vals = {k:c.get_float(k, None, **constraints) for k,constraints in (
                ('VELOCITY', {'above':0.}), ('ACCEL', {'above':0.}),
                ('SQUARE_CORNER_VELOCITY', {'minval':0.}),
                ('MINIMUM_CRUISE_RATIO', {'minval':0., 'below':1.}))}
            th=self.r.p['toolhead']
            for k,v in vals.items():
                if v is not None: th[{'VELOCITY':'max_velocity','ACCEL':'max_accel',
                    'SQUARE_CORNER_VELOCITY':'square_corner_velocity',
                    'MINIMUM_CRUISE_RATIO':'minimum_cruise_ratio'}[k]]=v
            self.r.events.append(('BASE_SET_VELOCITY_LIMIT', vals))
        self.r.register('BASE_SET_VELOCITY_LIMIT', native, extended=True)
        self.s = self.r.p['gcode_macro _STATE']; self.th=self.r.p['toolhead']
        self.s['mode']='idle'
    def cmd(self, s): self.r.cmd(s)
    def test_mainsail_commands_are_native_and_cap_is_independent(self):
        self.cmd('SET_VELOCITY_LIMIT VELOCITY=220 ACCEL=4000 MINIMUM_CRUISE_RATIO=0.4 SQUARE_CORNER_VELOCITY=6')
        self.assertEqual((220,4000,.4,6,4000),(self.th['max_velocity'],self.th['max_accel'],self.th['minimum_cruise_ratio'],self.th['square_corner_velocity'],self.s['live_accel_cap']))
        self.s.update(mode='printing', ignore_overrides=False, feat_acc_active=1800)
        self.r.stats.state='printing'; self.cmd('SET_VELOCITY_LIMIT ACCEL=5000')
        self.assertEqual(5000,self.s['live_accel_cap']);self.assertEqual(1800,self.th['max_accel'])
        self.cmd('M204 S6000'); self.assertEqual(1800,self.th['max_accel'])
        self.s['feat_acc_active']=8000;self.cmd('M204 S6000')
        self.assertEqual(5000,self.th['max_accel']); self.assertEqual(5000,self.s['live_accel_cap'])
    def test_display_setters_and_reset_keep_machine_values(self):
        self.cmd('SET_LIVE_VELOCITY VELOCITY=230'); self.cmd('SET_LIVE_MINIMUM_CRUISE_RATIO VALUE=0')
        self.cmd('SET_LIVE_SQUARE_CORNER VALUE=0'); self.cmd('SET_LIVE_ACCEL ACCEL=3500')
        self.assertEqual((230,0,0,3500), (self.th['max_velocity'],self.th['minimum_cruise_ratio'],self.th['square_corner_velocity'],self.s['live_accel_cap']))
        self.cmd('_LIVE_RESET')
        self.assertEqual((230,0,0,3500), (self.th['max_velocity'],self.th['minimum_cruise_ratio'],self.th['square_corner_velocity'],self.s['live_accel_cap']))
        self.th['max_accel']=1200; self.cmd('_LIVE_RESET RESTORE_ACCEL=1')
        self.assertEqual(3500,self.th['max_accel']); self.assertEqual(230,self.th['max_velocity'])
    def test_profiles_apply_machine_values_and_later_external_change_wins(self):
        self.r.register('_OPT_PROMPT_RESOLVE',lambda c:None,extended=True)
        sv=self.r.p['save_variables']['variables']
        sv['depot_preset']=dict(material='PLA',machine_velocity=190,machine_mcr=.25,machine_scv=7,machine_accel_cap=4500)
        self.cmd('_PROFILE_APPLY SRC=depot')
        self.assertEqual((190,.25,7,4500),(self.th['max_velocity'],self.th['minimum_cruise_ratio'],self.th['square_corner_velocity'],self.s['live_accel_cap']))
        self.cmd('SET_VELOCITY_LIMIT VELOCITY=210 MINIMUM_CRUISE_RATIO=0.6')
        self.cmd('_LIVE_RESET')
        self.assertEqual((210,.6),(self.th['max_velocity'],self.th['minimum_cruise_ratio']))
    def test_broken_old_profile_with_enabled_missing_fields_is_safe(self):
        self.r.register('_OPT_PROMPT_RESOLVE',lambda c:None,extended=True)
        sv=self.r.p['save_variables']['variables'];before=deepcopy(self.th)
        sv['depot_preset']=dict(velocity_on=True,min_cruise_on=True,square_corner_on=True)
        with self.assertRaisesRegex(self.r.g.error,'Profile rejected'):
            self.cmd('_PROFILE_APPLY SRC=depot')
        self.assertEqual(before,self.th)
        sv['default_preset_1']='broken'
        with self.assertRaisesRegex(self.r.g.error,'Profile rejected'):
            self.cmd('_PROFILE_APPLY SRC=default N=1')
        self.assertEqual(before,self.th)
        sv['file_profiles']={'part.gcode':'broken'}
        self.cmd('_PROFILE_APPLY SRC=file FILE=part.gcode')
        self.assertEqual(before,self.th)
        self.assertFalse(any(n == 'BASE_SET_VELOCITY_LIMIT' for n,_ in self.r.events))

    def test_profile_roundtrip_retains_released_cap(self):
        from test_release106_profile_writers import seed
        seed(self.r);self.r.register('_SOUND_LIB',lambda c:None,extended=True)
        self.r.register('_OPT_PROMPT_RESOLVE',lambda c:None,extended=True)
        self.cmd('_PROFILE_SAVE WHICH=depot')
        saved=self.r.p['save_variables']['variables']['depot_preset']
        self.assertEqual(0,saved['machine_accel_cap'])
        self.cmd('SET_LIVE_ACCEL ACCEL=3000');self.assertEqual(3000,self.s['live_accel_cap'])
        self.cmd('_PROFILE_APPLY SRC=depot');self.assertEqual(0,self.s['live_accel_cap'])

    def test_old_profile_does_not_promote_global_print_base_to_machine_cap(self):
        self.r.register('_OPT_PROMPT_RESOLVE',lambda c:None,extended=True)
        sv=self.r.p['save_variables']['variables']
        sv['depot_preset']=dict(material='PLA',velocity=210,velocity_on=True,accel=1200,accel_on=True,min_cruise=0,min_cruise_on=True)
        self.cmd('_PROFILE_APPLY SRC=depot')
        self.assertEqual(210,self.th['max_velocity']); self.assertEqual(0,self.th['minimum_cruise_ratio'])
        self.assertEqual(0,self.s['live_accel_cap']);self.assertEqual(1200,sv['ov_accel'])
    def test_invalid_and_rejected_native_do_not_update_cap(self):
        for cmd in ('SET_VELOCITY_LIMIT ACCEL=-1','SET_VELOCITY_LIMIT ACCEL=nan','SET_VELOCITY_LIMIT ACCEL=0', 'SET_VELOCITY_LIMIT ACCEL=3000 MINIMUM_CRUISE_RATIO=1','SET_VELOCITY_LIMIT VELOCITY=nan','SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY=inf'):
            with self.subTest(cmd=cmd):
                before=deepcopy(self.th);cap=self.s['live_accel_cap']
                with self.assertRaises(self.r.g.error): self.cmd(cmd)
                self.assertEqual(before,self.th); self.assertEqual(cap,self.s['live_accel_cap'])
        def reject(_):raise self.r.g.error('native refused')
        self.r.register('BASE_SET_VELOCITY_LIMIT',reject,extended=True)
        with self.assertRaises(self.r.g.error):self.cmd('SET_VELOCITY_LIMIT ACCEL=2500')
        self.assertEqual(0,self.s['live_accel_cap'])
    def test_display_input_templates_follow_real_toolhead_values(self):
        self.cmd('SET_VELOCITY_LIMIT VELOCITY=227 MINIMUM_CRUISE_RATIO=0.99 SQUARE_CORNER_VELOCITY=16')
        cfg=configparser.RawConfigParser(interpolation=None,strict=False)
        cfg.read(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg')
        paths={'max_velocity':('__main __preprint __motion __vel __ve2','__main __live __lmo __vel __mv'),
               'minimum_cruise_ratio':('__main __preprint __motion __vel __mc2','__main __live __lmo __vel __mcr'),
               'square_corner_velocity':('__main __preprint __motion __vel __sc2','__main __live __lmo __vel __scv')}
        for attr,ids in paths.items():
            for ident in ids:
                sec='menu '+ident
                value=float(ENV.from_string(cfg.get(sec,'input')).render(printer=self.r.p))
                maximum=float(ENV.from_string(cfg.get(sec,'input_max')).render(printer=self.r.p))
                self.assertEqual(self.th[attr],value,ident); self.assertGreaterEqual(maximum,value,ident)
        for ident in ('__main __preprint __motion __vel __machine_eff','__main __live __lmo __vel __acceffective'):
            sec='menu '+ident
            self.assertIn(str(int(self.th['max_accel'])), ENV.from_string(cfg.get(sec,'name')).render(printer=self.r.p))
    def test_profile_save_captures_machine_values_and_reload_roundtrip(self):
        # Use the real config-file semicolon parsing for profile writers.
        from test_release106_profile_writers import seed
        seed(self.r)
        self.r.register('_SOUND_LIB',lambda c:None,extended=True)
        self.cmd('SET_VELOCITY_LIMIT VELOCITY=215 ACCEL=4200 MINIMUM_CRUISE_RATIO=0.3 SQUARE_CORNER_VELOCITY=6')
        self.cmd('_PROFILE_SAVE WHICH=depot')
        saved=self.r.p['save_variables']['variables']['depot_preset']
        self.assertEqual((215,.3,6,4200),tuple(saved[k] for k in ('machine_velocity','machine_mcr','machine_scv','machine_accel_cap')))
        self.cmd('SET_VELOCITY_LIMIT VELOCITY=180 ACCEL=3000 MINIMUM_CRUISE_RATIO=0.1 SQUARE_CORNER_VELOCITY=3')
        self.r.register('_OPT_PROMPT_RESOLVE',lambda c:None,extended=True)
        self.cmd('_PROFILE_APPLY SRC=depot')
        self.assertEqual((215,.3,6,4200), (self.th['max_velocity'],self.th['minimum_cruise_ratio'],self.th['square_corner_velocity'],self.s['live_accel_cap']))
    def test_baseline_restores_machine_settings_and_bad_profile_warns(self):
        self.r.register('_PACE',lambda c:None,extended=True)
        self.s['opt_baseline']=dict(machine_velocity=205,machine_mcr=.3,machine_scv=4,machine_accel_cap=3200)
        self.cmd('_OPT_RESTORE_BASELINE QUIET=1')
        self.assertEqual((205,.3,4,3200),(self.th['max_velocity'],self.th['minimum_cruise_ratio'],self.th['square_corner_velocity'],self.s['live_accel_cap']))
        self.r.register('_OPT_PROMPT_RESOLVE',lambda c:None,extended=True)
        self.r.p['save_variables']['variables']['depot_preset']=dict(machine_mcr=1, machine_velocity=240)
        before=deepcopy(self.th);saved=deepcopy(self.r.p['save_variables']['variables'])
        self.r.events.clear()
        with self.assertRaisesRegex(self.r.g.error,'Profile rejected'):
            self.cmd('_PROFILE_APPLY SRC=depot')
        self.assertEqual(before,self.th)
        self.assertEqual(saved,self.r.p['save_variables']['variables'])

    def test_bad_display_values_do_not_change_runtime_or_saved_preferences(self):
        for cmd in ('SET_LIVE_VELOCITY VELOCITY=-2', 'SET_LIVE_MINIMUM_CRUISE_RATIO VALUE=1',
                    'SET_LIVE_SQUARE_CORNER VALUE=nan', 'SET_OVERRIDE_VALUE NAME=velocity VALUE=-1',
                    'SET_OVERRIDE_VALUE NAME=min_cruise VALUE=1', 'SET_OVERRIDE_VALUE NAME=square_corner VALUE=-1'):
            with self.subTest(cmd=cmd):
                before=deepcopy(self.th); saved=deepcopy(self.r.p['save_variables']['variables'])
                self.cmd(cmd); self.assertEqual(before,self.th); self.assertEqual(saved,self.r.p['save_variables']['variables'])
    def test_reserved_calibration_before_begin_freezes_all_machine_setters(self):
        for prefix in ('Flow/Flow-V','Smooth/Smooth-V','PA/PA-V','Retract/Retract-V','Temp/Temp-V','Iron/Iron-V'):
            for state in ('printing','paused'):
                self.r.stats.state=state;self.r.stats.filename=prefix+'1.gcode';before=deepcopy(self.th)
                for cmd in ('SET_VELOCITY_LIMIT ACCEL=4000 VELOCITY=200', 'SET_LIVE_VELOCITY VELOCITY=200',
                            'SET_LIVE_MINIMUM_CRUISE_RATIO VALUE=.7','SET_LIVE_SQUARE_CORNER VALUE=4','SET_LIVE_ACCEL ACCEL=3000'):
                    self.cmd(cmd)
                self.assertEqual(before,self.th,(prefix,state));self.assertEqual(0,self.s['live_accel_cap'])
    def test_kamp_restores_unrounded_native_velocity(self):
        body=(Path(__file__).resolve().parents[1]/'macros/14_kamp.cfg').read_text()
        self.assertIn('BASE_SET_VELOCITY_LIMIT VELOCITY={vmax}',body)
        self.assertNotIn('BASE_SET_VELOCITY_LIMIT VELOCITY={vmax|round}',body)

    def test_maintenance_does_not_replay_stale_velocity_fields(self):
        for name in ('CALIBRATE_PA','CALIBRATE_PA_SMOOTH'):
            body=self.r.cfg.get('gcode_macro '+name,'gcode')
            for key in ('ov_velocity','ov_min_cruise','ov_square_corner'):
                self.assertNotIn(key,body)

    def test_calibration_freeze_blocks_external_limit_set(self):
        self.r.f['active']=True;before=deepcopy(self.th)
        self.cmd('SET_VELOCITY_LIMIT VELOCITY=220 ACCEL=3000')
        self.assertEqual(before,self.th);self.assertEqual(0,self.s['live_accel_cap'])

if __name__=='__main__':unittest.main(verbosity=2)
