#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A38-11: unit tests for the real-slicer ground-truth tool.

The MAN_V3 pins are a REGRESSION record of the measured state (A38-11,
2026-12-25), not a quality target. A future change that moves them must be
justified in docs-notes/REALE-GROUND-TRUTH-A38-11.md.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_real_ground_truth as gt  # noqa: E402


class GateAndExtraction(unittest.TestCase):
    def test_sparse_tags_are_not_scorable(self):
        for name in ('bigrose_020mm', 'rose_215c_pla'):
            rec = gt.score_file(name)
            self.assertFalse(rec['scorable'], name)
            self.assertIn('too sparse', rec['reason'])

    def test_extrusion_labels_follow_slicer_tags(self):
        lines = [';TYPE:Outer wall', 'G1 X10 Y0 E0.5', 'G1 X10 Y10 E1.0',
                 ';TYPE:Solid infill', 'G1 X0 Y10 E1.5',
                 'G0 X0 Y0', 'G1 Z0.2 E-0.8']
        got = gt.extruding_moves(lines, tagged=True)
        self.assertEqual([lab for _, lab in got],
                         ['WALL-OUTER', 'WALL-OUTER', 'INFILL-SOLID'])

    def test_absolute_extrusion_uses_deltas(self):
        lines = ['M82', ';TYPE:Outer wall', 'G1 X1 E1.0', 'G1 X2 E2.0']
        self.assertEqual(len(gt.extruding_moves(lines, tagged=True)), 2)

    def test_per_feature_counts(self):
        from collections import Counter
        conf = Counter({('WALL-OUTER', 'WALL-OUTER'): 3,
                        ('WALL-OUTER', 'INFILL-SPARSE'): 1,
                        ('SUPPORT', 'WALL-OUTER'): 2})
        pf = gt.per_feature(conf)
        self.assertEqual(pf['WALL-OUTER']['tp'], 3)
        self.assertEqual(pf['WALL-OUTER']['fp'], 2)
        self.assertEqual(pf['WALL-OUTER']['recall'], 0.75)


class MeasuredPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rec = gt.score_file('MAN_V3')

    def test_man_v3_is_scorable_and_complete(self):
        self.assertTrue(self.rec['scorable'])
        self.assertEqual(self.rec['moves_truth'], self.rec['moves_got'])

    def test_man_v3_wall_outer_precision_pin(self):
        # history: 0.258 (silent inheritance) -> 0.257 (unclassified now CUSTOM)
        # -> 0.259 (derived APPLY_TYPE placed before its first extruding line)
        # -> 0.240 (R282: derived labels now come from gcode_features; the
        #    move-exact score of this file rose 23.2 % -> 28.8 %, the WALL-OUTER
        #    precision alone fell - a deliberate trade-off, see
        #    docs-notes/FEATURE-ERKENNUNG-GCODE-FEATURES-2026-12-27.md)
        self.assertAlmostEqual(self.rec['per_feature']['WALL-OUTER']['precision'],
                               0.240, places=3)

    def test_man_v3_support_is_mislabelled_as_walls(self):
        conf = self.rec['confusion']
        self.assertGreater(conf.get('SUPPORT -> WALL-OUTER', 0), 90000)


class CorpusManifest(unittest.TestCase):
    def test_manifest_entries_are_complete(self):
        import json
        path = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), 'docs-notes', 'KORPUS-A38-11.json')
        with open(path, encoding='utf-8') as fh:
            files = json.load(fh)['files']
        self.assertEqual(len(files), 14)
        for e in files:
            self.assertEqual(len(e['sha256']), 64, e['file'])
            self.assertTrue(e['api'].startswith('https://api.github.com/'), e['file'])
            self.assertGreater(e['type_tags'], 0, e['file'])

    def test_pooling_adds_counts(self):
        from collections import Counter
        r1 = {'scorable': True, 'confusion': {'WALL-OUTER -> WALL-OUTER': 2}}
        r2 = {'scorable': True, 'confusion': {'WALL-OUTER -> WALL-OUTER': 1,
                                              'SUPPORT -> WALL-OUTER': 1}}
        r3 = {'scorable': False, 'confusion': {'WALL-OUTER -> WALL-OUTER': 99}}
        pooled = gt.pool([r1, r2, r3])
        self.assertEqual(pooled['WALL-OUTER']['tp'], 3)
        self.assertEqual(pooled['WALL-OUTER']['fp'], 1)


if __name__ == '__main__':
    unittest.main()
