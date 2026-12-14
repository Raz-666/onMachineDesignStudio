#!/usr/bin/env python3
"""Offline regression tests for guarded Quality/Speed file fixes."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import r2_postproc as pp


class MotionFixSafety(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'model.gcode'

    def write(self, text):
        self.path.write_text(text, encoding='utf-8')
        return text

    def unchanged_on_error(self, fix, text):
        before = self.write(text)
        with self.assertRaises(ValueError):
            fix(str(self.path))
        self.assertEqual(self.path.read_text(), before)
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ['model.gcode'])

    def test_unsupported_modes_and_sequences_are_not_rewritten(self):
        cases = [
            (pp._quality_fix_file, 'G90\nM82\nG0 X0 Y0\nG1 X5 E1\n'),
            (pp._quality_fix_file, 'G91\nM83\nG0 X0 Y0\n'),
            (pp._quality_fix_file, 'G91\nM83\nG1 Z.2\nG90\nG0 X0 Y0\n'),
            (pp._quality_fix_file, 'G90\nM83\nG0 X0 Y0\nG92\n'),
            (pp._speed_fix_file, 'G90\nM83\nSTART_PRINT\nG0 X0 Y0\n'),
            (pp._quality_fix_file, 'G90\nM83\nG0 X0 Y0 Z.2\nG1 E-1\nG0 X2 Z.4\nG1 Z.2\nG1 E1\n'),
            (pp._quality_fix_file, 'G90\nM83\nG0 X0 Y0 Z.2\nG1 E-1\nG1 E-.5\nG1 E1.5\n'),
            (pp._quality_fix_file, 'G90\nM83\nG0 X0 Y0\nUNKNOWN_MACRO\n'),
            (pp._speed_fix_file, 'G90\nM83\nG0 X0 Y0\nG2 X10 Y0 I5 J0\n'),
            (pp._speed_fix_file, 'G90\nM83\nG0 X0 Y0\n;TYPE:Ironing\nG1 X2 Y2 E.1 F300\n;TYPE:Wall outer\nG1 X3 Y3 E.1\n'),
            (pp._speed_fix_file, 'G90\nM83\nG0 X0 Y0\n;TYPE:Ironing\nG1 X2 Y2 E.1 F300\n'),
        ]
        for fix, text in cases:
            with self.subTest(text=text):
                self.unchanged_on_error(fix, text)

    def test_endpoint_and_collinear_touches_are_conservative(self):
        self.assertTrue(pp._qf_segments_touch((0, 0), (2, 0), (2, 0), (2, 3)))
        self.assertTrue(pp._qf_segments_touch((0, 0), (2, 0), (1, 0), (3, 0)))
        self.assertTrue(pp._qf_segments_touch((0, 0), (2, 2), (0, 2), (2, 0)))
        self.assertFalse(pp._qf_segments_touch((0, 0), (2, 0), (0, 1), (2, 1)))

    def test_drop_keeps_modal_feed_and_comments(self):
        self.write('G90\nM83\nG0 X0 Y0 Z.2 F5000\n;TYPE:Wall outer\n'
                   'G1 X10 Y0 E.5 F1000\nG0 X20 Y10 F5000\n'
                   'G1 E-1 F2400\n; inside\nG1 Z.4 F600\n'
                   'G0 X30 Y10\nG1 Z.2 F700\nG1 E1 F2400\n'
                   'G1 X32 Y10 E.1\nPRINT_END\n')
        dropped, _, _, _ = pp._quality_fix_file(str(self.path))
        text = self.path.read_text()
        self.assertEqual(dropped, 1)
        self.assertIn('; inside\nG1 F600\nG0 X30 Y10\nG1 F700\n', text)
        self.assertIn('G1 F2400\nG1 X32 Y10 E.1', text)
        self.assertNotIn('E-1', text)

    def test_injection_restores_travel_and_following_feed(self):
        self.write('G90\nM83\nG0 X0 Y0 Z.2 F5000\n'
                   'G1 E-1 F2400\nG1 E1 F2400\n;TYPE:Wall outer\n'
                   'G1 X10 Y0 E.5 F1000\nG0 X10 Y5 F5000\n'
                   'G0 X5 Y-5\nG1 X6 Y-5 E.1\nPRINT_END\n')
        _, _, injected, _ = pp._quality_fix_file(str(self.path))
        text = self.path.read_text()
        self.assertGreaterEqual(injected, 1)
        self.assertIn('G1 E-1 F2400\nG1 F5000\nG0 X5 Y-5\n'
                      'G1 E1 F2400\nG1 F5000\n', text)

    def test_speed_ironing_restores_xy_feed_and_absolute_e(self):
        self.write('G90\nM82\nG92 E0\nG0 X0 Y0 F5000\nG1 X5 E2 F1200\n'
                   ';TYPE:Ironing\nG1 X8 Y8 E2.1 F300\n'
                   ';TYPE:Wall outer\nG0 X9 Y9 F5000\nG1 X10 E2.2\nPRINT_END\n')
        _, ironed = pp._speed_fix_file(str(self.path))
        text = self.path.read_text()
        self.assertEqual(ironed, 1)
        self.assertIn('G92 E2.1\n;TYPE:Wall outer\nG0 X9 Y9 F5000\n', text)
        self.assertNotIn('X8 Y8 E2.1', text)

    def test_travel_merge_preserves_signed_parameters_and_mode(self):
        self.write('G90\nM83\nG0 X0 Y0 F3000\nG0 X+12.5\nG0 Y-2 F+4500\n'
                   'G1 X20 Y-2 E.5 F1200\nPRINT_END\n')
        os.chmod(self.path, 0o644)
        merged, _ = pp._speed_fix_file(str(self.path))
        self.assertEqual(merged, 2)
        self.assertIn('G0 X+12.5 Y-2 F+4500\n', self.path.read_text())
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o644)

    def test_stale_source_refuses_to_publish(self):
        original = self.write('G90\nM83\nG0 X0 Y0 F3000\nG0 X2 Y2\nPRINT_END\n')
        real = pp._speed_fix_transform
        def racing(path, tmp, revision, digest):
            Path(path).write_text(original + '; external writer\n')
            return real(path, tmp, revision, digest)
        with mock.patch.object(pp, '_speed_fix_transform', side_effect=racing):
            with self.assertRaisesRegex(OSError, 'source changed'):
                pp._speed_fix_file(str(self.path))
        self.assertEqual(self.path.read_text(), original + '; external writer\n')
        self.assertEqual([p.name for p in self.path.parent.iterdir()], ['model.gcode'])


if __name__ == '__main__':
    unittest.main()
