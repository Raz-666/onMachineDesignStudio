"""Generated output recognition and strict per-plate browser coverage."""
import os
from pathlib import Path
import tempfile
import unittest

import r2_postproc as pp
from r2_output_names import insert_marker, b_suffix


class GeneratedIndexCoverage(unittest.TestCase):
    def test_every_short_output_family_and_chain(self):
        rows = ['Twist/Vase-Tm45.gcode', 'Labels/Hello-Labels2.gcode',
                'Labels/Hello-Stamp1.gcode', 'Labels/Hello-Handle.gcode',
                'FileFix/a-FixQuality.gcode', 'optimized/a-Opt.gcode',
                'Toolchain/a-S100-Tm30.gcode', 'Toolchain/a-FixSpeed.gcode']
        for rel in rows:
            self.assertTrue(pp._is_new_gen_path(rel), rel)
        for rel in ['Other/a-Tm45.gcode','Toolchain/a-NotAMarker.gcode',
                    'Labels/a-Stamp1.obj.gcode', 'Twist/a-Tm45.stl.gcode']:
            self.assertFalse(pp._is_new_gen_path(rel), rel)
        self.assertEqual('Hello-T45-Stamp1B',
                         insert_marker(b_suffix('Hello-Stamp1.gcode'), 'T45'))

    def test_strict_plate_discovery_and_symlink_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rel = ('Bricks/Teileplan-' + 'a'*32 + '/Platte-00001/Bricks/'
                   'OriginalGcode-V0001/V0001_Bricks_C100_P123456.gcode')
            output = root / rel
            output.parent.mkdir(parents=True)
            output.write_text('; plate\n')
            self.assertGreater(len(rel), 110)
            self.assertTrue(pp._is_new_gen_path(rel))
            self.assertIn(rel, pp._waiting_generated_files(d))
            self.assertEqual(str(output), pp._generated_delete_path(d, rel))
            old = root / 'Bricks' / ('Teileplan-' + 'b'*32)
            old.symlink_to(root / 'Bricks' / ('Teileplan-' + 'a'*32), target_is_directory=True)
            bad = rel.replace('a'*32, 'b'*32)
            self.assertNotIn(bad, pp._waiting_generated_files(d))
            with self.assertRaises(ValueError): pp._generated_delete_path(d, bad)
            with self.assertRaises(ValueError): pp._generated_delete_path(d, '../outside.gcode')
            output.unlink()
            output.symlink_to('/etc/passwd')
            with self.assertRaises(ValueError): pp._generated_delete_path(d, rel)


if __name__ == '__main__': unittest.main()
