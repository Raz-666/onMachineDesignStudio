"""Bounded 3-D coin surface heuristic; never a physical fit/strength proof."""
import math
import unittest
from r2_coin_surface import propose_top_slot


def patch(x0, x1, y0, y1, z, role='SURFACE-TOP'):
    # Horizontal bead centrelines one mm apart, covering sampled centres.
    return [dict(start=(float(x0)+.5,y+.5,float(z)),end=(float(x1)-.5,y+.5,float(z)),
                 role=role) for y in range(y0,y1)]


class SurfaceSearch(unittest.TestCase):
    def search(self,segs,**kw):
        return propose_top_slot(segs,bead_width=1.,depth=1.,clearance=.1,**kw)

    def test_high_island_is_skipped_when_too_small_and_orientation_is_considered(self):
        lower=patch(0,8,0,40,5)
        high=patch(0,5,0,5,20)
        c=self.search(lower+high)
        self.assertIsNotNone(c)
        self.assertEqual('Y',c['axis'])
        self.assertEqual((5.,5.),(c['surface_min'],c['surface_max']))
        self.assertAlmostEqual(4.2,c['upper'][0]-c['lower'][0])
        self.assertAlmostEqual(27.75,c['upper'][1]-c['lower'][1])
        self.assertAlmostEqual(4.,c['lower'][2])

    def test_high_full_patch_wins_and_solid_is_honestly_only_a_candidate(self):
        c=self.search(patch(0,40,0,8,2)+patch(50,90,0,8,12,'INFILL-SOLID'))
        self.assertEqual('X',c['axis']);self.assertEqual(12.,c['surface_min'])
        self.assertGreaterEqual(c['lower'][0],50.)

    def test_protected_wall_and_support_in_slot_are_not_cut(self):
        base=patch(0,40,0,8,5)
        self.assertIsNotNone(self.search(base))
        for role in ('WALL-OUTER','WALL-INNER','SUPPORT','CUSTOM',None):
            obstacle={'start':(20.,-2.,5.),'end':(20.,10.,5.),'role':role}
            with self.subTest(role=role):self.assertIsNone(self.search(base+[obstacle]))

    def test_top_obstruction_and_missing_surface_are_not_silently_accepted(self):
        base=patch(0,40,0,8,5)
        overhead={'start':(20.,-2.,9.),'end':(20.,10.,9.),'role':'INFILL-SPARSE'}
        self.assertIsNone(self.search(base+[overhead]))
        self.assertIsNone(self.search([]))
        # A missing line through the entire thin dimension removes every
        # continuous candidate in a narrow patch.
        self.assertIsNone(self.search([s for i,s in enumerate(base) if i != 3]))

    def test_sloped_surface_is_ranked_by_lowest_sample_and_bounded_by_span(self):
        slope=[{'start':(0.5,y+.5,5+y*.02), 'end':(39.5,y+.5,5.39+y*.02),
                'role':'SURFACE-TOP'} for y in range(8)]
        c=self.search(slope,max_height_span=1.)
        self.assertIsNotNone(c)
        self.assertGreater(c['surface_max'],c['surface_min'])
        self.assertLessEqual(c['surface_max']-c['surface_min'],1.)
        self.assertIsNone(self.search(slope,max_height_span=.01))

    def test_resource_and_numeric_limits_fail_closed(self):
        segs=patch(0,40,0,8,5)
        for kw in ({'bead_width':0},{'depth':math.nan},{'clearance':-1},
                   {'cell_size':0},{'max_height_span':math.inf},{'rim_cells':True}):
            args=dict(bead_width=1.,depth=1.,clearance=.1);args.update(kw)
            with self.subTest(kw=kw),self.assertRaises(ValueError):propose_top_slot(segs,**args)
        with self.assertRaisesRegex(ValueError,'grid'):
            self.search([{'start':(0.,0.,1.),'end':(100000.,100000.,1.),'role':'SURFACE-TOP'}])
        from itertools import repeat
        with self.assertRaisesRegex(ValueError,'segment limit'):
            self.search(repeat({'start':(0.,0.,1.),'end':(1.,1.,1.),'role':'SURFACE-TOP'},200001))
        for seg in ({'start':(float('nan'),0,1),'end':(1,1,1),'role':'SURFACE-TOP'},
                    {'start':(0,0),'end':(1,1,1),'role':'SURFACE-TOP'}):
            with self.assertRaisesRegex(ValueError,'invalid reconstructed'):self.search([seg])


if __name__=='__main__':unittest.main()
