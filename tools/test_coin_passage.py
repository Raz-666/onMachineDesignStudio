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
