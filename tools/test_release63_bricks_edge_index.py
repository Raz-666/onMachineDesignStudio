#!/usr/bin/env python3
"""Broad phase must be a conservative superset, never new seam permission."""
import random
import unittest
from unittest.mock import patch
from shapely.geometry import Point
from r2_catalog import CatalogError
from r2_bricks_edge_index import EdgeIndex
from r2_bricks_seams import MAX_GAP_MM


class ConservativeEdgeIndex(unittest.TestCase):
    def test_random_three_dimensional_candidates_cannot_be_lost(self):
        rng=random.Random(6301)
        edges=[tuple(tuple(rng.uniform(-10,10)for _ in range(3))for _ in range(2))for _ in range(200)]
        tree=EdgeIndex(edges)
        for _ in range(100):
            p=tuple(rng.uniform(-10,10)for _ in range(3));actual=set(tree.nearby(p,MAX_GAP_MM))
            expected={i for i,(a,b)in enumerate(edges)if all(min(a[k],b[k])-MAX_GAP_MM<=p[k]<=max(a[k],b[k])+MAX_GAP_MM for k in range(3))}
            self.assertTrue(expected.issubset(actual))
            self.assertEqual(sorted(actual),tree.nearby(p,MAX_GAP_MM))

    def test_segment_box_query_cannot_drop_original_aabb_overlap(self):
        edges=[((0,0,0),(10,10,1)),((5,-1,3),(5,11,3)),((100,100,0),(101,101,0))]
        tree=EdgeIndex(edges)
        self.assertEqual(tree.bounds((-.01,-.01,10.01,10.01)),[0,1])

    def test_vertical_xy_zero_length_and_duplicate_edges_remain_distinct(self):
        edges=[((0,0,0),(0,0,10)),((0,0,10),(0,0,0)),((0,0,0),(0,0,10))]
        tree=EdgeIndex(edges)
        self.assertEqual(tree.nearby((0,0,5),.01),[0,1,2])

    def test_xy_query_is_only_broad_phase_not_false_3d_acceptance(self):
        tree=EdgeIndex([((0,0,100),(1,1,100))])
        self.assertEqual(tree.nearby((.5,.5,-100),.01),[0])
        # Caller still checks original z, orientation, distance, uniqueness,
        # cumulative movement, surface normals and all slicing contracts.

    def test_exact_margin_endpoint_is_not_lost(self):
        tree=EdgeIndex([((1,0,0),(1,0,1))])
        self.assertEqual(tree.nearby((1+MAX_GAP_MM,0,0),MAX_GAP_MM),[0])

    def test_empty_index(self):self.assertEqual(EdgeIndex([]).nearby((0,0,0),.01),[])

    def test_shapely18_geometry_query_and_shapely2_index_query_agree(self):
        tree=EdgeIndex([((0,0,0),(1,1,1)),((2,2,0),(3,3,1))])
        with patch.object(tree,'tree')as old:
            old.query.return_value=[tree.shapes[1],tree.shapes[0]]
            self.assertEqual(tree.nearby((0,0,0),.01),[0,1])
        with patch.object(tree,'tree')as new:
            new.query.return_value=[1,0]
            self.assertEqual(tree.nearby((0,0,0),.01),[0,1])

    def test_unknown_results_cannot_silently_drop_candidates(self):
        tree=EdgeIndex([((0,0,0),(1,1,1))])
        for bad in [[99],[Point(123,456)]]:
            with patch.object(tree,'tree')as result:
                result.query.return_value=bad
                with self.assertRaises(CatalogError):tree.nearby((0,0,0),.01)

    def test_cancellation_and_all_index_budgets(self):
        def stop():raise InterruptedError()
        with self.assertRaises(InterruptedError):EdgeIndex([((0,0,0),(1,1,1))],stop)
        with patch('r2_bricks_edge_index.MAX_EDGES',0):
            with self.assertRaises(CatalogError):EdgeIndex([((0,0,0),(1,1,1))])
        tree=EdgeIndex([])
        with patch('r2_bricks_edge_index.MAX_QUERIES',0):
            with self.assertRaises(CatalogError):tree.nearby((0,0,0),.01)
        tree.tick=stop
        with self.assertRaises(InterruptedError):tree.nearby((0,0,0),.01)

    def test_existing_detailed_budget_still_rejects_after_candidate_selection(self):
        from test_release49_bricks_gcode import prism
        from shapely.geometry import box
        from r2_bricks_edge_strips import strips
        mesh=prism(box(0,0,4,4),0,2)
        # Add an open rim to require actual candidate comparisons.
        mesh=mesh[:-1]
        with patch('r2_bricks_edge_strips.MAX_TESTS',0):
            with self.assertRaisesRegex(CatalogError,'budget'):strips(mesh)


if __name__=='__main__':unittest.main()
