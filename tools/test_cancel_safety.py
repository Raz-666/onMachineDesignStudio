#!/usr/bin/env python3
"""Confirmed cancel heater safety on the real macro/parser path."""
import tempfile
from pathlib import Path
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

    def test_confirmed_cancel_closes_inactive_sd_after_homing_failure(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);s=r.p['gcode_macro _STATE']
            file=Path(d,'held.gcode');file.write_text('G1 X1\n')
            r.sd.current_file=file.open();r.stats.state='paused'
            s.update(mode='homing',cancel_armed=False)
            r.p['extruder']['target']=200;r.p['heater_bed']['target']=50
            for name in ('NOTIFY','_FEAT_TUNING_RESTORE','_RESTORE_IDLE_TIMEOUT','_PRINT_CLEANUP','SET_FILAMENT_SENSOR'):
                r.register(name,lambda c:None,extended=True)
            r.register('G4',lambda c:None)
            try:
                # Native pause_resume does not think SD was paused; native
                # CANCEL_PRINT can return while current_file is still open.
                self.assertFalse(r.pause.sd_paused)
                r.cmd('CANCEL_PRINT')
                self.assertIsNotNone(r.sd.current_file)
                self.assertTrue(s['cancel_armed'])
                r.cmd('CANCEL_PRINT')
                self.assertIsNone(r.sd.current_file)
                self.assertEqual('idle',s['mode'])
                self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                self.assertEqual([],r.moves)
            finally:
                if r.sd.current_file:r.sd.current_file.close()

    def test_confirmed_cancel_does_not_claim_idle_if_reset_does_not_release(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);s=r.p['gcode_macro _STATE']
            file=Path(d,'held.gcode');file.write_text('G1 X1\n')
            r.sd.current_file=file.open();r.stats.state='paused'
            s.update(mode='paused',cancel_armed=True)
            r.p['extruder']['target']=200;r.p['heater_bed']['target']=50
            r.register('CANCEL_PRINT_BASE',lambda c:None,extended=True)
            r.register('SDCARD_RESET_FILE',lambda c:None,extended=True)
            try:
                r.cmd('CANCEL_PRINT')
                self.assertEqual('paused',s['mode'])
                self.assertIsNotNone(r.sd.current_file)
                self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                self.assertEqual([],r.moves)
            finally:
                if r.sd.current_file:r.sd.current_file.close()

if __name__=='__main__':unittest.main(verbosity=2)
