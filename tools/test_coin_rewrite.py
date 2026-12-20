import unittest
from r2_coin_rewrite import rewrite_box_block, rewrite_vertical_column, rewrite_top_slot_block
from r2_coin_path import reconstruct_deposition


class CoinRewrite(unittest.TestCase):
    def rewrite(self, text, **kwargs):
        return rewrite_box_block(text.splitlines(keepends=True), (3, -1, 0), (7, 1, 2),
                                 roles={'INFILL-SOLID'}, **kwargs)

    def test_split_and_preserve_modes_feed_and_comments(self):
        source = 'G90\nM83\nG1 X0 Y0 Z1 F600\n;TYPE:Solid infill\nG1 X10 E1 F1200 ;cut\nG1 X11 E0.1\n'
        lines, count = self.rewrite(source)
        self.assertEqual(count, 1)
        result = ''.join(lines)
        self.assertIn('F1200.000000000 ;cut', result)
        self.assertTrue(all(' Z' not in line for line in lines if line.startswith('G1 X') and 'E0.' in line))
        self.assertTrue(result.endswith('G1 X11 E0.1\n'))
        segments = reconstruct_deposition(lines, initial_retract=0)
        for actual, expected in zip([(s['start'][0], s['end'][0]) for s in segments],
                                    [(0., 3.), (7., 10.), (10., 11.)]):
            self.assertAlmostEqual(actual[0], expected[0], places=7)
            self.assertAlmostEqual(actual[1], expected[1], places=7)
        self.assertAlmostEqual(sum(s['e'] for s in segments), .7)
        self.assertTrue(all(s['feed'] == 1200 for s in segments))

    def test_protected_roles_not_modified(self):
        source = 'G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Outer wall\nG1 X10 E1\n'
        lines, count = self.rewrite(source)
        self.assertEqual(count, 0)
        self.assertEqual(''.join(lines), source)
        with self.assertRaises(ValueError):
            rewrite_box_block(source.splitlines(), (3,-1,0), (7,1,2), roles={'WALL-OUTER'})

    def test_reject_retract_debt(self):
        for mode, before, move in [('M83', 'G1 E-0.5\n', 'G1 X10 E1')]:
            source = 'G90\n%s\nG1 X0 Y0 Z1\n;TYPE:Solid infill\n%s%s\n' % (mode,before,move)
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.rewrite(source)

    def test_absolute_e_reset_and_following_retract(self):
        source = ('G90\nM82\nG92 E100\nG1 X0 Y0 Z1 F600\n;TYPE:Solid infill\n'
                  'G1 X10 E101 F1200\nG1 E100.5\nG1 E101\nG1 X11 E101.1\n')
        lines, count = self.rewrite(source)
        self.assertEqual(count, 1)
        self.assertIn('M83\n', lines)
        self.assertIn('G92 E101\n', lines)
        segments = reconstruct_deposition(lines, initial_retract=0)
        self.assertEqual(3, len(segments))
        self.assertAlmostEqual(sum(s['e'] for s in segments), .7)
        self.assertAlmostEqual(segments[-1]['e'], .1)

    def test_real_range_body_with_declared_no_zhop_contract(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src,_ = pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,out_dir=d)
            path,_ = pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='OFF',out_dir=d)
            lines = Path(path).read_text().splitlines(keepends=True)
            start = next(i for i, line in enumerate(lines) if line.startswith('PRINT_START'))+1
            end = next(i for i, line in enumerate(lines) if line.startswith('PRINT_END'))
            body = lines[start:end]
            with self.assertRaises(ValueError):
                rewrite_box_block(body, (100,100,.9),(120,120,3), roles={'INFILL-SPARSE'},
                                  paired_r2_retract=True, arc_resolution=1.)
            out, count = rewrite_box_block(body,(100,100,.9),(120,120,3), roles={'INFILL-SPARSE'},
                         paired_r2_retract=True, r2_zhop_disabled=True, arc_resolution=1.)
            self.assertGreater(count,0)
            old = reconstruct_deposition(body,initial_retract=0, paired_r2_retract=True,
                                         r2_zhop_disabled=True, arc_resolution=1.)
            new = reconstruct_deposition(out,initial_retract=0, paired_r2_retract=True,
                                         r2_zhop_disabled=True, arc_resolution=1.)
            self.assertLess(sum(s['e'] for s in new),sum(s['e'] for s in old))
            self.assertEqual([s['e'] for s in old if s['role']=='WALL-OUTER'],
                             [s['e'] for s in new if s['role']=='WALL-OUTER'])

    def test_real_range_body_with_modelled_zhop(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src,_ = pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,out_dir=d)
            path,_ = pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='OFF',out_dir=d)
            lines = Path(path).read_text().splitlines(keepends=True)
            start = next(i for i, line in enumerate(lines) if line.startswith('PRINT_START'))+1
            end = next(i for i, line in enumerate(lines) if line.startswith('PRINT_END'))
            body = lines[start:end]
            for height in (.2,.4):
                kwargs=dict(paired_r2_retract=True, r2_zhop_height=height, r2_z_max=250., arc_resolution=1.)
                out, count = rewrite_box_block(body,(100,100,.9),(120,120,3), roles={'INFILL-SPARSE'}, **kwargs)
                self.assertGreater(count,0)
                old=reconstruct_deposition(body,initial_retract=0,**kwargs)
                new=reconstruct_deposition(out,initial_retract=0,**kwargs)
                self.assertLess(sum(s['e'] for s in new),sum(s['e'] for s in old))
                for role in ('WALL-OUTER','WALL-INNER','SUPPORT'):
                    self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                                     [(s['start'],s['end'],s['e']) for s in new if s['role']==role])

    def test_vertical_column_is_independent_of_runtime_hop(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,out_dir=d)
            path,_=pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='OFF',out_dir=d)
            lines=Path(path).read_text().splitlines(keepends=True)
            start=next(i for i,line in enumerate(lines) if line.startswith('PRINT_START'))+1
            end=next(i for i,line in enumerate(lines) if line.startswith('PRINT_END'))
            body=lines[start:end]
            out,count=rewrite_vertical_column(body,(100,100),(120,120),roles={'INFILL-SPARSE'},arc_resolution=1.)
            self.assertGreater(count,0)
            for opts in ({'r2_zhop_disabled':True}, {'r2_zhop_height':.2,'r2_z_max':250},
                         {'r2_zhop_height':.4,'r2_z_max':250}, {'r2_zhop_height':2.8,'r2_z_max':250}):
                kw=dict(paired_r2_retract=True,arc_resolution=1.,**opts)
                old=reconstruct_deposition(body,initial_retract=0,**kw)
                new=reconstruct_deposition(out,initial_retract=0,**kw)
                for role in ('WALL-OUTER','WALL-INNER','SUPPORT'):
                    self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                                     [(s['start'],s['end'],s['e']) for s in new if s['role']==role])
                for s in new:
                    if s['role']=='INFILL-SPARSE':
                        a,b=s['start'],s['end']
                        from r2_coin_geometry import outside_box_intervals
                        intervals=outside_box_intervals(a,b,(100,100,-1000000),(120,120,1000000))
                        self.assertGreaterEqual(sum(hi-lo for lo,hi in intervals), .999999)

    def test_experimental_top_slot_cuts_multiple_z_layers_but_not_protected_roles(self):
        from r2_coin_geometry import outside_box_intervals
        source = ('G90\nM82\nG92 E0\nG1 X0 Y0 Z1 F600\n;TYPE:Top surface\n'
                  'G1 X10 E1\nG0 X0 Z2\nG1 X10 E2\n'
                  'G0 X0 Z3\nG1 X10 E3\n'
                  'G0 X0 Z1\n;TYPE:Support\nG1 X10 E4\n'
                  'G0 X0\n;TYPE:Outer wall\nG1 X10 E5\n'
                  'G0 X0\n;TYPE:Bottom surface\nG1 X10 E6\n'
                  'G0 X0\n;TYPE:mystery\nG1 X10 E7\n')
        lines=source.splitlines(keepends=True)
        out,count=rewrite_top_slot_block(lines,(3,-1,.5),(7,1,2.5),clearance=.2)
        self.assertEqual(2,count)
        old=reconstruct_deposition(lines,initial_retract=0)
        new=reconstruct_deposition(out,initial_retract=0)
        for role in ('SUPPORT','WALL-OUTER','SURFACE-BOTTOM','CUSTOM'):
            self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                             [(s['start'],s['end'],s['e']) for s in new if s['role']==role])
        for segment in new:
            if segment['role']=='SURFACE-TOP':
                intervals=outside_box_intervals(segment['start'],segment['end'],
                                               (3,-1,.5),(7,1,2.5),clearance=.199999)
                self.assertGreaterEqual(sum(b-a for a,b in intervals),.999999)
        self.assertEqual(1,sum(s['role']=='SURFACE-TOP' and s['start'][2]==3 for s in new))
        self.assertEqual('G1 X10 E7\n',out[-1])

    def test_experimental_top_slot_on_real_generated_range_body(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        from r2_coin_geometry import outside_box_intervals
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,out_dir=d)
            path,_=pp.make_range(src,1,20,floor=3,top=3,out_dir=d)
            text=Path(path).read_bytes()
            lines=text.decode().splitlines(keepends=True)
            start=next(i for i,line in enumerate(lines) if line.startswith('PRINT_START'))+1
            end=next(i for i,line in enumerate(lines) if line.startswith('PRINT_END'))
            body=lines[start:end]
            lo=(105,116,3.5);hi=(130,120,4.2)
            for opts in ({'r2_zhop_disabled':True}, {'r2_zhop_height':.4,'r2_z_max':250}):
                kw=dict(paired_r2_retract=True,**opts)
                out,count=rewrite_top_slot_block(body,lo,hi,clearance=.2,**kw)
                self.assertGreater(count,0)
                old=reconstruct_deposition(body,initial_retract=0,**kw)
                new=reconstruct_deposition(out,initial_retract=0,**kw)
                for role in ('WALL-OUTER','WALL-INNER','SUPPORT'):
                    self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                                     [(s['start'],s['end'],s['e']) for s in new if s['role']==role])
                for seg in new:
                    if seg['role'] in ('INFILL-SOLID','INFILL-SPARSE','SURFACE-TOP'):
                        intervals=outside_box_intervals(seg['start'],seg['end'],lo,hi,clearance=.199999)
                        self.assertGreaterEqual(sum(b-a for a,b in intervals),.999999)
            self.assertEqual(text,Path(path).read_bytes())

    def test_top_slot_interpolates_a_sloped_xyz_move(self):
        from r2_coin_geometry import outside_box_intervals
        source=('G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Top surface\n'
                'G1 X10 Z3 E1\nG1 X11 E0.1\n')
        lo=(3,-1,1.4);hi=(7,1,2.6)
        out,count=rewrite_top_slot_block(source.splitlines(True),lo,hi,clearance=.1)
        self.assertEqual(1,count)
        seg=reconstruct_deposition(out,initial_retract=0)
        for s in seg:
            intervals=outside_box_intervals(s['start'],s['end'],lo,hi,clearance=.099999)
            self.assertGreaterEqual(sum(b-a for a,b in intervals),.999999)
        self.assertEqual((11.,0.,3.),seg[-1]['end'])
        self.assertAlmostEqual(.1,seg[-1]['e'])

    def test_top_slot_contract_and_late_failure_are_not_bypassed(self):
        source=('G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Top surface\nG1 X10 E1\n')
        with self.assertRaisesRegex(ValueError,'Z-hop contract'):
            rewrite_top_slot_block(source.splitlines(True),(3,-1,0),(7,1,2),
                                   clearance=.2,paired_r2_retract=True)
        with self.assertRaises(ValueError):
            rewrite_top_slot_block((source+'M221 S90\n').splitlines(True),
                                   (3,-1,0),(7,1,2),clearance=.2)
        with self.assertRaises(ValueError):
            rewrite_box_block(source.splitlines(True),(3,-1,0),(7,1,2),
                              roles={'SURFACE-TOP'}, _allowed_roles={'SURFACE-TOP'})
        with self.assertRaises(ValueError):
            rewrite_top_slot_block([], (0,0,0), (0,1,1), clearance=.2)
        from unittest.mock import patch
        with patch('r2_coin_rewrite.TOP_SLOT_MAX_INPUT_BYTES', 16):
            with self.assertRaisesRegex(ValueError,'byte limit'):
                rewrite_top_slot_block(iter(source.splitlines(True)),
                                       (3,-1,0),(7,1,2),clearance=.2)

    def test_vertical_column_rejects_helical_or_xyz_cut(self):
        source='G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\nG1 X10 Z2 E1\n'
        with self.assertRaisesRegex(ValueError,'planar'):
            rewrite_vertical_column(source.splitlines(keepends=True),(3,-1),(7,1),roles={'INFILL-SOLID'})

    def test_arc_cut_uses_klipper_chords(self):
        source = ('G90\nM83\nG1 X10 Y0 Z1 F900\n;TYPE:Solid infill\n'
                  'G3 X-10 Y0 I-10 J0 E1 F1200\nG1 X-11 E0.1\n')
        lines, count = rewrite_box_block(source.splitlines(keepends=True), (-3, 0, 0),
                    (3, 11, 2), roles={'INFILL-SOLID'}, arc_resolution=1.)
        self.assertEqual(count, 1)
        result = reconstruct_deposition(lines, initial_retract=0, arc_resolution=1.)
        self.assertTrue(all(s['end'][0] <= -3 or s['start'][0] >= 3 or
                            s['end'][1] == 0 for s in result))
        self.assertAlmostEqual(result[-1]['e'], .1)
        self.assertTrue(all(s['feed'] == 1200 for s in result))

    def test_real_generated_body_with_r2_pairs(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            name, _ = pp.make_shape(shape='SQUARE', size_x=40, size_y=40, height=3, out_dir=d)
            lines = Path(name).read_text().splitlines(keepends=True)
            first = next(i for i, line in enumerate(lines) if line.startswith(';LAYER_CHANGE'))
            body = ['G90\n', 'M83\n'] + [line for line in lines[first:] if line.strip() != 'PRINT_END']
            before = reconstruct_deposition(body, initial_retract=0, arc_resolution=1., paired_r2_retract=True)
            out, count = rewrite_box_block(body, (100,100,.5), (120,120,2.5),
                roles={'INFILL-SOLID','INFILL-SPARSE'}, arc_resolution=1., paired_r2_retract=True)
            after = reconstruct_deposition(out, initial_retract=0, arc_resolution=1., paired_r2_retract=True)
            self.assertGreater(count, 0)
            self.assertLess(sum(s['e'] for s in after), sum(s['e'] for s in before))
            for role in ('WALL-OUTER','WALL-INNER','SUPPORT'):
                self.assertEqual([s['e'] for s in before if s['role']==role],
                                 [s['e'] for s in after if s['role']==role])

    def test_invalid_clearance_rejected_even_with_empty_block(self):
        for bad in (-1e-9, float('nan'), True, 'bad'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rewrite_box_block([], (3,-1,0), (7,1,2), roles={'INFILL-SOLID'}, clearance=bad)

    def test_unknown_command_never_partially_returns(self):
        with self.assertRaises(ValueError):
            self.rewrite('G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\nG1 X10 E1\nM221 S90\n')

    def test_random_cuts_round_trip_and_keepout(self):
        import random
        rng = random.Random(5517)
        for _ in range(250):
            x0 = rng.uniform(-10, 2)
            x1 = rng.uniform(8, 20)
            e = rng.uniform(.01, 2)
            source = ('G90\nM83\nG1 X%.6f Y0 Z1 F900\n;TYPE:Solid infill\n'
                      'G1 X%.6f E%.8f\n' % (x0, x1, e))
            out, count = self.rewrite(source)
            self.assertEqual(count, 1)
            seg = reconstruct_deposition(out, initial_retract=0)
            self.assertEqual(2, len(seg))
            self.assertLessEqual(seg[0]['end'][0], 3.)
            self.assertGreaterEqual(seg[1]['start'][0], 7.)
            span = round(x1, 6) - round(x0, 6)
            expected = round(e, 8) * (span - (4. + 4e-9)) / span
            self.assertAlmostEqual(sum(s['e'] for s in seg), expected, places=8)

    def test_duplicate_words_and_ambiguous_syntax_rejected(self):
        for move in ('G1 X10 X11 E1', 'G1 X10 E1 *42'):
            with self.subTest(move=move), self.assertRaises(ValueError):
                self.rewrite('G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\n' + move + '\n')

    def test_unterminated_input_keeps_command_boundaries(self):
        source = 'G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\nG1 X10 E1'
        result, count = self.rewrite(source)
        self.assertEqual(count, 1)
        self.assertFalse(''.join(result).endswith('\n'))
        self.assertEqual(2, len(reconstruct_deposition(''.join(result).splitlines(), initial_retract=0)))

if __name__ == '__main__': unittest.main()
