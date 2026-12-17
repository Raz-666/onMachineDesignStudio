"""Nominal clear opening and input handoff; no physical print asserted."""
import math,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
from r2_range_openings import opening
from test_range_openings_geometry import edge_distances

class Recorder:
    def __init__(self):self.lines=[];self.hole_keepout=None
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

    def test_serpentine_connector_never_extrudes_into_bead_keepout(self):
        from r2_range_openings import offset
        g=pp._GenE([],True)
        h=pp._range_hole_prep(10,(-30,-30,30,30),.4,[],'top')
        g.hole=(h['cx'],h['cy'],h['r'])
        g.hole_keepout=offset(h['boundary'],.201)
        # Just outside the nominal circle but within half a bead of it.
        g.px,g.py=(-.5,5.1)
        pp._serp_g(g,[((.5,5.1),(1.,6.))],.03,2400,1.)
        self.assertTrue(any(line.startswith('G0 X0.500') for line in g.out))

    def test_bridge_spans_start_at_outer_boundary_and_stop_at_opening(self):
        h=pp._range_hole_prep(0,(-40,-40,40,40),.4,[],'top',kind='COIN')
        g=Recorder()
        segments=[((-35.,0.),(35.,0.)),((0.,-35.),(0.,35.))]
        self.assertEqual([],pp._range_opening_band(g,h,.4,.03,2400,segments,bridge=True))
        # Four clipped halves are emitted before the rim loops, outside first.
        self.assertEqual(4,len(g.lines[:4]))
        for a,b in g.lines[:4]:
            self.assertGreater(math.hypot(*a),34)
            self.assertLess(math.hypot(*b),16)

    def test_explicit_off_ignores_remembered_hole_diameter(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            out,_=pp.make_range(src,1,20,floor=3,top=3,floor_hole=20,top_hole=10,
                                floor_hole_kind='OFF',top_hole_kind='OFF',out_dir=d)
            text=Path(out).read_text()
            self.assertNotIn('R2-RANGE floor opening:',text)
            self.assertNotIn('R2-RANGE top opening:',text)

    def test_outline_internal_void_is_not_accepted(self):
        res=.5;size=120
        grid=[bytearray([1]*size) for _ in range(size)]
        grid[60][60]=0
        with self.assertRaisesRegex(ValueError,'do not fit the outline'):
            pp._range_hole_prep(10,(-30,-30,30,30),.4,[],'floor',
                                grid=(grid,-30,-30,size,size),res=res)

    def test_geometry_is_not_silently_shrunk_to_fit(self):
        for kind in ('ROUND','POLYGON','COIN'):
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'do not fit'):
                pp._range_hole_prep(20,(-10,-10,10,10),.4,[],'top',kind=kind,sides=6)

    def test_invalid_size_is_rejected_not_clamped(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            for value in (91,-1,float('nan')):
                with self.subTest(value=value),self.assertRaisesRegex(ValueError,'invalid floor opening'):
                    pp.make_range(src,1,20,floor=3,floor_hole=value,out_dir=d)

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
