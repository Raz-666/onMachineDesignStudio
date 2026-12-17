import math
import unittest
from r2_range_openings import opening, offset, outside_segment, COIN_LENGTH, COIN_WIDTH


def edge_distances(poly,cx=0.,cy=0.):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        x,y=b[0]-a[0],b[1]-a[1]
        out.append((x*(cy-a[1])-y*(cx-a[0]))/math.hypot(x,y))
    return out

class OpeningGeometry(unittest.TestCase):
    def test_requested_diameter_is_inscribed_not_vertex_diameter(self):
        for n in (3,4,5,6,7,12,64):
            poly=opening(0,0,'POLYGON',20,n)
            for d in edge_distances(poly):self.assertAlmostEqual(10,d,places=8)
            for d in edge_distances(offset(poly,.2)):self.assertAlmostEqual(10.2,d,places=8)

    def test_round_is_tangent_and_wall_centre_is_half_width_outside(self):
        poly=opening(0,0,'ROUND',20)
        self.assertTrue(all(abs(x-10)<1e-8 for x in edge_distances(poly)))
        self.assertTrue(all(abs(x-10.2)<1e-8 for x in edge_distances(offset(poly,.2))))

    def test_coin_dimensions_and_fixed_size(self):
        p=opening(0,0,'COIN',1,3)
        self.assertAlmostEqual(COIN_LENGTH,max(x for x,y in p)-min(x for x,y in p))
        self.assertAlmostEqual(COIN_WIDTH,max(y for x,y in p)-min(y for x,y in p))
        o=offset(p,.2)
        self.assertAlmostEqual(COIN_LENGTH+.4,max(x for x,y in o)-min(x for x,y in o))
        self.assertAlmostEqual(COIN_WIDTH+.4,max(y for x,y in o)-min(y for x,y in o))

    def test_hatch_clipping_does_not_cross_rectangle(self):
        poly=opening(0,0,'COIN')
        seg=outside_segment((-20,0),(20,0),poly)
        self.assertEqual(2,len(seg));self.assertAlmostEqual(-COIN_LENGTH/2,seg[0][1][0])
        self.assertAlmostEqual(COIN_LENGTH/2,seg[1][0][0])
        self.assertEqual([],outside_segment((-1,0),(1,0),poly))
        self.assertEqual([((-20,10),(20,10))],outside_segment((-20,10),(20,10),poly))

    def test_invalid_specs_are_not_silently_changed(self):
        for params in [('POLYGON',10,2),('POLYGON',10,3.5),('ROUND',float('nan'),6)]:
            with self.assertRaises(ValueError):opening(0,0,*params)
