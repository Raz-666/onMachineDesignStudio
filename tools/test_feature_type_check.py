import unittest
from feature_type_check import extruded_feature_types


class FeatureTypeCheckTests(unittest.TestCase):
    def test_empty_marker_is_not_a_printed_feature(self):
        lines = ['G90', 'M83', 'G0 X1 Y1', ';TYPE:Bridge',
                 'G1 X2 Y2', ';TYPE:Outer wall', 'G1 X3 Y2 E0.1']
        self.assertEqual({'WALL-OUTER'}, extruded_feature_types(
            lines, {'bridge': 'BRIDGE', 'outer wall': 'WALL-OUTER'}))

    def test_real_extrusion_and_absolute_retraction(self):
        lines = ['G90', 'M82', 'G0 X0 Y0', ';TYPE:Bridge',
                 'G1 X1 Y0 E1', 'G1 X2 Y0 E0.8',
                 ';TYPE:unknown', 'G1 X3 Y0 E1.2']
        self.assertEqual({'BRIDGE', 'CUSTOM'}, extruded_feature_types(
            lines, {'bridge': 'BRIDGE'}))

    def test_unknown_start_is_conservatively_counted(self):
        self.assertEqual({'BRIDGE'}, extruded_feature_types(
            ['M83', ';TYPE:Bridge', 'G1 X10 Y10 E1'], {'bridge': 'BRIDGE'}))


if __name__ == '__main__':
    unittest.main()
