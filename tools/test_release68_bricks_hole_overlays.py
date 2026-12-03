"""Exact support-hole factoring keeps every original resource/geometry gate."""
import unittest,random
from unittest.mock import patch
from shapely.geometry import Polygon,box,Point,MultiPolygon
from r2_catalog import CatalogError
import r2_bricks_overlay_budget as budget


def perforated(n=8):
    return Polygon(box(0,0,3*n,4).exterior,[box(3*i+1,1,3*i+2,3).exterior for i in range(n)])


class HoleOverlays(unittest.TestCase):
    def factored(self,a,b,guard=None):
        guard=guard or budget.SupportOverlays()
        with patch.object(budget,'MAX_PAIR_COORDINATES',210):result=guard.apply('intersection',a,b)
        return result,guard

    def test_exact_direct_intersection_and_input_bytes_unchanged(self):
        a,b=box(-1,-1,25,5),perforated();before=a.wkb,b.wkb
        result,guard=self.factored(a,b)
        self.assertTrue(result.symmetric_difference(a.intersection(b)).is_empty)
        self.assertTrue(result.equals(b));self.assertEqual((a.wkb,b.wkb),before)
        self.assertEqual(len(result.interiors),8)
        self.assertEqual(guard.hole_partitions,1)
        self.assertEqual(guard.receipt()['factored_hole_intersections'],1)

    def test_partial_holes_are_subtracted_not_dropped(self):
        a,b=box(1.5,-1,16,2),perforated()
        result,_=self.factored(a,b)
        self.assertTrue(result.equals(a.intersection(b)))
        self.assertFalse(result.covers(Point(1.75,1.5)))
        self.assertTrue(result.covers(Point(2.5,1.5)))

    def test_operand_order_does_not_change_set(self):
        a,b=box(1.5,-1,16,2),perforated()
        aa,_=self.factored(a,b);bb,_=self.factored(b,a)
        self.assertTrue(aa.equals(bb))

    def test_existing_component_partition_can_factor_a_heavy_member(self):
        a=MultiPolygon([box(-1,-1,25,5),box(30,0,31,1)])
        result,guard=self.factored(a,perforated())
        self.assertTrue(result.equals(a.intersection(perforated())))
        self.assertGreater(guard.partitions,0);self.assertGreater(guard.hole_partitions,0)

    def test_empty_result_and_hole_boundary_contacts(self):
        b=perforated()
        for a in (box(30,0,40,4),box(1,1,2,3),box(1,1,2,2),box(1.1,1.1,1.9,2.9)):
            result,_=self.factored(a,b)
            self.assertTrue(result.equals(a.intersection(b)))

    def test_seeded_exact_oracle_with_overlapping_holes_in_different_operands(self):
        rng=random.Random(68)
        for _ in range(20):
            a=perforated();x=rng.uniform(-1,3)
            b=Polygon(box(x,.25,26,3.75).exterior,[box(3*i+2.1,.5,3*i+2.8,3.5).exterior for i in range(1,7)])
            with patch.object(budget,'MAX_PAIR_COORDINATES',1000):
                result=budget.SupportOverlays().apply('intersection',a,b)
            self.assertTrue(result.symmetric_difference(a.intersection(b)).is_empty)

    def test_small_operation_retains_native_bytes_and_receipt(self):
        a,b=box(-1,-1,25,5),perforated()
        guard=budget.SupportOverlays();result=guard.apply('intersection',a,b)
        self.assertEqual(result.wkb,a.intersection(b).wkb)
        self.assertNotIn('factored_hole_intersections',guard.receipt())

    def test_union_is_not_silently_factored(self):
        with patch.object(budget,'MAX_PAIR_COORDINATES',210):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):
                budget.SupportOverlays().apply('union',box(-1,-1,25,5),perforated())

    def test_oversized_hole_free_pair_remains_blocked(self):
        a=Point(0,0).buffer(10,resolution=64);b=Point(1,1).buffer(10,resolution=64)
        with patch.object(budget,'MAX_PAIR_COORDINATES',210):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):budget.SupportOverlays().apply('intersection',a,b)

    def test_individual_hole_subtraction_keeps_pair_limit(self):
        from math import cos,sin,pi
        hole=[(5+cos(2*pi*i/200),5+sin(2*pi*i/200))for i in range(200)]
        b=Polygon(box(0,0,10,10).exterior,[hole])
        with patch.object(budget,'MAX_PAIR_COORDINATES',210):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):
                budget.SupportOverlays().apply('intersection',box(-1,-1,11,11),b)

    def test_global_work_limit_is_not_reset(self):
        with patch.object(budget,'MAX_PAIR_COORDINATES',210),patch.object(budget,'MAX_OVERLAY_WORK',100):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):
                budget.SupportOverlays().apply('intersection',box(-1,-1,25,5),perforated())

    def test_intermediate_result_limit_is_checked_before_subtraction(self):
        with patch.object(budget,'MAX_PAIR_COORDINATES',210),patch.object(budget,'MAX_RESULT_COORDINATES',4):
            with self.assertRaisesRegex(CatalogError,'Knotenbudget'):
                budget.SupportOverlays().apply('intersection',box(-1,-1,25,5),perforated())

    def test_input_size_limit(self):
        with patch.object(budget,'MAX_PAIR_COORDINATES',210),patch.object(budget,'MAX_STORED_COORDINATES',10):
            with self.assertRaisesRegex(CatalogError,'Index-Knotenbudget'):
                budget.SupportOverlays().apply('intersection',box(-1,-1,25,5),perforated())

    def test_invalid_rings_are_not_repaired(self):
        b=Polygon(box(0,0,20,4).exterior,[box(1,1,5,3).exterior,box(2,1,6,3).exterior]*5)
        self.assertFalse(b.is_valid)
        with patch.object(budget,'MAX_PAIR_COORDINATES',210):
            with self.assertRaisesRegex(CatalogError,'ungueltige'):
                budget.SupportOverlays().apply('intersection',box(-1,-1,25,5),b)

    def test_cancellation_during_subtraction_escapes(self):
        guard=budget.SupportOverlays();original=guard._native
        def interrupted(method,left,right):
            if method=='difference':raise InterruptedError()
            return original(method,left,right)
        with patch.object(guard,'_native',side_effect=interrupted):
            with self.assertRaises(InterruptedError):self.factored(box(-1,-1,25,5),perforated(),guard)


if __name__=='__main__':unittest.main()
