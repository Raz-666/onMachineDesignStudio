#!/usr/bin/env python3
"""Confirmed cancel heater safety on the real macro/parser path."""
import tempfile
import unittest
from test_release43_flow_sd import Rig

class CancelSafety(unittest.TestCase):
    def test_confirmed_cancel_after_pause_turns_heaters_off_before_native_failure(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);s=r.p['gcode_macro _STATE']
            r.stats.state='paused';s.update(mode='paused',cancel_armed=True)
            r.p['extruder']['target']=210;r.p['heater_bed']['target']=60
            def fail(_):
                self.assertEqual(0,r.p['extruder']['target'])
                self.assertEqual(0,r.p['heater_bed']['target'])
                raise r.g.error('injected native cancel failure')
            r.register('CANCEL_PRINT_BASE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('CANCEL_PRINT')
            self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
            self.assertNotEqual('idle',s['mode'])

if __name__=='__main__':unittest.main(verbosity=2)
