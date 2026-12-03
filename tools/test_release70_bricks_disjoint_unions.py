#!/usr/bin/env python3
"""Exact disjoint support unions, never higher native arrangement limits."""
import random
import unittest
from unittest.mock import patch
from shapely.geometry import box,Polygon,MultiPolygon,Point,GeometryCollection
from r2_catalog import CatalogError
import r2_bricks_overlay_budget as budget


class DisjointUnions(unittest.TestCase):
    def limited(self,guard,a,b):
        with patch.object(budget,'MAX_PAIR_COORDINATES',20):
            return guard.apply('union',a,b)

    def test_disjoint_union_needs_no_native_overlay_and_preserves_each_ring(self):
        a=box(0,0,4,4).difference(box(1,1,3,3));b=box(8,0,10,2)
        expected=a.union(b);before=a.wkb,b.wkb;guard=budget.SupportOverlays()
        with patch('shapely.geometry.base.BaseGeometry.union',side_effect=AssertionError('no native arrangement')):
            result=self.limited(guard,a,b)
        self.assertTrue(result.equals(expected));self.assertEqual((a.wkb,b.wkb),before)
        self.assertEqual([p.wkb for p in result.geoms],[a.wkb,b.wkb])
        self.assertEqual(guard.calls,0);self.assertEqual(guard.disjoint_unions,1)
        self.assertEqual(guard.work,2*(budget.coordinates(a)+budget.coordinates(b)))
        self.assertEqual(guard.receipt()['disjoint_polygon_unions'],1)

    def test_overlapping_envelopes_can_still_have_disjoint_material_in_hole(self):
        a=box(0,0,10,10).difference(box(1,1,9,9));b=box(3,3,7,7)
        guard=budget.SupportOverlays();result=self.limited(guard,a,b)
        self.assertTrue(result.equals(a.union(b)));self.assertEqual(guard.disjoint_unions,1)
        self.assertFalse(result.covers(Point(2,2)));self.assertTrue(result.covers(Point(5,5)))

    def test_same_envelopes_do_not_establish_disjointness_or_invent_holes(self):
        a=box(0,0,10,10).difference(box(1,1,9,9));b=box(0,0,10,10)
        with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):
            self.limited(budget.SupportOverlays(),a,b)

    def test_touching_edges_points_and_positive_overlaps_still_require_native_work(self):
        a=box(0,0,1,1)
        for b in [box(1,0,2,1),box(1,1,2,2),box(.5,.5,2,2),a]:
            guard=budget.SupportOverlays()
            with self.subTest(wkt=b.wkt),self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):
                self.limited(guard,a,b)
            self.assertEqual(guard.disjoint_unions,0);self.assertEqual(guard.calls,0)

    def test_small_native_unions_remain_byte_identical(self):
        for a,b in [(box(0,0,1,1),box(2,0,3,1)),(box(0,0,2,2),box(1,1,3,3))]:
            guard=budget.SupportOverlays();result=guard.apply('union',a,b)
            self.assertEqual(result.wkb,a.union(b).wkb);self.assertEqual(guard.calls,1)
            self.assertNotIn('disjoint_polygon_unions',guard.receipt())

    def test_disjoint_components_and_tiny_fragments_are_all_preserved(self):
        a=MultiPolygon([box(0,0,1,1),box(4,0,5,1)]);b=MultiPolygon([box(2,0,3,1),box(6,0,6.000001,.000001)])
        result=self.limited(budget.SupportOverlays(),a,b)
        self.assertTrue(result.equals(a.union(b)));self.assertEqual(len(result.geoms),4)
        self.assertEqual(sorted(p.wkb for p in result.geoms),sorted(p.wkb for p in (*a.geoms,*b.geoms)))

    def test_invalid_inputs_are_not_healed_by_disjoint_reassembly(self):
        a=MultiPolygon([box(0,0,2,2),box(1,1,3,3)])
        with self.assertRaisesRegex(CatalogError,'ungueltige'):
            self.limited(budget.SupportOverlays(),a,box(10,0,11,1))

    def test_nonpolygon_input_is_not_dropped_or_promoted_to_material(self):
        a=GeometryCollection([box(0,0,2,2),Point(20,20)])
        with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):
            self.limited(budget.SupportOverlays(),a,box(10,0,11,1))

    def test_result_input_and_component_caps_reject_before_success(self):
        a,b=box(0,0,1,1),box(2,0,3,1)
        for name,value in [('MAX_RESULT_COORDINATES',9),('MAX_STORED_COORDINATES',9),('MAX_COMPONENTS',1)]:
            with self.subTest(setting=name),patch.object(budget,name,value):
                guard=budget.SupportOverlays()
                with self.assertRaises(CatalogError):self.limited(guard,a,b)
                self.assertEqual(guard.disjoint_unions,0)

    def test_cumulative_work_does_not_reset_between_disjoint_unions(self):
        guard=budget.SupportOverlays();a,b=box(0,0,1,1),box(2,0,3,1)
        with patch.object(budget,'MAX_OVERLAY_WORK',35):
            self.limited(guard,a,b)
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):self.limited(guard,a,b)
        self.assertLessEqual(guard.work,35);self.assertEqual(guard.disjoint_unions,1)

    def test_native_pair_and_all_other_budget_constants_remain_unchanged(self):
        self.assertEqual((budget.MAX_PAIR_COORDINATES,budget.MAX_OVERLAY_WORK,
                          budget.MAX_RESULT_COORDINATES,budget.MAX_STORED_COORDINATES,
                          budget.MAX_COMPONENTS,budget.MAX_COMPONENT_QUERIES,budget.MAX_COMPONENT_PAIRS),
                         (2000000,50000000,65536,250000,4096,32768,32768))

    def test_cancel_is_not_translated_to_partial_union_success(self):
        calls=[]
        def stop():
            calls.append(1)
            if len(calls)==4:raise InterruptedError('cancel')
        guard=budget.SupportOverlays(stop)
        with self.assertRaises(InterruptedError):self.limited(guard,box(0,0,1,1),box(2,0,3,1))
        self.assertEqual(guard.disjoint_unions,0)

    def test_seeded_sparse_unions_equal_direct_geos_without_coordinate_changes(self):
        rng=random.Random(70)
        for _ in range(40):
            a=MultiPolygon([box(4*i,0,4*i+rng.uniform(.1,1),1)for i in range(10)])
            b=MultiPolygon([box(4*i+2,0,4*i+2+rng.uniform(.1,1),1)for i in range(10)])
            result=self.limited(budget.SupportOverlays(),a,b)
            self.assertTrue(result.equals(a.union(b)))
            self.assertEqual(sorted(p.wkb for p in result.geoms),sorted(p.wkb for p in (*a.geoms,*b.geoms)))


if __name__=='__main__':unittest.main()
