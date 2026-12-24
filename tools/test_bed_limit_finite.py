"""Bed bounds never pass infinity through to placement calculations."""
from pathlib import Path
import tempfile
import unittest
import r2_postproc as pp


class BedLimitsTest(unittest.TestCase):
    def test_rejects_nonfinite_bounds_and_accepts_real_custom_bed(self):
        with tempfile.TemporaryDirectory() as d:
            config = Path(d) / 'printer.cfg'
            def write(maximum):
                config.write_text('[gcode_macro _R2_CONFIG]\n'
                    'variable_bed_min_x: 3\nvariable_bed_max_x: %s\n'
                    'variable_bed_min_y: 4\nvariable_bed_max_y: 180\n' % maximum)
            write('inf')
            self.assertEqual((0., -3., 220., 217.), pp._bed_limits(str(config)))
            write('190')
            self.assertEqual((3., 4., 190., 180.), pp._bed_limits(str(config)))

if __name__ == '__main__': unittest.main()
