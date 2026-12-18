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

if __name__=='__main__':unittest.main()
