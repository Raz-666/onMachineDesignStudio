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

    def test_coin_short_travel_retracts_only_when_it_crosses_the_slot(self):
        from r2_range_openings import offset
        h=pp._range_hole_prep(0,(-30,-30,30,30),.4,[],'top',kind='COIN')
        g=pp._GenE([],True);g.hole=(h['cx'],h['cy'],h['r'])
        g.hole_keepout=offset(h['boundary'],.201)
        g.px,g.py=(0,5)
        g.move(1,5,4800) # inside the old bounding circle, but outside the slot
        self.assertFalse(any(line.startswith('G1 E-') for line in g.out))
        g.out.clear();g.px,g.py=(0,-2.5)
        g.move(0,2.5,4800)
        self.assertTrue(any(line.startswith('G1 E-') for line in g.out))

    def test_outline_internal_void_is_not_accepted(self):
        res=.5;size=120
        grid=[bytearray([1]*size) for _ in range(size)]
        grid[60][60]=0
        with self.assertRaisesRegex(ValueError,'do not fit the outline'):
            pp._range_hole_prep(10,(-30,-30,30,30),.4,[],'floor',
                                grid=(grid,-30,-30,size,size),res=res)

    def test_coin_search_moves_off_internal_void_without_shrinking(self):
        res=.5;nx=120;ny=100
        grid=[bytearray([1]*nx) for _ in range(ny)]
        grid[ny//2][nx//2]=0
        notes=[]
        hole=pp._range_coin_opening(0,(-30,-25,30,25),.4,notes,'floor',
                                   grid=(grid,-30,-25,nx,ny),res=res)
        self.assertNotEqual((0,0),(hole['cx'],hole['cy']))
        self.assertIn('shifted',notes[0])
        xs=[x for x,y in hole['boundary']];ys=[y for x,y in hole['boundary']]
        self.assertAlmostEqual(27.75,max(xs)-min(xs))
        self.assertAlmostEqual(4.20,max(ys)-min(ys))

    def test_coin_search_rotates_when_only_y_axis_fits(self):
        notes=[]
        hull=[(-9,-30),(9,-30),(9,30),(-9,30)]
        hole=pp._range_coin_opening(0,(-9,-30,9,30),.4,notes,'top',poly=hull)
        self.assertEqual('Y',hole['coin_axis'])
        xs=[x for x,y in hole['boundary']];ys=[y for x,y in hole['boundary']]
        self.assertAlmostEqual(4.20,max(xs)-min(xs))
        self.assertAlmostEqual(27.75,max(ys)-min(ys))
        self.assertTrue(any('rotated 90' in note for note in notes))
        g=Recorder()
        clipped=pp._range_opening_band(g,hole,.4,1,2400,[((-8,0),(8,0)),((0,-29),(0,29))],bridge=True)
        self.assertEqual([],clipped)
        for a,b in g.lines:
            for t in (0,.25,.5,.75,1):
                x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t
                self.assertFalse(abs(x)<2.10 and abs(y)<13.875)

    def test_coin_search_never_fabricates_fit_when_all_cells_empty(self):
        rows=[bytearray(80) for _ in range(80)]
        with self.assertRaisesRegex(ValueError,'do not fit'):
            pp._range_coin_opening(0,(-20,-20,20,20),.4,[],'top',
                                   grid=(rows,-20,-20,80,80),res=.5)

    def test_geometry_is_not_silently_shrunk_to_fit(self):
        for kind in ('ROUND','POLYGON','COIN'):
            with self.subTest(kind=kind),self.assertRaisesRegex(ValueError,'do not fit'):
                pp._range_hole_prep(20,(-10,-10,10,10),.4,[],'top',kind=kind,sides=6)

    def test_small_round_and_high_sided_openings_keep_inner_perimeter(self):
        for kind,sides in (('ROUND',6),('POLYGON',64)):
            with self.subTest(kind=kind):
                h=pp._range_hole_prep(.5,(-20,-20,20,20),.4,[],'floor',kind=kind,sides=sides)
                g=pp._GenE([],True)
                pp._range_opening_band(g,h,.4,.03,2400,[])
                extrusions=[line for line in g.out if line.startswith('G1 X')]
                self.assertGreaterEqual(len(extrusions),len(h['boundary']))

    def test_invalid_size_is_rejected_not_clamped(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            for value in (91,-1,float('nan')):
                with self.subTest(value=value),self.assertRaisesRegex(ValueError,'invalid floor opening'):
                    pp.make_range(src,1,20,floor=3,floor_hole=value,out_dir=d)

    def test_floor_and_top_different_kinds_are_generated(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            out,n=pp.make_range(src,1,20,floor=3,top=3,floor_hole=12,top_hole=10,
                floor_hole_kind='POLYGON',floor_hole_sides=5,top_hole_kind='ROUND',out_dir=d)
            self.assertEqual(20,n);self.assertTrue(Path(out).is_file())
            self.assertIn('opening edge support',Path(out).read_text())

    def test_complete_generated_layers_keep_the_actual_bead_outside(self):
        from r2_range_openings import opening,offset,outside_segment
        # Scan written motion, including serpentine links and first-cap bridges.
        # The fixture's nominal center is fixed by its generated 80 mm square.
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            for kind in ('ROUND','POLYGON'):
                with self.subTest(kind=kind):
                    out,_=pp.make_range(src,1,20,floor=3,top=3,
                        floor_hole=12,top_hole=12,floor_hole_kind=kind,top_hole_kind=kind,
                        floor_hole_sides=5,top_hole_sides=5,out_dir=d)
                    # 0.65-mm LINE_WIDTH in the generated shape; allow 2 µm
                    # for the machine coordinates' three-decimal rounding.
                    keepout=offset(opening(110,107,kind,12,5),.325-.002)
                    state=pp._FeatureExtrusionState();active=False;checked=0
                    for line in Path(out).read_text().splitlines():
                        if line.startswith('LAYER_MARK'):
                            active=('R2-RANGE raft layer' in line or 'R2-RANGE cap layer' in line)
                        old=(state.x,state.y);delta=state.feed(line)
                        if active and delta is not None and delta>1e-7 and state.xy_moved and None not in (*old,state.x,state.y):
                            end=(state.x,state.y);length=math.dist(old,end)
                            pieces=outside_segment(old,end,keepout)
                            covered=sum(math.dist(a,b) for a,b in pieces)
                            self.assertGreaterEqual(covered+.002,length,(kind,line,old,end))
                            checked+=1
                    self.assertGreater(checked,100)

    def test_macro_handoff_carries_independent_types(self):
        from test_range_texture_handoff import Handoff
        with tempfile.TemporaryDirectory() as d:
            r=Handoff().rig(d);r.register('G4',lambda c:None);r.p['gcode_macro _STATE']['mode']='idle'
            r.p['save_variables']['variables']['preview_file']='part.gcode'
            r.cmd('SET_LAYER_RANGE START=1 END=20 FLOOR=3 TOP=3 FLOOR_HOLE=12 FLOOR_HOLE_KIND=POLYGON FLOOR_HOLE_SIDES=5 TOP_HOLE_KIND=COIN')
            q=r.requests[0]
            self.assertEqual(('POLYGON','5','COIN'),(q['FLOOR_HOLE_KIND'],q['FLOOR_HOLE_SIDES'],q['TOP_HOLE_KIND']))

class CoinTestOutput(unittest.TestCase):
    def test_coin_output_for_floor_and_top_keeps_source(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            before=Path(src).read_bytes()
            for side in ('floor','top'):
                with self.subTest(side=side):
                    params={side+'_hole_kind':'COIN'}
                    out,_=pp.make_range(src,1,20,floor=3,top=3,out_dir=d,**params)
                    text=Path(out).read_text()
                    self.assertIn('R2-RANGE %s opening: COIN 27.75x4.20mm' % side,text)
                    self.assertIn('roof not checked',text)
                    self.assertIn('COIN %s path estimate:' % side,text)
                    self.assertIn('COIN test: removed infill in XY column',text)
                    self.assertEqual(before,Path(src).read_bytes())
                    self.assertIn('INFILL-SPARSE',text)

    def test_narrow_shape_produces_rotated_floor_and_top_slot(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=18,size_y=60,height=5,walls=2,out_dir=d)
            before=Path(src).read_bytes()
            for side in ('floor','top'):
                out,_=pp.make_range(src,1,20,floor=3,top=3,out_dir=d,**{side+'_hole_kind':'COIN'})
                text=Path(out).read_text()
                self.assertIn('rotated 90 degrees',text)
                self.assertIn('COIN %s path estimate:' % side,text)
                self.assertIn('R2-RANGE %s opening: COIN 27.75x4.20mm' % side,text)
                self.assertEqual(before,Path(src).read_bytes())
                import re
                from r2_range_openings import offset,outside_segment
                match=re.search(r'COIN rotated 90 degrees, center ([-0-9.]+),([-0-9.]+)',text)
                self.assertIsNotNone(match)
                center=tuple(float(v) for v in match.groups())
                keepout=offset(opening(*center,kind='COIN',coin_axis='Y'),.325-.002)
                state=pp._FeatureExtrusionState();active=False;checked=0
                for line in text.splitlines():
                    if line.startswith('LAYER_MARK'):
                        active=('R2-RANGE '+('raft' if side=='floor' else 'cap')+' layer' in line)
                    old=(state.x,state.y);delta=state.feed(line)
                    if active and delta is not None and delta>1e-7 and state.xy_moved and None not in (*old,state.x,state.y):
                        end=(state.x,state.y);length=math.dist(old,end)
                        covered=sum(math.dist(a,b) for a,b in outside_segment(old,end,keepout))
                        self.assertGreaterEqual(covered+.002,length,(side,line,old,end))
                        checked+=1
                self.assertGreater(checked,100)

    def test_floor_and_top_columns_are_processed_and_reported_separately(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            actual=pp._anchor_bbox
            calls=[]
            def distinct_anchor(anchor,mask,res):
                box=actual(anchor,mask,res)
                # Only alter the anchor used for the later top body rewrite;
                # opening geometry remains the real generated shape.
                calls.append(box)
                if len(calls)==4 and box:
                    return tuple(x+1 for x in box)
                return box
            cuts=[]
            def record(path,box,**kwargs):
                cuts.append(box)
                return (1,'') if len(cuts)==1 else (0,'test second cut failed')
            with patch.object(pp,'_anchor_bbox',side_effect=distinct_anchor), \
                 patch.object(pp,'_range_coin_hollow_column',side_effect=record):
                out,_=pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='COIN',top_hole_kind='COIN',out_dir=d)
            text=Path(out).read_text()
            self.assertEqual(2,len(cuts))
            self.assertNotEqual(cuts[0],cuts[1])
            self.assertIn('1 moves (floor)',text)
            self.assertIn('COIN top body unchanged - test second cut failed',text)

    def test_hollowing_preserves_walls_and_reduces_body_infill(self):
        from r2_coin_path import reconstruct_deposition
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,walls=2,out_dir=d)
            ref,_=pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='OFF',out_dir=d)
            out,_=pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='COIN',out_dir=d)
            def body(path):
                lines=Path(path).read_text().splitlines()
                a=next(i for i,x in enumerate(lines) if x.startswith('PRINT_START'))+1
                b=next(i for i,x in enumerate(lines) if x.startswith('PRINT_END'))
                return lines[a:b]
            options=dict(initial_retract=0,paired_r2_retract=True,r2_zhop_disabled=True)
            before=reconstruct_deposition(body(ref),**options)
            after=reconstruct_deposition(body(out),**options)
            for role in ('WALL-OUTER','WALL-INNER','SUPPORT'):
                self.assertEqual([(s['start'],s['end'],s['e']) for s in before if s['role']==role],
                                 [(s['start'],s['end'],s['e']) for s in after if s['role']==role])
            self.assertLess(sum(s['e'] for s in after if s['role']=='INFILL-SPARSE'),
                            sum(s['e'] for s in before if s['role']=='INFILL-SPARSE'))
            self.assertIn('removed infill in XY column',Path(out).read_text())

    def test_unsupported_processing_keeps_slot_and_discards_partial_hollow(self):
        from unittest.mock import patch
        import r2_coin_path
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=5,walls=2,out_dir=d)
            before=Path(src).read_bytes()
            with patch.object(r2_coin_path,'MAX_LINES',10):
                out,_=pp.make_range(src,1,20,floor=3,top=3,floor_hole_kind='COIN',out_dir=d)
            text=Path(out).read_text()
            self.assertIn('floor opening: COIN',text)
            self.assertIn('body unchanged - coin input line limit exceeded',text)
            self.assertNotIn('removed infill in XY column',text)
            self.assertEqual(Path(src).read_bytes(),before)
            self.assertFalse(list(Path(d).glob('.r2coin-*')))

    def test_coin_is_independent_of_round_or_polygon_other_side(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=80,size_y=80,height=5,walls=2,out_dir=d)
            out,_=pp.make_range(src,1,20,floor=3,top=3,top_hole=12,
                floor_hole_kind='COIN',top_hole_kind='POLYGON',out_dir=d)
            text=Path(out).read_text()
            self.assertIn('floor opening: COIN',text)
            self.assertIn('top opening: POLYGON',text)
