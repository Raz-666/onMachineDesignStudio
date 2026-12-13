#!/usr/bin/env python3
"""Explicit in-job feature edits, using actual parser and macro bodies."""
import tempfile
import unittest
from test_release43_flow_sd import Rig

class FeatureLive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.r = Rig(self.tmp.name); self.s = self.r.p['gcode_macro _STATE']
        self.s.update(mode='printing', ignore_overrides=True, file_flow=100.0, g_speed_clean=100.0)
        self.r.stats.state='printing'
        self.r.p['gcode_move']['speed_factor']=1.0;self.r.p['gcode_move']['extrude_factor']=1.0
        self.sv = self.r.p['save_variables']['variables']
        self.sv.update(ovf_wallouter_on=True,ovf_wallouter_spd=45.,ovf_wallouter_acc=1700.,ovf_wallouter_flw=80.,ovf_wallouter_pa=.12,
                       ovf_wallinner_on=True,ovf_wallinner_spd=60.,ovf_accel_pct=250.,ov_accel_on=True,ov_accel=2700.,ov_flow_on=True,ov_flow=70.,ov_pa_on=True,ov_pa=.2)
        self.r.cmd('_SYNC_OV_FEAT\nM204 S900')
    def cmd(self,cmd): self.r.cmd(cmd)
    def speed(self): return self.r.p['gcode_move']['speed_factor']
    def flow(self): return self.r.p['gcode_move']['extrude_factor']
    def test_sliced_ignores_saved_but_explicit_edits_apply_and_restore(self):
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.assertEqual(1,self.speed());self.assertEqual(1,self.flow());self.assertEqual(900,self.r.p['toolhead']['max_accel'])
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_spd_wallouter VALUE=120')
        self.assertEqual(1.2,self.speed());self.assertEqual(1,self.flow());self.assertEqual(900,self.r.p['toolhead']['max_accel'])
        self.cmd('M220 S100');self.assertEqual(1.2,self.speed())
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_acc_wallouter VALUE=1800')
        self.assertEqual(1800,self.r.p['toolhead']['max_accel'])
        self.cmd('M204 S800');self.assertEqual(1800,self.r.p['toolhead']['max_accel'])
        self.cmd('SET_LIVE_ACCEL ACCEL=1500');self.assertEqual(1500,self.r.p['toolhead']['max_accel'])
        self.cmd('APPLY_TYPE TYPE=WALL-INNER')
        self.assertEqual(1,self.speed());self.assertEqual(1,self.flow());self.assertEqual(800,self.r.p['toolhead']['max_accel'])
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER');self.assertEqual(1.2,self.speed());self.assertEqual(1500,self.r.p['toolhead']['max_accel'])
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_on_wallouter VALUE=0')
        self.assertEqual(1,self.speed());self.assertEqual(800,self.r.p['toolhead']['max_accel'])
    def test_not_current_then_boundary_and_reset(self):
        self.cmd('APPLY_TYPE TYPE=WALL-INNER')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_flw_wallouter VALUE=115')
        self.assertEqual(1,self.flow())
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER');self.assertEqual(1.15,self.flow())
        self.cmd('M221 S90');self.assertEqual(1.04,self.flow())
        self.cmd('_LIVE_RESET');self.assertEqual({},self.s['live_features'])
    def test_feature_pa_restores_original_including_zero_and_file_update(self):
        self.r.p['extruder']['pressure_advance']=0.0
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_pa_wallouter VALUE=0.12')
        self.assertEqual(.12,self.r.p['extruder']['pressure_advance'])
        self.cmd('APPLY_TYPE TYPE=WALL-INNER')
        self.assertEqual(0,self.r.p['extruder']['pressure_advance'])
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_PRESSURE_ADVANCE ADVANCE=0.04')
        self.assertEqual(.12,self.r.p['extruder']['pressure_advance'])
        self.cmd('APPLY_TYPE TYPE=WALL-INNER')
        self.assertEqual(.04,self.r.p['extruder']['pressure_advance'])

    def test_feature_pa_file_updates_in_legacy_and_global_live_pin(self):
        self.s['ignore_overrides']=False
        self.r.p['extruder']['pressure_advance']=.03
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.assertEqual(.12,self.r.p['extruder']['pressure_advance'])
        self.cmd('SET_PRESSURE_ADVANCE ADVANCE=0.08')
        self.assertEqual(.12,self.r.p['extruder']['pressure_advance'])
        self.cmd('APPLY_TYPE TYPE=WALL-INNER')
        self.assertEqual(.2,self.r.p['extruder']['pressure_advance'])
        self.cmd('SET_LIVE_PRESSURE_ADVANCE VALUE=0.17')
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_PRESSURE_ADVANCE ADVANCE=0.06 SMOOTH_TIME=0.06')
        self.assertEqual(.17,self.r.p['extruder']['pressure_advance'])
        self.assertEqual(.06,self.r.p['extruder']['smooth_time'])

    def test_travel_and_unknown_restore_and_preserve_caps(self):
        self.cmd('APPLY_TYPE TYPE=TRAVEL')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_acc_travel VALUE=1900')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_spd_travel VALUE=110')
        self.assertEqual(1900,self.r.p['toolhead']['max_accel']);self.assertEqual(1.1,self.speed())
        self.cmd('M204 S700');self.assertEqual(1900,self.r.p['toolhead']['max_accel'])
        self.cmd('APPLY_TYPE TYPE=UNRECOGNIZED')
        self.assertEqual(700,self.r.p['toolhead']['max_accel']);self.assertEqual(1,self.speed())

    def test_observed_feature_wins_over_incomplete_file_inventory(self):
        self.s['absent_features']=['WALLOUTER']
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_spd_wallouter VALUE=125')
        self.assertEqual(1.25,self.speed())
        self.cmd('M220 S80');self.assertEqual(1.0,self.speed())
        self.cmd('M220 S100')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_on_wallouter VALUE=0')
        self.assertEqual(1,self.speed())

    def test_feature_updates_skip_redundant_persistent_enable_writes(self):
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.r.events.clear()
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_spd_wallouter VALUE=120')
        saves=[d['VARIABLE'] for name,d in self.r.events if name=='SAVE_VARIABLE']
        self.assertEqual(['ovf_wallouter_spd'],saves)
        self.assertEqual(1.2,self.speed())
        self.r.events.clear()
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_on_wallouter VALUE=1')
        self.assertFalse([d for name,d in self.r.events if name=='SAVE_VARIABLE'])
        self.assertEqual(1.2,self.speed())
        self.sv['ovf_wallinner_on']=False
        self.r.events.clear()
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_spd_wallinner VALUE=110')
        saves=[d['VARIABLE'] for name,d in self.r.events if name=='SAVE_VARIABLE']
        self.assertEqual(['ovf_wallinner_spd','ovf_wallinner_on'],saves)
        self.assertTrue(self.sv['ovf_wallinner_on'])

    def test_sliced_enable_does_not_import_stored_preprint_fields(self):
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_on_wallouter VALUE=1')
        self.assertEqual(1,self.speed());self.assertEqual(1,self.flow())
        self.assertEqual(900,self.r.p['toolhead']['max_accel'])
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_acc_wallouter VALUE=1800')
        self.cmd('SET_GLOBAL_ACCEL_PERCENT PERCENT=50')
        self.assertEqual(900,self.r.p['toolhead']['max_accel'])
        self.cmd('APPLY_TYPE TYPE=WALL-INNER\nAPPLY_TYPE TYPE=WALL-OUTER')
        self.assertEqual(900,self.r.p['toolhead']['max_accel'])

    def test_new_job_clears_live_edits_but_keeps_file_metadata(self):
        self.cmd('_FILE_INFO PA=0.037')
        self.cmd('SET_GLOBAL_SPEED PERCENT=130\nSET_FLOW_RATE PERCENT=120\nSET_LIVE_PRESSURE_ADVANCE VALUE=0.18')
        self.s['live_retraction']={'RETRACT_LENGTH':1.2};self.s['live_retract_on']=True
        self.cmd('_LIVE_RESET')
        self.assertEqual(.037,self.s['file_pa']);self.assertTrue(self.s['file_pa_known'])
        self.assertEqual(0,self.s['live_velocity']);self.assertEqual(0,self.s['global_flow'])
        self.assertEqual(-1,self.s['live_pa']);self.assertEqual(-1,self.s['live_pa_smooth'])
        self.assertEqual({},self.s['live_retraction']);self.assertFalse(self.s['live_retract_on'])
        self.cmd('_FILE_INFO_RESET\n_FILE_INFO PA=0')
        self.assertEqual(0,self.s['file_pa']);self.assertTrue(self.s['file_pa_known'])

    def test_ironing_control_uses_source_share_without_double_scaling(self):
        for sliced in (True,False):
            with self.subTest(sliced=sliced):
                self.cmd('_LIVE_RESET');self.s['mode']='printing';self.s['ignore_overrides']=sliced
                self.s['file_ironing_flow']=15;self.s['file_flow']=100
                self.sv['ov_flow_on']=False;self.cmd('_SYNC_OV_FEAT')
                self.cmd('APPLY_TYPE TYPE=IRONING')
                self.cmd('SET_LIVE_IRONING_FLOW PERCENT=20')
                self.assertEqual(1.33,self.flow())
                self.cmd('M221 S90');self.assertEqual(1.2,self.flow())
                self.cmd('APPLY_TYPE TYPE=WALL-INNER')
                self.assertEqual(.9,self.flow())

    def test_legacy_edits_apply_immediately(self):
        self.s['ignore_overrides']=False
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_OVERRIDE_VALUE NAME=feat_spd_wallouter VALUE=125')
        self.assertEqual(1.25,self.speed())

if __name__=='__main__': unittest.main(verbosity=2)
