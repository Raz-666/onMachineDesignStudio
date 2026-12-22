import unittest
from r2_coin_clearance import intersects_box,estimate_straight_passage


def block(extra='', top=32):
    return ('G90\nM83\nG1 X-30 Y0 Z0.2\n;TYPE:Outer wall\n'
            'G1 X-30 Y30 E1\nG0 Z%g\nG1 X-30 Y0 E1\n%s' % (top,extra)).splitlines(True)

class CoinPassage(unittest.TestCase):
    def test_segment_intersection_includes_tangent(self):
        self.assertTrue(intersects_box((-2,1,0),(2,1,0),(-1,-1,-1),(1,1,1)))
        self.assertFalse(intersects_box((-2,1.1,0),(2,1.1,0),(-1,-1,-1),(1,1,1)))

    def estimate(self, lines, side='floor', **opts):
        return estimate_straight_passage(lambda:iter(lines),(0,0),side,
                                         bead_width=.4,layer_height=.2,hop_uncertainty=0,**opts)

    def test_clear_for_both_entry_sides(self):
        for side in ('floor','top'):
            with self.subTest(side=side):
                self.assertEqual('clear',self.estimate(block(),side)['status'])

    def test_shelf_and_support_are_not_ignored(self):
        for role in ('Internal solid infill','Support'):
            lines=block('G0 X-20 Y0 Z15\n;TYPE:%s\nG1 X20 E1\n' % role)
            for side in ('floor','top'):
                with self.subTest(role=role,side=side):
                    self.assertEqual('blocked',self.estimate(lines,side)['status'])

    def test_y_axis_checks_the_rotated_footprint(self):
        # A vertical track at y=10 lies inside the long Y footprint but well
        # outside the short Y footprint of the usual X-oriented opening.
        lines=block('G0 X0 Y10 Z15\n;TYPE:Support\nG1 X1 E1\n')
        self.assertEqual('clear',self.estimate(lines,coin_axis='X')['status'])
        self.assertEqual('blocked',self.estimate(lines,coin_axis='Y')['status'])
        with self.assertRaises(ValueError):self.estimate(lines,coin_axis='Z')

    def test_sampled_lower_entry_uses_its_height_not_global_top(self):
        # At global top 60 the shelf at Z=20 is outside the tested corridor;
        # at a lower sampled entry Z=40 it obstructs the actual corridor.
        lines=block('G0 X-20 Y0 Z20\n;TYPE:Support\nG1 X20 E1\n',top=60)
        self.assertEqual('clear',self.estimate(lines,'top')['status'])
        self.assertEqual('blocked',self.estimate(lines,'top',entry_z=40)['status'])
        self.assertEqual('too_short',self.estimate(lines,'top',entry_z=20)['status'])
        self.assertEqual('unknown',self.estimate(lines,'top',entry_z=100)['status'])
        for value in (True,float('nan'),float('inf')):
            with self.assertRaises(ValueError):self.estimate(lines,'top',entry_z=value)
        with self.assertRaises(ValueError):self.estimate(lines,'floor',entry_z=40)

    def test_fixed_hop_changes_reconstructed_obstruction_height(self):
        lines=block('G0 X-20 Y0 Z28\nG10\nG0 Z28.4\nG11\n'
                    ';TYPE:Support\nG1 X20 E1\n',top=32)
        self.assertEqual('clear',self.estimate(lines,'floor')['status'])
        fixed=self.estimate(lines,'floor',hop_model={'r2_zhop_height':.4,'r2_z_max':250})
        self.assertEqual(('blocked','SUPPORT'),(fixed['status'],fixed['role']))
        for invalid in ({'r2_zhop_height':.4},{'r2_zhop_disabled':False},
                        {'r2_zhop_height':.4,'r2_z_max':250,'extra':1}):
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):
                self.estimate(lines,hop_model=invalid)

    def test_arc_requires_actual_resolution_and_then_checks_it(self):
        lines=block('G0 X-10 Y0 Z15\n;TYPE:Support\nG3 X10 Y0 I10 J0 E1\n')
        with self.assertRaisesRegex(ValueError,'resolution'):self.estimate(lines)
        self.assertEqual('blocked',self.estimate(lines,arc_resolution=1.)['status'])
        with self.assertRaises(ValueError):self.estimate(lines,arc_resolution=True)

    def test_extended_top_sweep_finds_shelf_below_entry_corridor(self):
        lines=block('G0 X-20 Y0 Z10\n;TYPE:Support\nG1 X20 E1\n',top=60)
        # The original check covers only the first 27.75 mm below the entry.
        self.assertEqual('clear',self.estimate(lines,'top',entry_z=60)['status'])
        extended=self.estimate(lines,'top',entry_z=60,reach_bottom=True)
        self.assertEqual(('blocked','SUPPORT'),(extended['status'],extended['role']))
        self.assertEqual('clear',self.estimate(block(top=60),'top',reach_bottom=True)['status'])
        # A clear sweep is still not evidence that the destination is an
        # enclosed cavity or that the reconstructed plastic is complete.
        with self.assertRaises(ValueError):self.estimate(lines,'floor',reach_bottom=True)
        with self.assertRaises(ValueError):self.estimate(lines,'top',reach_bottom=1)

    def test_extended_sweep_checks_goal_and_unknown_height(self):
        lines=block(top=28.0)  # bottom .2; clearance needs .2 + 27.75 mm
        result=self.estimate(lines,'top',reach_bottom=True)
        self.assertEqual('too_short',result['status'])
        self.assertAlmostEqual(27.95,result['required'])
        lines=block('G0 X-25 Y0 Z70\n;TYPE:unknown_feature\nG1 X-20 E1\n',top=60)
        self.assertEqual('unknown',self.estimate(lines,'top',reach_bottom=True)['status'])

    def test_unclassified_height_does_not_claim_clear_or_too_short(self):
        for role in ('unrecognized_feature', 'C1', 'TRAVEL'):
            for top in (10, 32):
                marker = 'APPLY_TYPE TYPE=TRAVEL' if role == 'TRAVEL' else ';TYPE:'+role
                lines=block('G0 X-25 Y0 Z40\n%s\nG1 X-20 E1\n' % marker, top=top)
                result=self.estimate(lines)
                self.assertEqual('unknown',result['status'], (role,top,result))
                self.assertIn('unclassified',result['reason'])
        # Known external support extending beyond the object must not become
        # part of the object height, but it remains a possible obstruction.
        lines=block('G0 X-25 Y0 Z40\n;TYPE:Support\nG1 X-20 E1\n')
        self.assertEqual('clear',self.estimate(lines)['status'])

    def test_range_note_reports_unknown_extent_without_blocking_output(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'staged.gcode'
            path.write_text('PRINT_START BED=60\n'+''.join(block(
                'G0 X-25 Y0 Z40\n;TYPE:unknown_feature\nG1 X-20 E1\n'))+'PRINT_END\n')
            before=path.read_bytes()
            notes=pp._range_coin_passage_notes(path,[('top',{'kind':'COIN','cx':0,'cy':0})],.4,.2)
            self.assertEqual(1,len(notes))
            self.assertIn('unclassified deposition extends beyond labelled object height',notes[0])
            self.assertEqual(before,path.read_bytes())

    def test_ironing_counts_toward_labelled_object_height(self):
        lines=block('G0 X-30 Y0 Z32\n;TYPE:Ironing\nG1 X-30 Y5 E1\n', top=10)
        result=self.estimate(lines)
        self.assertEqual('clear',result['status'])
        self.assertAlmostEqual(31.8,result['height'])

    def test_known_collision_takes_precedence_over_unknown_height(self):
        lines=block('G0 X-25 Y0 Z40\n;TYPE:unrecognized_feature\nG1 X-20 E1\n'
                    'G0 X-20 Y0 Z15\n;TYPE:Support\nG1 X20 E1\n')
        self.assertEqual('blocked',self.estimate(lines)['status'])

    def test_low_object_and_unmodelled_command(self):
        self.assertEqual('too_short',self.estimate(block(top=10))['status'])
        with self.assertRaises(ValueError):self.estimate(block('M221 S80\n'))

    def test_z_uncertainty_is_conservative(self):
        lines=block('G0 X-20 Y0 Z30\n;TYPE:Support\nG1 X20 E1\n',top=32)
        self.assertEqual('clear',self.estimate(lines)['status'])
        result=estimate_straight_passage(lambda:iter(lines),(0,0),'floor',bead_width=.4,layer_height=.2,hop_uncertainty=6.2)
        self.assertEqual('uncertain',result['status'])

    def test_definite_collision_overrides_earlier_uncertain_one(self):
        lines=block('G0 X-20 Y0 Z30\n;TYPE:Support\nG1 X20 E1\n'
                    'G0 X-20 Y0 Z15\nG1 X20 E1\n',top=32)
        result=estimate_straight_passage(lambda:iter(lines),(0,0),'floor',
            bead_width=.4,layer_height=.2,hop_uncertainty=6.2)
        self.assertEqual('blocked',result['status'])

if __name__=='__main__':unittest.main()
