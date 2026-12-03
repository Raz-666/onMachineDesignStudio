#!/usr/bin/env python3
"""Alternate hatch contracts; fixtures are NOT catalogue replacement geometry."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from shapely.geometry import box,Point,LineString,Polygon
import r2_bricks_gcode as g
import r2_bricks_hatch as hatches
import r2_bricks_support_model as model
from r2_catalog import CatalogError
from r2_bricks_support import deposited
from test_release53_bricks_printing import balcony
from test_release58_bricks_removal import open_bore


def fixture():
    shape=box(0,0,12,8);width=.432
    walls=[list(shape.buffer(-width/2,join_style=2).exterior.coords)]
    core=shape.buffer(-width*1.35,join_style=2)
    horizontal=g.hatch(core,width,False);vertical=g.hatch(core,width,True)
    substrate=shape.difference(Point(horizontal[1][0]).buffer(.25)).difference(Point(vertical[1][0]).buffer(.25))
    return shape,width,walls,core,horizontal,vertical,substrate


class AnchoredHatch(unittest.TestCase):
    def test_both_axes_fail_but_diagonal_has_real_anchors(self):
        shape,width,walls,core,old,vertical,substrate=fixture();before=deepcopy((shape,walls,old))
        for fill in (old,vertical):
            with self.assertRaises(CatalogError):g.supported(walls+fill,substrate,.2)
        fill,bridge,angle=hatches.anchored(shape,walls,old,substrate,.2,width)
        self.assertEqual(angle,45);self.assertEqual(bridge,g.supported(walls+fill,substrate,.2))
        self.assertTrue(fill)
        for path in fill:self.assertLess(LineString(path).difference(core.buffer(1e-10)).length,1e-9)
        self.assertEqual((shape,walls,old),before)

    def test_original_valid_paths_are_kept_by_identity_without_any_rotation(self):
        shape,width,walls,core,old,_,_=fixture()
        with patch('shapely.affinity.rotate',side_effect=AssertionError('no speculative search')):
            fill,bridge,angle=hatches.anchored(shape,walls,old,shape,.2,width)
        self.assertIs(fill,old);self.assertEqual(bridge,0.);self.assertIsNone(angle)

    def test_bad_walls_cannot_be_fixed_by_changing_infill(self):
        shape,width,walls,_,old,_,_=fixture()
        with patch('shapely.affinity.rotate',side_effect=AssertionError('cannot fix walls')):
            with self.assertRaises(CatalogError):hatches.anchored(shape,walls,old,Polygon(),.2,width)

    def test_no_candidate_silently_deletes_bad_paths(self):
        shape,width,walls,_,old,_,substrate=fixture()
        with patch.object(hatches,'ANGLES',(0,90)),patch('r2_bricks_hatch_tails.MAX_TAIL_WIDTHS',0):
            with self.assertRaises(CatalogError):hatches.anchored(shape,walls,old,substrate,.2,width)
        self.assertTrue(old)

    def test_real_hole_stays_outside_all_alternate_paths(self):
        shape,width,walls,_,old,_,substrate=fixture()
        hole=box(5,3,7,5);shape=shape.difference(hole);substrate=substrate.difference(hole)
        center=shape.buffer(-width/2,join_style=2)
        walls=[list(center.exterior.coords)]+[list(r.coords)for r in center.interiors]
        old=g.hatch(shape.buffer(-width*1.35,join_style=2),width,False)
        fill,_,angle=hatches.anchored(shape,walls,old,substrate,.2,width)
        self.assertIsNotNone(angle)
        for path in fill:self.assertTrue(LineString(path).intersection(hole).is_empty)

    def test_fixed_search_bound_and_cancellation(self):
        self.assertEqual(len(hatches.ANGLES),8)
        shape,width,walls,_,old,_,substrate=fixture();calls=[]
        def stop():calls.append(1);raise InterruptedError()
        with self.assertRaises(InterruptedError):hatches.anchored(shape,walls,old,substrate,.2,width,stop)
        self.assertEqual(len(calls),1)

    def test_existing_hatch_work_budget_is_not_swallowed(self):
        shape,width,walls,_,old,_,substrate=fixture()
        with patch.object(g,'hatch',side_effect=CatalogError('test hatch budget')):
            with self.assertRaisesRegex(CatalogError,'hatch budget'):
                hatches.anchored(shape,walls,old,substrate,.2,width)


class ModelFinalization(unittest.TestCase):
    @staticmethod
    def marker(shape,walls,old,substrate,h,width,tick):
        # Valid identical extrusion footprint but a test-only change marker
        # exercises final-bead revalidation even on the ordinary fixture.
        return [list(reversed(p))for p in old],g.supported(walls+old,substrate,h),180

    def test_changed_hatch_rechecks_every_start_with_final_actual_beads(self):
        mesh=balcony();before=deepcopy(mesh);real=model._model_start
        with patch('r2_bricks_hatch.anchored',side_effect=self.marker),patch.object(model,'_model_start',wraps=real) as starts:
            p=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before);self.assertTrue(p['support']['source_hatch_changes'])
        count=sum(bool(l['support_walls']or l['support_fill'])for l in p['layers'])
        self.assertEqual(starts.call_count,count+len(p['layers']))
        self.assertEqual(p['moves'],sum(len(path)-1 for l in p['layers']for key in ('walls','fill','support_walls','support_fill')for path in l[key]))
        for n,layer in enumerate(p['layers']):
            previous=deposited(p['layers'][n-1]['support_walls']+p['layers'][n-1]['support_fill'],p['width']) if n else Polygon()
            base=deposited(p['layers'][n-2]['walls']+p['layers'][n-2]['fill'],p['width']) if n>=2 else Polygon()
            on_model,bridge=real(layer['support_walls']+layer['support_fill'],previous,base,p['layer_h'],n)
            self.assertEqual(layer['support_on_model'],on_model);self.assertEqual(layer['support_bridge_mm'],bridge)

    def test_final_base_failure_rejects_plan_not_just_stale_initial_base(self):
        mesh=balcony();real=model._model_start;calls=0
        def reject_final(*args):
            nonlocal calls
            calls+=1
            if calls>6:raise CatalogError('test final actual source base failed')
            return real(*args)
        # _attach directly isolates one candidate; public attach retries a
        # separately validated expanded footprint after a candidate failure.
        p=g._plan(mesh,.2,.4,lambda:None,permit_support=True)
        with patch('r2_bricks_hatch.anchored',side_effect=self.marker),patch.object(model,'_model_start',side_effect=reject_final):
            with self.assertRaisesRegex(CatalogError,'final actual source base'):
                model._attach(p,lambda:None,False)

    def test_downward_extraction_gets_final_hatch_ink_not_initial_plan_ink(self):
        import r2_bricks_removal as removal
        real=removal.downward;seen=[]
        def check(ink,coverage,tick,**kw):
            seen.append(deepcopy(ink));return real(ink,coverage,tick,**kw)
        with patch('r2_bricks_hatch.anchored',side_effect=self.marker),patch.object(removal,'downward',side_effect=check):
            p=g.plan(open_bore(),.2,.4,support_mode='MODEL')
        self.assertTrue(seen);self.assertTrue(p['support']['downward_removal']['whole_support_checked'])
        for layer,ink in zip(p['layers'],seen[-1]):
            self.assertTrue(ink.equals_exact(deposited(layer['walls']+layer['fill'],p['width']),1e-9))

    def test_more_hatch_moves_cannot_bypass_combined_budget(self):
        mesh=balcony();p=g._plan(mesh,.2,.4,lambda:None,permit_support=True)
        def huge(shape,walls,old,substrate,h,width,tick):
            return old*10000,0.,45
        with patch('r2_bricks_hatch.anchored',side_effect=huge),patch.object(g,'MAX_MOVES',100000):
            with self.assertRaisesRegex(CatalogError,'Bahnbudget'):model._attach(p,lambda:None,False)

    def test_unchanged_model_plan_has_no_spurious_changes(self):
        p=g.plan(balcony(),.2,.4,support_mode='MODEL')
        self.assertEqual(p['support']['source_hatch_changes'],[])
        self.assertFalse(p['support']['physical_removal_verified'])
        self.assertAlmostEqual(p['support']['xy_gap_mm'],.432)
        self.assertAlmostEqual(p['support']['z_gap_mm'],.2)


if __name__=='__main__':unittest.main()
