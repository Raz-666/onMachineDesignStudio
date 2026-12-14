#!/usr/bin/env python3
"""Offline geometric, extrusion and publication regressions for Texture."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import r2_texture as tx


def square(x0, y0, x1, y1):
    xm, ym = (x0+x1)/2, (y0+y1)/2
    return [(x0,y0),(xm,y0),(x1,y0),(x1,ym),(x1,y1),
            (xm,y1),(x0,y1),(x0,ym),(x0,y0)]


def fixture():
    lines = ['G90', 'M83', 'G0 X20 Y20 Z0.2 F4000', ';TYPE:External perimeter']
    for name, points in (('OUTER', square(20,20,70,70)), ('HOLE', square(40,40,50,50))):
        lines += ['; '+name, 'G0 X%s Y%s' % points[0]]
        lines += ['G1 X%s Y%s E0.12345 F1200' % p for p in points[1:]]
    lines += ['PRINT_END']
    return '\n'.join(lines)+'\n'


def relative_e(text):
    total=0.0
    for line in text.splitlines():
        m=tx._parse_move(line.strip())
        if m and m[4] is not None:
            total += m[4]
    return total


class WriterTests(unittest.TestCase):
    def output(self, lines, relative=True):
        out=io.StringIO(); stats={}; w=tx._TextureMergeWriter(out,lambda:relative,stats)
        for line in lines: w.write(line+'\n')
        w.flush()
        return out.getvalue(),stats.get('merged_segments',0)

    def test_same_flow_merge_but_unequal_flow_and_comments_stay(self):
        first='G0 X0 Y0\n'
        out,n=self.output(['G0 X0 Y0','G1 X1 Y0 E0.1','G1 X2 Y0 E0.1'])
        self.assertEqual(1,n);self.assertIn('G1 X2.000 Y0.000 E0.20000',out)
        for lines in (['G0 X0 Y0','G1 X1 Y0 E0.1','G1 X2 Y0 E0.3'],
                      ['G0 X0 Y0','G1 X1 Y0 E0.1 ; seam','G1 X2 Y0 E0.1']):
            out,n=self.output(lines);self.assertEqual(0,n);self.assertIn(lines[1],out);self.assertIn(lines[2],out)
        out,n=self.output(['G0 X0 Y0','G1 X1 Y0 E1','G1 X2 Y0 E2'],False)
        self.assertEqual(0,n);self.assertIn('G1 X1 Y0 E1',out)

    def test_partial_axis_move_updates_merge_origin(self):
        lines=['G0 X0 Y0','G0 X5','G0 Y5','G1 X6 Y5 E0.1','G1 X7 Y5 E0.1']
        out,n=self.output(lines)
        self.assertEqual(1,n);self.assertIn('G0 X5\nG0 Y5\nG1 X7.000 Y5.000 E0.20000',out)


class TextureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.src=self.root/'part.gcode'
        self.src.write_text(fixture())

    def test_all_modes_publish_and_collision_uses_marker_not_version(self):
        for mode in ('FUZZY', 'BUMPS', 'DISPLACE'):
            with self.subTest(mode=mode):
                first, info = tx.apply_texture(str(self.src), out_dir=str(self.root),
                                               mode=mode, name_hint=mode)
                second, again = tx.apply_texture(str(self.src), out_dir=str(self.root),
                                                  mode=mode, name_hint=mode)
                self.assertTrue(Path(first).is_file())
                self.assertTrue(Path(second).is_file())
                self.assertNotEqual(first, second)
                self.assertEqual(info['file'], Path(first).name)
                self.assertEqual(again['file'], Path(second).name)
                self.assertIsNone(info['version'])
                self.assertNotIn('_', Path(first).name)
                self.assertTrue(Path(second).stem.endswith('B'))
                self.assertEqual(info['displace'], mode == 'DISPLACE')

    def test_outer_and_hole_move_opposite_directions_and_conserve_e(self):
        with mock.patch.object(tx,'_build_patterns',return_value={'GRID':lambda s,t:1.0,'RIDGES':lambda s,t:1.0}):
            path,info=tx.apply_texture(str(self.src),out_dir=str(self.root),mode='BUMPS',bump_amp=.35,direction='OUT')
        text=Path(path).read_text();outer=text.split('; OUTER')[1].split('; HOLE')[0];hole=text.split('; HOLE')[1]
        points=lambda part:[tx._parse_move(l) for l in part.splitlines() if tx._parse_move(l)]
        self.assertTrue(any(m[1] is not None and 20 < m[1] < 70 and m[2] is not None and m[2] < 20 for m in points(outer)))
        self.assertTrue(any(m[1] is not None and 40 < m[1] < 50 and m[2] is not None and 40 < m[2] < 41 for m in points(hole)))
        self.assertAlmostEqual(relative_e(self.src.read_text()),relative_e(text),places=5)
        self.assertGreaterEqual(info['normal_loops'],2)

    def test_reject_unsupported_state_without_output(self):
        before=fixture()
        cases=('G91\nG1 X1 Y1\nG90\n', 'G92 X0\n', 'G20\n', 'G2 X1 I1 J0 E.1\n',
               'G1 X20 E.2\n', 'G1 X1Y2 E.1\n', 'G1X10 Y10\n', ' G1 X1 Y2\n',
               'G10 L2\n', 'SET_GCODE_OFFSET X=1\n')
        for case in cases:
            with self.subTest(case=case):
                text=before.replace('PRINT_END',case+'PRINT_END');self.src.write_text(text)
                with self.assertRaisesRegex(ValueError,'no output published'):
                    tx.apply_texture(str(self.src),out_dir=str(self.root),mode='BUMPS')
                self.assertEqual(text,self.src.read_text());self.assertEqual(['part.gcode'],[p.name for p in self.root.iterdir()])

    def test_single_axis_infill_is_not_a_texture_wall(self):
        self.src.write_text(fixture().replace('PRINT_END',
            ';TYPE:Sparse infill\nG1 X51 E0.12\nG1 Y52 E0.13\nPRINT_END'))
        path,_=tx.apply_texture(str(self.src),out_dir=str(self.root),mode='BUMPS')
        self.assertIn('G1 X51 E0.12\nG1 Y52 E0.13',Path(path).read_text())

    def test_source_change_between_prepasses_blocks_publication(self):
        import r2_texture_contours as c
        real=c.contour_sides
        def race(*args,**kw):
            self.src.write_text(self.src.read_text()+'; changed by another writer\n')
            return real(*args,**kw)
        with mock.patch.object(c,'contour_sides',side_effect=race):
            with self.assertRaisesRegex(ValueError,'source changed'):
                tx.apply_texture(str(self.src),out_dir=str(self.root),mode='BUMPS')
        self.assertEqual(['part.gcode'],[p.name for p in self.root.iterdir()])

    def test_extrusion_state_recognizes_absolute_wipe_and_reset(self):
        track=tx._TextureExtrusionState()
        vals=[track.feed(line) for line in ('G90','M82','G92 E0','G1 X1 Y1 E1',
              'G1 X2 Y2 E0.8','G1 E1','G92 E0','M83','G1 X3 Y3 E.2')]
        self.assertAlmostEqual(1,vals[3]);self.assertAlmostEqual(-.2,vals[4]);self.assertAlmostEqual(.2,vals[-1])

    def test_absolute_wipe_is_not_counted_as_wall_geometry(self):
        points=square(20,20,70,70)
        base=['G90','M82','G92 E0','G0 X20 Y20 Z.2',';TYPE:External perimeter']
        base += ['G1 X%s Y%s E%.1f' % (x,y,(i+1)/10) for i,(x,y) in enumerate(points[1:])]
        compare=[]
        for wipe in (False,True):
            extra=['G1 X150 Y150 E0.7','G1 E0.8'] if wipe else ['G0 X150 Y150']
            source='\n'.join(base+extra+['G0 X20 Y20','G92 E0']+base[4:]+['PRINT_END'])+'\n'
            self.src.write_text(source)
            _,info=tx.apply_texture(str(self.src),out_dir=str(self.root),mode='BUMPS')
            compare.append((info['center'],info['circumference'],info['arc_loops']))
        self.assertEqual(compare[0],compare[1])

    def test_real_scale_then_texture_keeps_relative_extrusion(self):
        import r2_postproc as pp
        shape,_=pp.make_shape(height=2,walls=2,base=2,out_dir=str(self.root))
        scaled,_=pp.apply_scale(shape,sx=1.1,sy=1.1,out_dir=str(self.root))
        output,info=tx.apply_texture(scaled,out_dir=str(self.root),mode='BUMPS',bump_amp=.35)
        self.assertGreater(info['inner_shifted'],0)
        self.assertAlmostEqual(relative_e(Path(scaled).read_text()),relative_e(Path(output).read_text()),places=4)

    def test_arc_subdivision_preserves_tiny_relative_e(self):
        src=fixture().replace('PRINT_END',';TYPE:External perimeter\nG0 X50 Y50\nG2 X60 Y50 I5 J0 E0.00123 F1200\nPRINT_END')
        self.src.write_text(src)
        out,info=tx.apply_texture(str(self.src),out_dir=str(self.root),mode='BUMPS',bump_amp=.35)
        self.assertGreater(info['arcs_flattened'],0)
        total=relative_e(Path(out).read_text())
        # Source helper deliberately counts straight E only; add the arc E.
        self.assertAlmostEqual(relative_e(src)+.00123,total,places=5)


if __name__=='__main__':unittest.main(verbosity=2)
