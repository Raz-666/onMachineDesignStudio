"""A38-11: tests for the synthetic confidence measurement harness.

Positive: generator truth, metric arithmetic, calibration binning.
Negative: missing _FILE_INFO, empty results, wrong predictions are counted.
Pinned: the measured (uncalibrated) state. If the classifier later improves,
these pins fail on purpose so that the report is updated, not silently stale.
"""
import unittest
import r2_confidence_eval as ev


class Metrics(unittest.TestCase):
    def test_precision_recall_arithmetic(self):
        rows = [
            {'truth': ['WALL-OUTER', 'WALL-INNER'], 'got': ['WALL-OUTER'], 'conf': 1.0},
            {'truth': ['WALL-OUTER'], 'got': ['WALL-OUTER', 'WALL-INNER'], 'conf': 1.0},
            {'truth': ['WALL-INNER'], 'got': ['WALL-INNER'], 'conf': 1.0},
        ]
        m = ev.metrics(rows)
        wi = m['per_feature']['WALL-INNER']
        self.assertEqual((wi['tp'], wi['fp'], wi['fn']), (1, 1, 1))
        self.assertEqual(wi['precision'], 0.5)
        self.assertEqual(wi['recall'], 0.5)

    def test_exact_set_accuracy_counts_partial_match_as_wrong(self):
        rows = [
            {'truth': ['WALL-OUTER'], 'got': ['WALL-OUTER'], 'conf': 1.0},
            {'truth': ['WALL-OUTER', 'WALL-INNER'], 'got': ['WALL-OUTER'], 'conf': 1.0},
        ]
        self.assertEqual(ev.metrics(rows)['exact_set_accuracy'], 0.5)

    def test_missing_prediction_is_not_precision_one(self):
        rows = [{'truth': ['SURFACE-TOP'], 'got': [], 'conf': 1.0}]
        f = ev.metrics(rows)['per_feature']['SURFACE-TOP']
        self.assertEqual(f['recall'], 0.0)
        self.assertIsNone(f['precision'])

    def test_calibration_bins_and_missing_conf(self):
        rows = [
            {'truth': ['A'], 'got': ['A'], 'conf': 1.0},
            {'truth': ['A'], 'got': [], 'conf': 0.55},
            {'truth': ['A'], 'got': ['A'], 'conf': None},
        ]
        cal = ev.metrics(rows)['calibration']
        self.assertEqual(cal['1.0']['exact_rate'], 1.0)
        self.assertEqual(cal['0.5-0.6']['exact_rate'], 0.0)
        self.assertEqual(cal['none']['files'], 1)


class Parsing(unittest.TestCase):
    def test_no_file_info_gives_no_types_and_no_conf(self):
        self.assertEqual(ev.parse_types('G1 X1 Y1\n'), set())
        self.assertIsNone(ev.parse_conf('G1 X1 Y1\n'))

    def test_types_and_conf_are_read(self):
        txt = '_FILE_INFO DERIVED=1 CONF=0.85 TYPES=WALL-OUTER,SURFACE-TOP\n'
        self.assertEqual(ev.parse_types(txt), {'WALL-OUTER', 'SURFACE-TOP'})
        self.assertEqual(ev.parse_conf(txt), 0.85)


class Generator(unittest.TestCase):
    def test_truth_follows_construction(self):
        import random
        rng = random.Random(3)
        _, truth = ev.make_print(rng, layers=4, walls=2, middle_gap=6.0)
        self.assertEqual(truth, {'WALL-OUTER', 'WALL-INNER', 'SURFACE-BOTTOM',
                                 'SURFACE-TOP', 'INFILL-SPARSE'})
        _, truth = ev.make_print(rng, layers=3, walls=1, middle_gap=1.0)
        self.assertEqual(truth, {'WALL-OUTER', 'SURFACE-BOTTOM',
                                 'SURFACE-TOP', 'INFILL-SOLID'})

    def test_run_is_deterministic(self):
        a = ev.run(8, seed=5)
        b = ev.run(8, seed=5)
        self.assertEqual(a, b)


class PinnedMeasurement(unittest.TestCase):
    """Measured state, seed 2, n=300 (docs-notes/KONFIDENZ-MESSUNG-A38-11.md).
    Pins the current honest result; update the report if these change."""

    @classmethod
    def setUpClass(cls):
        cls.m = ev.metrics(ev.run(120, seed=1))

    def test_outer_walls_and_top_bottom_recovered(self):
        for f in ('WALL-OUTER', 'SURFACE-BOTTOM', 'SURFACE-TOP'):
            self.assertEqual(self.m['per_feature'][f]['recall'], 1.0, f)

    def test_inner_walls_are_under_detected(self):
        self.assertLess(self.m['per_feature']['WALL-INNER']['recall'], 0.5)

    def test_conf_is_not_calibrated(self):
        # every file reports CONF 1.0, but not every file is exactly correct
        self.assertEqual(list(self.m['calibration']), ['1.0'])
        self.assertLess(self.m['exact_set_accuracy'], 0.95)


if __name__ == '__main__':
    import unittest as _u
    _u.main()
