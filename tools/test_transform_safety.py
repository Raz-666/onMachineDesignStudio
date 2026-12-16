"""Independent offline motion, identity and publication regressions."""
import json
import math
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
import r2_transform_safety as safety


class Transforms(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src = self.root / 'source.gcode'
        self.out = self.root / 'out'
        self.out.mkdir()

    def source(self, text):
        self.src.write_text(text, encoding='utf8')
        return str(self.src)

    def transform(self, name, src=None, **kwargs):
        fn = getattr(pp, 'apply_' + name)
        if name == 'scale': kwargs.setdefault('sx', 1.5)
        if name == 'twist': kwargs.setdefault('deg', 90)
        return fn(src or str(self.src), out_dir=str(self.out), **kwargs)

    @staticmethod
    def definition(text, name='A'):
        line = next(x for x in text.splitlines() if x.startswith('EXCLUDE_OBJECT_DEFINE NAME='+name+' '))
        p = json.loads(re.search(r'POLYGON=(\[.*?\]\])', line).group(1))
        c = tuple(map(float, re.search(r'CENTER=([-\d.]+),([-\d.]+)', line).groups()))
        return c, p, line

    def test_scale_y_only_feed_absolute_e_and_retract(self):
        self.source('G90\nM82\nG92 E0\nG1 X0 Y0 Z0.2 F6000\nG1 Y10 E1 F1200 ;wall\nG1 E0.5 F1800\nG1 X10 E1.5 F900\n')
        out, info = self.transform('scale', sx=2, sy=1)
        text = Path(out).read_text()
        self.assertEqual(info['old_size'], (10., 10.))
        self.assertIn('G1 X100.000 Y115.000 E2.00000 F1200 ;wall', text)
        self.assertIn('G1 E1.50000 F1800', text)
        self.assertIn('G1 X120.000 Y115.000 E3.00000 F900', text)

    def test_anisotropic_diagonal_uses_area_not_skewed_normal_length(self):
        self.source('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 Y10 E1 F900\n')
        out, _ = self.transform('scale', sx=2, sy=1)
        # Matrix diag(2,1) maps ANY planar patch to twice its area.
        self.assertIn('E2.00000 F900', Path(out).read_text())

    def test_taper_partial_xy_repositions_other_axis_at_new_height(self):
        self.source('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 Y0 E1\nG1 Z1.2\nG1 Y10 E1\n')
        out, _ = self.transform('scale', sx=1, sy=1, sxt=2, syt=1)
        self.assertIn('G1 X120.000 Y115.000 E2.00000', Path(out).read_text())

    def test_chain_preserves_object_identity(self):
        self.source('EXCLUDE_OBJECT_DEFINE NAME=A CENTER=5,5 POLYGON=[[0,0],[10,0],[10,10],[0,10]]\n'
                    'G90\nM83\nG1 X0 Y0 Z0.2\nEXCLUDE_OBJECT_START NAME=A\n'
                    'G1 X0 Y0 F5000\nG1 X10 Y0 E1\nG1 Y10 E1\nG1 Z1.2\n'
                    'G1 X0 Y10 E1\nEXCLUDE_OBJECT_END NAME=A\n')
        a, _ = self.transform('mirror', obj='A')
        b, _ = self.transform('scale', src=a, sx=1.5, sy=1)
        c, _ = self.transform('twist', src=b)
        text = Path(c).read_text()
        self.assertIn('EXCLUDE_OBJECT_START NAME=A', text)
        self.assertIn('EXCLUDE_OBJECT_END NAME=A', text)
        center, polygon, _ = self.definition(text)
        self.assertEqual(center, (110,110))
        self.assertEqual(len(polygon), 4)

    def test_twist_partial_xy_rotates_both_coordinates(self):
        self.source('G90\nM83\nG1 X0 Y0 Z0.2 F5000\nG1 X10 E1\nG1 Z1.2\nG1 Y10 E1 F600 ;top\n')
        out, _ = self.transform('twist')
        text = Path(out).read_text()
        self.assertIn('G1 X105.000 Y115.000 E1.00000 F600 ;top', text)

    def test_scale_and_twist_metadata_with_whitespace_polygon_and_tail(self):
        self.source('EXCLUDE_OBJECT_DEFINE NAME=A CENTER=5,5 POLYGON=[[0, 0], [10, 0], [10, 10], [0, 10]] EXTRA=ok ;tail\nG90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 E1\nG1 Y10 E1\nG1 Z1.2\nG1 X0 E1\n')
        scaled, _ = self.transform('scale', sx=2, sy=1)
        center, poly, line = self.definition(Path(scaled).read_text())
        self.assertEqual(center, (110,110))
        self.assertEqual(poly, [[100,105],[120,105],[120,115],[100,115]])
        self.assertIn('EXTRA=ok ;tail', line)
        twisted, _ = self.transform('twist', src=scaled)
        center, poly, line = self.definition(Path(twisted).read_text())
        self.assertEqual(center, (110,110))
        self.assertTrue(min(p[0] for p in poly) < 99)
        self.assertTrue(max(p[1] for p in poly) > 121)
        self.assertIn('EXTRA=ok ;tail', line)
        self.assertNotIn(' ', line.split('POLYGON=')[1].split(' EXTRA')[0])

    def test_twist_envelope_contains_sampled_rotations(self):
        points = [(2,0),(2,1),(0,1)]
        poly = safety.rotate_envelope(points, 0, 0, 10, 20, -260)
        for i in range(261):
            a = math.radians(-i)
            for x,y in points:
                xx = 10+x*math.cos(a)-y*math.sin(a)
                yy = 20+x*math.sin(a)+y*math.cos(a)
                self.assertLessEqual(poly[0][0], xx)
                self.assertGreaterEqual(poly[2][0], xx)
                self.assertLessEqual(poly[0][1], yy)
                self.assertGreaterEqual(poly[2][1], yy)

    def test_relative_arc_total_and_following_absolute_mode(self):
        self.source('G90\nM83\nG92 E0\nG1 X10 Y0 Z0.2\nG3 X0 Y10 I-10 J0 E1 F900 ;arc\nM82\nG1 X0 Y0 E2 F800\n')
        for name in ('twist','mirror'):
            out, _ = self.transform(name)
            lines = Path(out).read_text().splitlines()
            # isolate the flattened arc by its feed
            arc = [x for x in lines if x.startswith('G1 ') and 'F900' in x]
            self.assertGreater(len(arc), 2)
            self.assertAlmostEqual(sum(float(re.search(r' E([-\d.]+)', x)[1]) for x in arc), 1, places=5)
            self.assertTrue(arc[-1].endswith(';arc'))
            self.assertRegex(lines[-1], r' E2\.00000 F800$')

    def test_selective_mirror_exact_identity_and_transition(self):
        src=('EXCLUDE_OBJECT_DEFINE NAME=A CENTER=5,5 POLYGON=[[0,0],[10,0],[10,10],[0,10]] EXTRA=yes\n'
             'EXCLUDE_OBJECT_DEFINE NAME=B CENTER=35,5 POLYGON=[[30,0],[40,0],[40,10],[30,10]]\n'
             'G90\nM83\nG1 X0 Y0 Z0.2\nEXCLUDE_OBJECT_START NAME=A NOTE=ok\n'
             'G1 X0 Y0 F5000\nG1 X10 Y0 E1 F900\nG1 Y10 E1\nEXCLUDE_OBJECT_END NAME=A\n'
             'G1 X30 Y0 F5000\nEXCLUDE_OBJECT_START NAME=B\nG1 X30 Y0 F5000\nG1 X40 Y0 E1 F900\nG1 Y10 E1\nEXCLUDE_OBJECT_END NAME=B\n')
        self.source(src)
        out, _ = self.transform('mirror', obj='A')
        text = Path(out).read_text()
        self.assertIn('EXCLUDE_OBJECT_DEFINE NAME=B CENTER=35,5 POLYGON=[[30,0],[40,0],[40,10],[30,10]]', text)
        self.assertIn('G1 X40 Y0 E1 F900\nG1 Y10 E1', text)
        _, polygon, line = self.definition(text)
        self.assertEqual(polygon[0], [10,0])
        self.assertIn('EXTRA=yes',line)
        self.assertIn('G1 X10.000 Y0.000 F5000', text)

    def test_reject_unsupported_without_output(self):
        snippets = ['G91\nG1 X1', 'G90\nM82\nG1 X0 Y0 E1',
                    'G90\nM83\nG1 X0 Y0\nG1 X1 A2',
                    'G90\nM83\nG1 X0 Y0\nG2 X1 Y0 I5 J0 E1',
                    'G90\nM83\nG1 X0 Y0\nG92 X1',
                    'G90\nM83\nG1 X0 Y0\nSET_GCODE_OFFSET X=1',
                    'EXCLUDE_OBJECT_DEFINE NAME=A POLYGON=[[1,2],oops]\nG90\nM83\nG1 X0 Y0']
        for name in ('scale','twist','mirror'):
            for snippet in snippets:
                with self.subTest(name=name, snippet=snippet):
                    self.source(snippet+'\n')
                    with self.assertRaises(ValueError): self.transform(name)
                    self.assertEqual(list(self.out.iterdir()), [])

    def test_no_clobber_and_revision_race_cleanup(self):
        self.source('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 Y10 E1\n')
        a,_ = self.transform('mirror')
        content = Path(a).read_bytes()
        b,_ = self.transform('mirror')
        self.assertNotEqual(a,b)
        self.assertEqual(Path(a).read_bytes(), content)
        before = set(self.out.iterdir())
        original = pp._apply_mirror_unchecked
        def change(*args, **kwargs):
            result = original(*args, **kwargs)
            self.src.write_text(self.src.read_text() + '; changed\n')
            return result
        with patch.object(pp, '_apply_mirror_unchecked', side_effect=change):
            with self.assertRaisesRegex(ValueError, 'source changed'): self.transform('mirror')
        self.assertEqual(set(self.out.iterdir()), before)

    def test_cancel_during_private_build_cleans_up(self):
        self.source('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 Y10 E1\n')
        def cancelled(*args, **kwargs):
            Path(kwargs['out_dir'], 'partial').write_text('partial')
            raise RuntimeError('cancelled')
        with patch.object(pp, '_apply_mirror_unchecked', side_effect=cancelled):
            with self.assertRaisesRegex(RuntimeError, 'cancelled'): self.transform('mirror')
        self.assertEqual(list(self.out.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
