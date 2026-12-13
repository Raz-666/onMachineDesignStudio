#!/usr/bin/env python3
"""Live accel validation and dispatch ordering with a reference G-code parser.

Native motion is a recorder/double, not a printer or hardware test.
"""
import tempfile
import unittest
from test_release43_flow_sd import Rig


class LiveAccelAtomic(unittest.TestCase):
    def test_invalid_values_do_not_touch_native_or_mirrors(self):
        for value in ('0', '-1', '0.1', 'nope', 'nan', 'inf', '-inf'):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as td:
                r = Rig(td)
                before = dict(r.p['gcode_macro _STATE'])
                r.cmd('SET_LIVE_ACCEL ACCEL=' + value)
                for key in ('live_accel', 'live_accel_cap', 'a_global', 'm204_last'):
                    self.assertEqual(before[key], r.p['gcode_macro _STATE'][key])
                self.assertFalse(any(n in ('SET_VELOCITY_LIMIT', 'SET_GCODE_VARIABLE') for n, _ in r.events))

    def test_native_before_mirrors_and_exact_integer(self):
        with tempfile.TemporaryDirectory() as td:
            r = Rig(td)
            r.cmd('SET_LIVE_ACCEL ACCEL=4000.6')
            events = [(n, d) for n, d in r.events if n in ('SET_VELOCITY_LIMIT', 'SET_GCODE_VARIABLE')]
            self.assertEqual('SET_VELOCITY_LIMIT', events[0][0])
            self.assertEqual('4001', events[0][1]['ACCEL'])
            self.assertEqual(4001, r.p['gcode_macro _STATE']['live_accel_cap'])
            self.assertEqual(0, r.p['gcode_macro _STATE']['live_accel'])

    def test_native_failure_leaves_mirrors_unchanged(self):
        with tempfile.TemporaryDirectory() as td:
            r = Rig(td)
            before = dict(r.p['gcode_macro _STATE'])
            def reject(_):
                raise r.g.error('injected native rejection before effect')
            r.register('BASE_SET_VELOCITY_LIMIT', reject, extended=True)
            with self.assertRaises(r.g.error):
                r.cmd('SET_LIVE_ACCEL ACCEL=4000')
            for key in ('live_accel', 'live_accel_cap', 'a_global', 'm204_last'):
                self.assertEqual(before[key], r.p['gcode_macro _STATE'][key])


if __name__ == '__main__':
    unittest.main(verbosity=2)
