#!/usr/bin/env python3
"""Exact disjoint-component overlays, bounded native work, no source changes."""
from copy import deepcopy
import random
import unittest
from unittest.mock import patch
from shapely.geometry import box,MultiPolygon,Polygon,GeometryCollection,Point
from r2_catalog import CatalogError
import r2_bricks_overlay_budget as budget


def grid(n,offset=0):return MultiPolygon([box(3*i+offset,0,3*i+1+offset,1)for i in range(n)])


class ComponentOverlays(unittest.TestCase):
    def limited(self,guard,a,b):
        with patch.object(budget,'MAX_PAIR_COORDINATES',100):return guard.apply('intersection',a,b)

    def test_sparse_component_intersection_is_exact_not_a_global_budget_rejection(self):
        a,b=grid(100),grid(100,.25);before=a.wkb,b.wkb;guard=budget.SupportOverlays()
        result=self.limited(guard,a,b)
        self.assertTrue(result.equals(a.intersection(b)))
        self.assertEqual((a.wkb,b.wkb),before)
        self.assertEqual(len(result.geoms),100)
        self.assertEqual(guard.pairs,100);self.assertEqual(guard.queries,100)
        self.assertLess(guard.work,5000);self.assertEqual(guard.partitions,1)
        self.assertFalse(guard.receipt()['fragments_deleted'])

    def test_small_operations_keep_original_native_path_and_exact_coordinate_order(self):
        a,b=grid(2),grid(2,.25);guard=budget.SupportOverlays()
        self.assertEqual(guard.apply('intersection',a,b).wkb,a.intersection(b).wkb)
        self.assertEqual(guard.partitions,0)

    def test_polygon_holes_tiny_fragments_point_and_line_contacts_are_not_dropped(self):
        a=MultiPolygon([box(0,0,4,4).difference(box(1,1,3,3)),box(10,0,11,1),box(15,0,16,1),box(20,0,20.001,.001)])
        b=MultiPolygon([box(-1,-1,5,5),box(11,0,12,1),box(16,1,17,2),box(20,0,21,1)])
        result=self.limited(budget.SupportOverlays(),a,b);expected=a.intersection(b)
        self.assertTrue(result.equals(expected));self.assertTrue(result.covers(Point(16,1)))
        self.assertTrue(result.covers(Point(11,.5)))
        self.assertFalse(result.covers(Point(2,2)));self.assertTrue(result.covers(Point(20.0005,.0005)))

    def test_seeded_disjoint_inputs_match_direct_geos_including_empty_results(self):
        rng=random.Random(65)
        for _ in range(40):
            aa=[];bb=[]
            for i in range(20):
                x=4*i;aa.append(box(x,0,x+rng.uniform(.1,2),rng.uniform(.1,2)))
                x+=rng.uniform(-1,1);bb.append(box(x,0,x+.5,1))
            a,b=MultiPolygon(aa),MultiPolygon(bb)
            self.assertTrue(self.limited(budget.SupportOverlays(),a,b).equals(a.intersection(b)))
        result=self.limited(budget.SupportOverlays(),grid(10),grid(10,1000))
        self.assertTrue(result.is_empty)

    def test_component_pair_limit_still_rejects_before_expensive_native_overlay(self):
        a=MultiPolygon([box(0,0,4,4).difference(box(1,1,3,3)),box(10,0,11,1)])
        with patch.object(budget,'MAX_PAIR_COORDINATES',1),patch('shapely.geometry.base.BaseGeometry.intersection',side_effect=AssertionError('no oversized native pair')):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):budget.SupportOverlays().apply('intersection',a,box(0,0,20,20))

    def test_cumulative_work_does_not_reset_between_components_or_logical_calls(self):
        guard=budget.SupportOverlays()
        with patch.object(budget,'MAX_OVERLAY_WORK',250):
            self.limited(guard,grid(5),grid(5,.25))
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):self.limited(guard,grid(5),grid(5,.25))
        self.assertLessEqual(guard.work,250)

    def test_result_budget_rejects_whole_operation_before_reassembly(self):
        with patch.object(budget,'MAX_RESULT_COORDINATES',20),patch('shapely.ops.unary_union',side_effect=AssertionError('must not reassemble oversized result')):
            with self.assertRaisesRegex(CatalogError,'Knotenbudget'):self.limited(budget.SupportOverlays(),grid(10),grid(10,.25))

    def test_query_pair_component_and_input_limits_are_enforced(self):
        for name,limit in [('MAX_COMPONENTS',1),('MAX_COMPONENT_QUERIES',1),('MAX_COMPONENT_PAIRS',1),('MAX_STORED_COORDINATES',1)]:
            with self.subTest(name=name),patch.object(budget,name,limit):
                with self.assertRaises(CatalogError):self.limited(budget.SupportOverlays(),grid(10),grid(10,.25))

    def test_invalid_overlapping_components_are_not_repaired_by_reassembly(self):
        invalid=MultiPolygon([box(0,0,2,2),box(1,1,3,3)])
        with patch.object(budget,'MAX_PAIR_COORDINATES',1):
            with self.assertRaisesRegex(CatalogError,'ungueltige'):budget.SupportOverlays().apply('intersection',invalid,box(0,0,5,5))

    def test_union_and_nonpolygon_overlays_do_not_bypass_original_limits(self):
        for method,a in [('union',grid(10)),('intersection',GeometryCollection([grid(10),Point(100,100)]))]:
            with self.subTest(method=method),patch.object(budget,'MAX_PAIR_COORDINATES',100):
                with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):budget.SupportOverlays().apply(method,a,grid(10))

    def test_cancellation_during_partition_escapes_without_a_partial_success(self):
        calls=[]
        def stop():
            calls.append(1)
            if len(calls)>10:raise InterruptedError()
        with self.assertRaises(InterruptedError):self.limited(budget.SupportOverlays(stop),grid(100),grid(100,.25))

    def test_dense_crossing_components_cannot_turn_partitioning_into_unbounded_work(self):
        a=MultiPolygon([box(i*2,0,i*2+1,80)for i in range(40)])
        b=MultiPolygon([box(0,i*2,80,i*2+1)for i in range(40)])
        guard=budget.SupportOverlays()
        with patch.object(budget,'MAX_COMPONENT_PAIRS',50):
            with self.assertRaisesRegex(CatalogError,'Komponentenpaarbudget'):self.limited(guard,a,b)
        self.assertEqual(guard.pairs,51);self.assertEqual(guard.calls,50)

    def test_real_support_fixture_still_preserves_mesh_and_clearance(self):
        from test_release53_bricks_printing import balcony
        import r2_bricks_gcode as g
        mesh=balcony();before=deepcopy(mesh);plan=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before);self.assertEqual(plan['support']['z_gap_mm'],.2)
        self.assertFalse(plan['support']['support_overlay_budget']['geometry_simplified'])


if __name__=='__main__':unittest.main()
