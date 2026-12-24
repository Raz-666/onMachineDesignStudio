#!/usr/bin/env python3
"""Acceleration policy through the pinned G-code parser and simulated devices.

No movement, MCU, installed-firmware, or hardware limit is verified here.
"""
import tempfile
import unittest
from test_release43_flow_sd import Rig


class AccelPriority(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Rig(self.tmp.name)
        self.s = self.r.p['gcode_macro _STATE']
        self.s.update(mode='printing', ignore_overrides=False)
        self.r.stats.state = 'printing'
        # Match the pinned Klipper M204 S / P+T rules, with a simulated toolhead.
        def native(c):
            accel = c.get_float('S', None, above=0.)
            if accel is None:
                p = c.get_float('P', None, above=0.)
                t = c.get_float('T', None, above=0.)
                if p is None or t is None:
                    return
                accel = min(p, t)
            self.r.events.append(('M99204', dict(c.get_command_parameters())))
            self.r.p['toolhead']['max_accel'] = accel
        self.r.register('M99204', native)

    def cmd(self, cmd):
        self.r.cmd(cmd)
        return self.r.p['toolhead']['max_accel']

    def features(self):
        sv = self.r.p['save_variables']['variables']
        sv.update(ovf_wallouter_on=True, ovf_wallouter_acc=8000.,
                  ovf_travel_on=True, ovf_travel_acc=7000., ovf_accel_pct=100.)
        self.cmd('_SYNC_OV_FEAT')

    def test_base_feature_cap_travel_and_file_sequences(self):
        self.features()
        self.assertEqual(4000, self.cmd('SET_GLOBAL_ACCEL ACCEL=4000'))
        self.assertEqual(8000, self.cmd('APPLY_TYPE TYPE=WALL-OUTER'))
        self.assertEqual(8000, self.cmd('M204 S900'))
        self.assertEqual(5000, self.cmd('SET_LIVE_ACCEL ACCEL=5000'))
        self.assertEqual(5000, self.cmd('M204 S900'))
        self.assertEqual(5000, self.cmd('APPLY_TYPE TYPE=Travel'))
        self.assertEqual(5000, self.cmd('M204 P2000 T3000'))
        self.assertEqual(4000, self.cmd('APPLY_TYPE TYPE=UNKNOWN'))
        self.assertEqual(4000, self.cmd('M204 S900'))
        self.assertEqual(5000, self.cmd('APPLY_TYPE TYPE=WALL-OUTER'))
        self.assertEqual(5000, self.cmd('SET_GLOBAL_ACCEL ACCEL=3000'))
        self.assertEqual(8000, self.s['feat_acc_active'])
        self.assertEqual(3000, self.cmd('APPLY_TYPE TYPE=UNKNOWN'))

    def test_cap_does_not_raise_lower_file_and_release_is_not_a_setter(self):
        self.assertEqual(1500, self.cmd('M204 S1500'))
        self.assertEqual(1500, self.cmd('SET_LIVE_ACCEL ACCEL=6000'))
        self.assertEqual(1500, self.cmd('M204 S1500'))
        self.assertEqual(6000, self.cmd('M204 S9000'))
        self.r.events.clear()
        self.assertEqual(6000, self.cmd('RELEASE_LIVE_ACCEL_CAP'))
        self.assertFalse(any(n in ('M99204', 'SET_VELOCITY_LIMIT') for n, _ in self.r.events))
        self.assertEqual(9000, self.cmd('M204 S9000'))

    def test_pct_updates_feature_mirror_and_later_feature_boundary(self):
        self.features()
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_LIVE_ACCEL ACCEL=5000')
        self.assertEqual(4000, self.cmd('SET_GLOBAL_ACCEL_PERCENT PERCENT=50'))
        self.assertEqual(4000, self.s['feat_acc_active'])
        self.assertEqual(4000, self.cmd('M204 S9000'))
        self.assertEqual(5000, self.cmd('SET_GLOBAL_ACCEL_PERCENT PERCENT=150'))
        self.assertEqual(12000, self.s['feat_acc_active'])
        self.assertEqual(5000, self.cmd('APPLY_TYPE TYPE=WALL-OUTER'))
        self.assertEqual(12000, self.s['feat_acc_active'])

    def test_scientific_notation_does_not_break_traditional_parser(self):
        self.assertAlmostEqual(0.00000001, self.cmd('_ACCEL_SET VALUE=0.00000001'))
        self.assertAlmostEqual(0.00000002, self.cmd('M204 S0.00000002'))
        self.assertEqual(0.00000002, self.s['m204_last'])

    def test_rounded_percent_and_raising_cap(self):
        self.features()
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.cmd('SET_LIVE_ACCEL ACCEL=3000')
        self.assertEqual(3000, self.cmd('SET_GLOBAL_ACCEL_PERCENT PERCENT=150.04'))
        self.assertEqual(150.0, self.r.p['save_variables']['variables']['ovf_accel_pct'])
        self.assertEqual(12000, self.s['feat_acc_active'])
        self.assertEqual(3000, self.cmd('SET_LIVE_ACCEL ACCEL=6000'))
        self.assertEqual(6000, self.cmd('M204 S300'))

    def test_as_sliced_live_base_and_cap_apply_but_feature_does_not(self):
        self.features()
        self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.s['ignore_overrides'] = True
        self.assertEqual(3500, self.cmd('SET_GLOBAL_ACCEL ACCEL=3500'))
        self.assertEqual(3500, self.cmd('M204 S900'))
        self.assertEqual(2000, self.cmd('SET_LIVE_ACCEL ACCEL=2000'))
        self.assertEqual(2000, self.cmd('M204 P8000 T6000'))

    def test_file_forms_and_real_status_prevent_stale_dedupe(self):
        self.assertEqual(1200, self.cmd('M204 P2000 T1200'))
        self.assertEqual(901.25, self.cmd('M204 S901.25 P3 T4'))
        self.cmd('SET_VELOCITY_LIMIT ACCEL=3300')
        self.assertEqual(901.25, self.cmd('M204 S901.25'))
        with self.assertRaises(self.r.g.error):
            self.cmd('M204 S-1')
        self.assertEqual(901.25, self.r.p['toolhead']['max_accel'])
        self.assertEqual(901.25, self.cmd('M204 P1000'))  # native no-op

    def test_feature_exit_restores_last_file_and_travel_scales(self):
        self.features()
        self.assertEqual(1300, self.cmd('M204 S1300'))
        self.assertEqual(8000, self.cmd('APPLY_TYPE TYPE=WALL-OUTER'))
        self.assertEqual(1300, self.cmd('APPLY_TYPE TYPE=UNKNOWN'))
        self.assertEqual(7000, self.cmd('APPLY_TYPE TYPE=Travel'))
        self.assertEqual(3500, self.cmd('SET_GLOBAL_ACCEL_PERCENT PERCENT=50'))
        self.assertEqual(3500, self.cmd('APPLY_TYPE TYPE=Travel'))
        self.assertEqual(1300, self.cmd('APPLY_TYPE TYPE=UNKNOWN'))

    def test_reset_and_nonfinite_file_values(self):
        self.cmd('SET_GLOBAL_ACCEL ACCEL=3000')
        self.cmd('SET_LIVE_ACCEL ACCEL=2000')
        # Traditional G-code tokenization splits letters in nan/inf; these may
        # be native no-ops or errors, but must not alter the current value.
        for value in ('nan', 'inf', '-inf'):
            try: self.cmd('M204 S' + value)
            except self.r.g.error: pass
            self.assertEqual(2000, self.r.p['toolhead']['max_accel'])
        self.assertEqual(2000, self.r.p['toolhead']['max_accel'])
        self.cmd('_LIVE_RESET')
        self.assertEqual(2000, self.s['live_accel_cap'])  # machine cap survives print reset
        self.assertEqual(0, self.s['live_accel'])
        self.assertEqual(0, self.s['m204_file_current'])

    def test_native_rejection_does_not_commit_base_cap_or_feature(self):
        self.features()
        old = dict(self.s)
        def reject(_): raise self.r.g.error('injected rejection before effect')
        self.r.register('M99204', reject)
        with self.assertRaises(self.r.g.error): self.cmd('SET_GLOBAL_ACCEL ACCEL=4000')
        for k in ('live_accel', 'a_global', 'm204_last'): self.assertEqual(old[k], self.s[k])
        with self.assertRaises(self.r.g.error): self.cmd('APPLY_TYPE TYPE=WALL-OUTER')
        self.assertEqual(old['feat_acc_active'], self.s['feat_acc_active'])
        self.r.register('BASE_SET_VELOCITY_LIMIT', reject, extended=True)
        with self.assertRaises(self.r.g.error): self.cmd('SET_LIVE_ACCEL ACCEL=2000')
        self.assertEqual(old['live_accel_cap'], self.s['live_accel_cap'])

    def test_invalid_and_calibration_guard(self):
        for command in ('SET_GLOBAL_ACCEL', 'SET_LIVE_ACCEL'):
            for value in ('0', '-1', '0.1', 'bad', 'nan', 'inf'):
                self.r.events.clear()
                self.cmd(f'{command} ACCEL={value}')
                self.assertFalse(any(n in ('M99204', 'SET_VELOCITY_LIMIT', 'SET_GCODE_VARIABLE') for n, _ in self.r.events), (command, value))
        self.r.stats.filename = 'PA/PA-V123.gcode'
        self.r.events.clear()
        for command in ('SET_GLOBAL_ACCEL ACCEL=5000', 'SET_LIVE_ACCEL ACCEL=3000',
                        'SET_GLOBAL_ACCEL_PERCENT PERCENT=150', 'RELEASE_LIVE_ACCEL_CAP'):
            self.cmd(command)
        self.assertFalse(any(n in ('M99204', 'SET_VELOCITY_LIMIT', 'SET_GCODE_VARIABLE', 'SAVE_VARIABLE') for n, _ in self.r.events))


if __name__ == '__main__': unittest.main(verbosity=2)
