#!/usr/bin/env python3
"""No unbounded support overlays and no trimmed-success material output."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from shapely.geometry import box,Polygon,MultiPolygon,LineString,Point,GeometryCollection
from r2_catalog import CatalogError
import r2_bricks_overlay_budget as budget


class OverlayBudget(unittest.TestCase):
    def test_exact_intersection_and_union_no_simplification_or_fragment_loss(self):
        a=box(0,0,5,5).difference(box(1,1,2,2));b=box(3,3,7,7).union(box(100,100,100.01,100.01))
        before=(a.wkb,b.wkb);guard=budget.SupportOverlays()
        for operation in ('union','intersection'):
            result=guard.apply(operation,a,b)
            self.assertTrue(result.equals_exact(getattr(a,operation)(b),0))
        self.assertEqual((a.wkb,b.wkb),before)
        receipt=guard.receipt();self.assertEqual(receipt['overlay_calls'],2)
        self.assertFalse(receipt['geometry_simplified']);self.assertFalse(receipt['fragments_deleted'])

    def test_pair_work_limit_checked_before_native_overlay(self):
        a=box(0,0,1,1)
        with patch.object(budget,'MAX_PAIR_COORDINATES',1),patch('shapely.geometry.base.BaseGeometry.intersection',side_effect=AssertionError('must reject BEFORE native overlay')):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):budget.SupportOverlays().apply('intersection',a,a)

    def test_cumulative_work_limit_not_only_output_size(self):
        guard=budget.SupportOverlays();a=box(0,0,1,1)
        with patch.object(budget,'MAX_OVERLAY_WORK',25):
            guard.apply('union',a,a)
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):guard.apply('union',a,a)
        self.assertEqual(guard.work,25);self.assertEqual(guard.calls,1)

    def test_result_limit_rejects_entire_candidate_not_a_truncated_polygon(self):
        a,b=box(0,0,1,1),box(2,2,3,3)
        with patch.object(budget,'MAX_RESULT_COORDINATES',5):
            with self.assertRaisesRegex(CatalogError,'Knotenbudget'):budget.SupportOverlays().apply('union',a,b)

    def test_storage_counts_replacement_not_all_historical_intermediates(self):
        guard=budget.SupportOverlays();a=box(0,0,1,1)
        with patch.object(budget,'MAX_STORED_COORDINATES',10):
            self.assertIs(guard.store(0,a),a);guard.store(0,a);guard.store(1,a)
            with self.assertRaisesRegex(CatalogError,'Speicherbudget'):guard.store(2,a)
            self.assertEqual(guard.stored,10);self.assertNotIn(2,guard.sizes)
            guard.store(0,Polygon());self.assertEqual(guard.stored,5)

    def test_coordinate_count_includes_holes_and_all_components(self):
        a=box(0,0,4,4).difference(box(1,1,2,2))
        self.assertEqual(budget.coordinates(a),10)
        self.assertEqual(budget.coordinates(a.union(box(8,8,9,9))),15)
        self.assertEqual(budget.coordinates(Polygon()),0)
        # A zero-area contact is counted for resource accounting, never
        # promoted into a printable material polygon by this helper.
        self.assertEqual(budget.coordinates(LineString([(0,0),(1,0)])),2)
        self.assertEqual(budget.coordinates(Point(0,0)),1)
        self.assertEqual(budget.coordinates(GeometryCollection([a,Point(8,8)])),11)

    def test_zero_area_contacts_survive_exact_overlay_accounting(self):
        guard=budget.SupportOverlays();a=box(0,0,1,1)
        for b,kind in [(box(1,0,2,1),'LineString'),(box(1,1,2,2),'Point')]:
            result=guard.apply('intersection',a,b)
            self.assertEqual(result.geom_type,kind)
            self.assertEqual(result.area,0)
            self.assertTrue(result.equals_exact(a.intersection(b),0))
            self.assertIs(guard.store(0,result),result)
        self.assertEqual(guard.calls,2)

    def test_cancel_and_unknown_operation_are_not_translated_to_success(self):
        def stop():raise InterruptedError()
        a=box(0,0,1,1)
        with self.assertRaises(InterruptedError):budget.SupportOverlays(stop).apply('union',a,a)
        with self.assertRaises(InterruptedError):budget.SupportOverlays(stop).store(0,a)
        with self.assertRaises(ValueError):budget.SupportOverlays().apply('buffer',a,a)

    def test_real_source_plan_keeps_bounds_interfaces_and_explicit_budget_receipt(self):
        from test_release53_bricks_printing import balcony
        import r2_bricks_gcode as g
        mesh=balcony();before=deepcopy(mesh)
        plan=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before);self.assertTrue(plan['support']['used'])
        receipt=plan['support']['support_overlay_budget'];self.assertGreater(receipt['overlay_calls'],0)
        self.assertLessEqual(receipt['stored_coordinates'],receipt['max_stored_coordinates'])
        self.assertEqual(plan['support']['z_gap_mm'],.2)
        with patch.object(budget,'MAX_PAIR_COORDINATES',0):
            with self.assertRaisesRegex(CatalogError,'Arbeitsbudget'):g.plan(mesh,.2,.4,support_mode='MODEL')


if __name__=='__main__':unittest.main()
