#!/usr/bin/env python3
"""Offline priority and cross-process archive regressions; no real devices."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import tempfile
import unittest

from r2_job_service import OriginalArchive
from test_release43_flow_sd import Rig


def preserve_one(pair):
    root, name = pair
    return OriginalArchive(root).preserve(name)['rel_path']


class ArchiveConcurrency(unittest.TestCase):
    def test_processes_do_not_lose_manifest_entries(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            names = ['item%02d.gcode' % n for n in range(24)]
            for name in names:
                (root / name).write_text('G1 X%s\n' % name[4:6])
            with ProcessPoolExecutor(max_workers=6) as pool:
                self.assertEqual(set(names), set(pool.map(preserve_one, [(td, n) for n in names])))
            archive = OriginalArchive(td)
            self.assertEqual({'ok': True, 'checked': len(names), 'errors': []}, archive.verify())
            for name in names:
                target = root / ('restored-' + name)
                archive.restore(name, target)
                self.assertEqual((root / name).read_bytes(), target.read_bytes())

    def test_symlink_lock_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); (root / 'a.gcode').write_text('G1 X1\n')
            archive = OriginalArchive(root); archive.archive_dir.mkdir()
            (archive.archive_dir / '.lock').symlink_to(root / 'a.gcode')
            with self.assertRaises(OSError):
                archive.preserve('a.gcode')
            self.assertEqual('G1 X1\n', (root / 'a.gcode').read_text())


class LivePriority(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.r = Rig(self.tmp.name)
        self.r.register('NOTIFY', lambda command: None, extended=True)
        self.s = self.r.p['gcode_macro _STATE']
        self.s['mode'] = 'printing'; self.s['layer'] = 4
        self.r.stats.state = 'printing'; self.r.stats.filename = 'normal.gcode'

    def test_pa_and_smooth_pins_win_over_file_and_features_in_as_sliced(self):
        self.s['ignore_overrides'] = True
        self.r.cmd('SET_LIVE_PRESSURE_ADVANCE VALUE=0\nSET_LIVE_PA_SMOOTH TIME=0.08')
        self.r.cmd('SET_PRESSURE_ADVANCE ADVANCE=0.15 SMOOTH_TIME=0.03\n_SET_PA ADVANCE=0.12')
        self.assertEqual(0, self.r.p['extruder']['pressure_advance'])
        self.assertEqual(0.08, self.r.p['extruder']['smooth_time'])
        self.assertEqual(0.15, self.s['file_pa'])
        self.r.cmd('RELEASE_LIVE_PA FIELD=ADVANCE\nSET_PRESSURE_ADVANCE ADVANCE=0.11 SMOOTH_TIME=0.04')
        self.assertEqual(0.11, self.r.p['extruder']['pressure_advance'])
        self.assertEqual(0.08, self.r.p['extruder']['smooth_time'])
        self.r.cmd('RELEASE_LIVE_PA FIELD=ALL\nSET_PRESSURE_ADVANCE SMOOTH_TIME=0.05')
        self.assertEqual(0.05, self.r.p['extruder']['smooth_time'])

    def test_invalid_pa_and_calibration_do_not_mutate(self):
        old = dict(self.r.p['extruder'])
        self.r.cmd('SET_LIVE_PRESSURE_ADVANCE VALUE=nan\nSET_LIVE_PA_SMOOTH TIME=inf')
        self.assertEqual(old, self.r.p['extruder'])
        self.r.stats.filename = 'PA/PA-V01.gcode'
        self.r.cmd('SET_LIVE_PRESSURE_ADVANCE VALUE=0.2\nSET_LIVE_PA_SMOOTH TIME=0.1')
        self.assertEqual(-1, self.s['live_pa']); self.assertEqual(-1, self.s['live_pa_smooth'])
        self.assertEqual(old, self.r.p['extruder'])

    def test_flow_live_pin_and_current_feature_are_not_lost_to_file_m221(self):
        self.s['current_type'] = 'WALL-OUTER'
        self.r.p['save_variables']['variables'].update(ovf_wallouter_on=True, ovf_wallouter_flw=80)
        self.r.cmd('SET_FLOW_RATE PERCENT=110')
        self.assertAlmostEqual(0.88, self.r.p['gcode_move']['extrude_factor'])
        self.r.cmd('M221 S70')
        self.assertAlmostEqual(0.88, self.r.p['gcode_move']['extrude_factor'])
        self.s['ignore_overrides'] = True
        self.r.cmd('M221 S70')
        self.assertAlmostEqual(1.1, self.r.p['gcode_move']['extrude_factor'])

    def test_invalid_override_has_no_save(self):
        before = dict(self.r.p['save_variables']['variables'])
        self.r.cmd('SET_OVERRIDE_VALUE NAME=flow VALUE=nan\nSET_OVERRIDE_VALUE NAME=feat_fake_wallouter VALUE=1')
        self.assertEqual(before, self.r.p['save_variables']['variables'])


if __name__ == '__main__':
    unittest.main()
