"""Nominal clear opening and input handoff; no physical print asserted."""
import math,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
from r2_range_openings import opening
from test_range_openings_geometry import edge_distances

class Recorder:
    def __init__(self):self.lines=[]
    def move(self,*args):pass
    def line(self,x,y,u,v,ep,feed):self.lines.append(((x,y),(u,v)))
    def loop(self,pts,ep,feed):
        self.lines.extend(zip(pts,pts[1:]+pts[:1]))

class RangeOpenings(unittest.TestCase):
    def test_ring_bridges_and_hatch_stay_out_of_opening(self):
        # Check the full bead centreline, not just labelled radius or vertices.
        for kind in ('ROUND','POLYGON','COIN'):
            with self.subTest(kind=kind):
                hole=pp._range_hole_prep(20,(-60,-60,60,60),.4,[],'top',kind=kind,sides=5)
                g=Recorder()
                clipped=pp._range_opening_band(g,hole,.4,1,2400,[((-40,0),(40,0)),((0,-40),(0,40))],bridge=True)
                for a,b in g.lines+clipped:
                    for t in (0,.25,.5,.75,1):
                        x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
                        poly=hole['boundary']
                        ds=[]
                        for p,q in zip(poly,poly[1:]+poly[:1]):
                            dx,dy=q[0]-p[0],q[1]-p[1]
                            ds.append((dx*(y-p[1])-dy*(x-p[0]))/math.hypot(dx,dy))
                        self.assertLessEqual(min(ds),-.199999,'extrusion enters clearance: %s'%kind)

    def test_geometry_is_not_silently_shrunk_to_fit(self):
        for kind in ('ROUND','POLYGON','COIN'):
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'do not fit'):
                pp._range_hole_prep(20,(-10,-10,10,10),.4,[],'top',kind=kind,sides=6)

    def test_floor_and_top_different_kinds_are_generated(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            out,n=pp.make_range(src,1,20,floor=3,top=3,floor_hole=12,top_hole=0,
                floor_hole_kind='POLYGON',floor_hole_sides=5,top_hole_kind='COIN',out_dir=d)
            self.assertEqual(20,n);self.assertTrue(Path(out).is_file())
            self.assertIn('opening edge support',Path(out).read_text())

    def test_macro_handoff_carries_independent_types(self):
        from test_range_texture_handoff import Handoff
        with tempfile.TemporaryDirectory() as d:
            r=Handoff().rig(d);r.register('G4',lambda c:None);r.p['gcode_macro _STATE']['mode']='idle'
            r.p['save_variables']['variables']['preview_file']='part.gcode'
            r.cmd('SET_LAYER_RANGE START=1 END=20 FLOOR=3 TOP=3 FLOOR_HOLE=12 FLOOR_HOLE_KIND=POLYGON FLOOR_HOLE_SIDES=5 TOP_HOLE_KIND=COIN')
            q=r.requests[0]
            self.assertEqual(('POLYGON','5','COIN'),(q['FLOOR_HOLE_KIND'],q['FLOOR_HOLE_SIDES'],q['TOP_HOLE_KIND']))
