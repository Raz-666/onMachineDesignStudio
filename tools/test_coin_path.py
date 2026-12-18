"""Strict reconstruction of actual G-code blocks for future COIN work."""
import tempfile
import unittest
from pathlib import Path
from r2_coin_path import reconstruct_deposition, analyse_coin_block
from r2_coin_geometry import rasterize_bead_envelopes, clearance_path


def scan(text, **kw):
    return reconstruct_deposition(text.splitlines(),initial_retract=0,**kw)

class CoinPath(unittest.TestCase):
    def test_absolute_relative_retract_repayment_and_role(self):
        rows=scan('''G90
M82
G92 E0
G1 X1 Y1 Z2 F1200
;TYPE:Outer wall
G1 X5 E1
G1 E0.5
G1 X9 E1.5
M83
;TYPE:Support
G1 X12 E0.3
''')
        self.assertEqual(3,len(rows))
        self.assertEqual('WALL-OUTER',rows[0]['role']);self.assertEqual('SUPPORT',rows[2]['role'])
        self.assertEqual((1.,1.,2.),rows[0]['start']);self.assertEqual((5.,1.,2.),rows[0]['end'])
        self.assertEqual((7.,1.,2.),rows[1]['start']);self.assertEqual((9.,1.,2.),rows[1]['end'])
        self.assertAlmostEqual(.5,rows[1]['e']);self.assertAlmostEqual(.3,rows[2]['e'])

    def test_klipper_g91_forces_relative_e_even_with_m82(self):
        rows=scan('G90\nM82\nG92 E0\nG1 X1 Y1 Z2\nG91\nG1 X2 E1\nG90\nG1 X5 E2\n')
        self.assertEqual(2,len(rows));self.assertEqual((3.,1.,2.),rows[0]['end'])
        self.assertAlmostEqual(1.,rows[1]['e'])

    def test_arc_planner_points_and_debt_split(self):
        from r2_path_preview import _PreviewShadow, _arc_points
        lines='G90\nM83\nG1 X10 Y0 Z2\nG1 E-0.5\nG3 X0 Y10 I-10 J0 E1\n'
        rows=scan(lines,arc_resolution=2.)
        state=_PreviewShadow(assume_klipper_defaults=True,enable_arcs=True)
        for n,line in enumerate(lines.splitlines(),1):rec=state.process(line,n)
        points=list(_arc_points(rec,resolution_mm=2.))
        self.assertAlmostEqual(.5,sum(r['e'] for r in rows))
        self.assertEqual(points[-1],rows[-1]['end'])
        self.assertGreater(rows[0]['start'][1],0)

    def test_bodies_are_not_silently_accepted_when_state_is_unknown(self):
        cases=('G90\nM83\nG1 X1 E1',
               'G90\nM82\nG1 X1 Y1 Z1\nG1 X2 E1',
               'G90\nM83\nG1 X1 Y1 Z1\nG92 X0\nG1 X2 E1',
               'G90\nM83\nG1 X1 Y1 Z1\nG10\nG1 X2 E1',
               'G90\nM83\nG1 X1 Y1 Z1\nM221 S100\nG1 X2 E1',
               'G90\nM83\nG1 X1 Y1 Z1\nM221S100\nG1 X2 E1',
               'G90\nM83\nG1 X1 Y1 Z1\nUSER_MACRO\nG1 X2 E1',
               'G90\nM83\nG1 X1 Y1 Z1\nG1 E1')
        for case in cases:
            with self.subTest(case=case),self.assertRaises(ValueError):scan(case)
        with self.assertRaisesRegex(ValueError,'resolution'):
            scan('G90\nM83\nG1 X10 Y0 Z2\nG3 X0 Y10 I-10 E1')

    def test_limits_and_state_errors_abort_whole_model(self):
        from unittest.mock import patch
        with self.assertRaises(ValueError):reconstruct_deposition([],initial_retract=True)
        with self.assertRaises(ValueError):reconstruct_deposition([],initial_retract=-1)
        with patch('r2_coin_path.MAX_LINES',2):
            with self.assertRaisesRegex(ValueError,'line limit'):
                scan('G90\nM83\nG1 X1 Y1 Z1')
        with self.assertRaisesRegex(ValueError,'segment limit'):
            scan('G90\nM83\nG1 X1 Y1 Z1\nG1 X2 E1\nG1 X3 E1',max_segments=1)
        with self.assertRaisesRegex(ValueError,'outside grid'):
            analyse_coin_block(['G90','M83','G1 X1 Y1 Z1','G1 X9 E1'],initial_retract=0,
                    shape=(4,4,4),origin=(0,0,0),cell_size=(1,1,1),bead_width=.4,layer_height=.2)

    def test_complete_real_generator_body_rejects_unmodelled_firmware_retract(self):
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            name,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=3,out_dir=d)
            lines=Path(name).read_text().splitlines()
            first=next(i for i,x in enumerate(lines) if x.startswith(';LAYER_CHANGE'))
            body=['G90','M83','G1 X0 Y0 Z0.2']+[x for x in lines[first:] if x!='PRINT_END']
            with self.assertRaisesRegex(ValueError,'firmware retract'):
                analyse_coin_block(body,initial_retract=0,arc_resolution=1.,
                    shape=(64,64,16),origin=(-16,-16,-4),cell_size=(4,4,1),
                    bead_width=.7,layer_height=.3)

    def test_planner_work_limit_applies_even_to_unretracting_arcs(self):
        from unittest.mock import patch
        with patch('r2_coin_path.MAX_PATH_WORK',2):
            with self.assertRaisesRegex(ValueError,'work limit'):
                reconstruct_deposition(['G90','M83','G1 X10 Y0 Z2','G3 X0 Y10 I-10 E0.1'],
                                       initial_retract=100,arc_resolution=1.)

    def test_actual_shape_body_stream_connects_to_conservative_grid(self):
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            name,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=3,out_dir=d)
            lines=Path(name).read_text().splitlines()
            # Deliberately choose a self-contained body. The header/start/end
            # macros are NOT implicitly assumed safe by this test.
            first=next(i for i,x in enumerate(lines) if x.startswith(';LAYER_CHANGE'))
            body_lines=lines[first:]
            stop=next((i for i,x in enumerate(body_lines) if x.strip().split(';',1)[0].strip() in ('G10','G11')),len(body_lines))
            body=['G90','M83','G1 X0 Y0 Z0.2']+body_lines[:stop]
            model=analyse_coin_block(body,initial_retract=0,arc_resolution=1.,
                    shape=(64,64,16),origin=(-16,-16,-4),cell_size=(4,4,1),
                    bead_width=.7,layer_height=.3)
            rows=model['segments'];occ=model['occupancy']
            self.assertTrue(rows); self.assertTrue(any(r['role'] for r in rows))
            # Bounds and bead dimensions are supplied by this test, not
            # inferred or asserted for the entire generated object.
            self.assertGreater(sum(occ),0)
            cell=occ.index(1);z,rem=divmod(cell,64*64);y,x=divmod(rem,64)
            self.assertIsNone(clearance_path(occ,(64,64,16),(1,1,1),(x,y,z),(x,y,z)))

if __name__=='__main__':unittest.main()
