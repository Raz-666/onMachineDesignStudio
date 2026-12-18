import math
import random
import unittest
from r2_coin_geometry import outside_box_intervals, point_on_segment


class CoinBoxClip(unittest.TestCase):
    def test_multilayer_and_sloping_moves(self):
        lo=(-1,-1,1); hi=(1,1,3)
        self.assertEqual([(0., .25), (.75, 1.)], outside_box_intervals((-2,0,2),(2,0,2),lo,hi))
        self.assertEqual([(0., .25), (.75, 1.)], outside_box_intervals((0,0,0),(0,0,4),lo,hi))
        self.assertEqual([(0., .25), (.75, 1.)], outside_box_intervals((-2,0,0),(2,0,4),lo,hi))
        self.assertEqual([(0.,1.)], outside_box_intervals((-2,0,4),(2,0,4),lo,hi))
        self.assertEqual([],outside_box_intervals((0,0,1),(0,0,3),lo,hi))

    def test_tangency_parallel_and_point(self):
        lo=(0,0,0); hi=(1,1,1)
        self.assertEqual([(0.,.5),(.5,1.)],outside_box_intervals((-1,1,.5),(1,-1,.5),lo,hi))
        self.assertEqual([], outside_box_intervals((0,0,.5),(1,0,.5),lo,hi))
        self.assertEqual([],outside_box_intervals((.5,.5,.5),(.5,.5,.5),lo,hi))
        self.assertEqual([(0.,1.)],outside_box_intervals((2,2,2),(2,2,2),lo,hi))

    def test_clearance_and_reversed_path(self):
        a=(-3,0,0);b=(3,0,0);lo=(-1,-1,-1);hi=(1,1,1)
        self.assertEqual([(0.,.25),(.75,1.)],outside_box_intervals(a,b,lo,hi,.5))
        f=outside_box_intervals((-4,.2,0),(2,.2,0),lo,hi)
        r=outside_box_intervals((2,.2,0),(-4,.2,0),lo,hi)
        for x,y in zip(f,reversed(r)):
            self.assertAlmostEqual(x[0],1-y[1]);self.assertAlmostEqual(x[1],1-y[0])

    def test_invalid_input_rejected(self):
        for a,b,lo,hi,c in [((0,0,0),(1,1,1),(1,0,0),(0,1,1),0),
                           ((0,0,float('nan')),(1,1,1),(0,0,0),(1,1,1),0),
                           ((0,0,0),(1,1,1),(0,0,0),(1,1,1),-1),
                           ((0,0),(1,1,1),(0,0,0),(1,1,1),0)]:
            with self.assertRaises(ValueError):outside_box_intervals(a,b,lo,hi,c)
        for t in (-1,2,math.nan):
            with self.assertRaises(ValueError):point_on_segment((0,0,0),(1,1,1),t)

    def test_random_against_independent_sample_oracle(self):
        rng=random.Random(727)
        lo=(-1,-2,-3); hi=(2,3,4)
        for _ in range(1000):
            a=tuple(rng.uniform(-7,7) for _ in range(3))
            b=tuple(rng.uniform(-7,7) for _ in range(3))
            intervals=outside_box_intervals(a,b,lo,hi)
            for i in range(1,100):
                t=i/100
                p=point_on_segment(a,b,t)
                inside=all(x < y < z for x,y,z in zip(lo,p,hi))
                retained=any(x < t < y for x,y in intervals)
                self.assertEqual(not inside,retained)


class CoinClippedExtrusion(unittest.TestCase):
    def test_crossing_is_split_into_deposit_travel_deposit_with_exact_e(self):
        from r2_coin_geometry import split_extrusion_at_box
        p=split_extrusion_at_box((-4,0,2),(4,0,2),.8,(-1,-1,1),(1,1,3))
        self.assertEqual(['extrude','travel','extrude'],[x['kind'] for x in p])
        self.assertEqual([(-1.,0.,2.),(1.,0.,2.),(4.,0.,2.)],[x['end'] for x in p])
        self.assertAlmostEqual(.6,sum(x['filament'] for x in p))
        self.assertEqual(0,p[1]['filament'])
        self.assertEqual([x['end'] for x in p[:-1]],[x['start'] for x in p[1:]])

    def test_complete_cut_outside_and_clearance(self):
        from r2_coin_geometry import split_extrusion_at_box
        box=((-1,-1,1),(1,1,3))
        self.assertEqual('travel',split_extrusion_at_box((0,0,1),(0,0,3),1,*box)[0]['kind'])
        self.assertEqual('extrude',split_extrusion_at_box((-4,3,2),(4,3,2),1,*box)[0]['kind'])
        p=split_extrusion_at_box((-4,0,2),(4,0,2),.8,*box,clearance=.5)
        self.assertAlmostEqual(-1.5,p[0]['end'][0]);self.assertAlmostEqual(1.5,p[1]['end'][0])
        self.assertAlmostEqual(.5,sum(x['filament'] for x in p))

    def test_sloping_three_dimensional_move_and_tangent(self):
        from r2_coin_geometry import split_extrusion_at_box
        p=split_extrusion_at_box((-2,0,0),(2,0,4),4,(-1,-1,1),(1,1,3))
        self.assertEqual(['extrude','travel','extrude'],[x['kind'] for x in p])
        self.assertEqual((-1.,0.,1.),p[0]['end']);self.assertEqual((1.,0.,3.),p[1]['end'])
        tangent=split_extrusion_at_box((-1,1,.5),(1,-1,.5),2,(0,0,0),(1,1,1))
        self.assertTrue(all(x['kind']=='extrude' for x in tangent));self.assertAlmostEqual(2,sum(x['filament'] for x in tangent))

    def test_bad_filament_and_stationary_moves_fail_closed(self):
        from r2_coin_geometry import split_extrusion_at_box
        for filament in (0,-1,float('nan'),True):
            with self.assertRaises(ValueError):split_extrusion_at_box((0,0,0),(1,0,0),filament,(-1,-1,-1),(1,1,1))
        with self.assertRaises(ValueError):split_extrusion_at_box((0,0,0),(0,0,0),1,(-1,-1,-1),(1,1,1))


class CoinClippedExtrusionOracle(unittest.TestCase):
    def test_random_splits_conserve_path_and_never_extrude_inside(self):
        from r2_coin_geometry import split_extrusion_at_box
        rng=random.Random(522)
        low=(-1.,-2.,-3.);high=(2.,3.,4.)
        for _ in range(1000):
            start=tuple(rng.uniform(-7,7) for _ in range(3))
            end=tuple(rng.uniform(-7,7) for _ in range(3))
            total=rng.uniform(.1,3.)
            pieces=split_extrusion_at_box(start,end,total,low,high)
            self.assertEqual(start,pieces[0]['start']);self.assertEqual(end,pieces[-1]['end'])
            for previous,following in zip(pieces,pieces[1:]):
                for x,y in zip(previous['end'],following['start']):self.assertAlmostEqual(x,y)
            pathlen=math.dist(start,end)
            self.assertAlmostEqual(pathlen,sum(math.dist(p['start'],p['end']) for p in pieces),places=8)
            for p in pieces:
                middle=tuple((a+b)/2 for a,b in zip(p['start'],p['end']))
                inside=all(a < x < b for a,x,b in zip(low,middle,high))
                self.assertEqual(inside,p['kind']=='travel')
                expected=total*math.dist(p['start'],p['end'])/pathlen if p['kind']=='extrude' else 0.
                self.assertAlmostEqual(expected,p['filament'],places=8)

if __name__=='__main__':unittest.main()
