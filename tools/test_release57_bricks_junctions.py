#!/usr/bin/env python3
"""Numerical original-interface correspondences, not arbitrary cap repairs."""
from copy import deepcopy
import math,tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box,Point
from shapely.errors import ShapelyError
from r2_catalog import CatalogError
import r2_bricks_gcode as g
import r2_bricks_edge_strips as edge
import r2_bricks_vertex_seams as corner
from r2_bricks_seams import SeamLog,stitch
from test_release49_bricks_gcode import prism,source,basket,settings
from test_release56_bricks_seams import open_square


def parallel(gap=.006):
    return [[(0,0,0),(8,0,0),(0,-3,0)],[(8,gap,0),(0,gap,0),(8,3,0)]]


def junction(gap=.006):
    return [[(4,-gap,0),(2,1,0),(6,1,0)],[(0,0,0),(8,0,0),(8,-3,0)]]


class EdgePortions(unittest.TestCase):
    def test_whole_pair_receipt_and_no_source_mutation(self):
        mesh=parallel();before=deepcopy(mesh);patches,log=edge.strips(mesh)
        self.assertEqual(mesh,before);self.assertTrue(patches);self.assertTrue(log['corrections'])
        for r in log['corrections']:
            self.assertLessEqual(r['max_gap_mm'],.01)
            self.assertTrue(any(r['open_edge_flags']))
            a,b,c,d=r['corners_mm']
            self.assertLessEqual(max(math.dist(a,d),math.dist(b,c)),.01)

    def test_one_long_several_short_actual_rims(self):
        mesh=[parallel()[0],[(4,.006,0),(0,.006,0),(2,3,0)],[(8,.006,0),(4,.006,0),(6,3,0)]]
        patches,log=edge.strips(mesh)
        self.assertGreaterEqual(len(log['corrections']),2)
        from r2_bricks_caps import surface_slab
        strip=surface_slab(patches,-1e-6,1e-6,lambda:None)
        self.assertTrue(strip.covers(Point(1,.003)));self.assertTrue(strip.covers(Point(7,.003)))
        self.assertFalse(strip.covers(Point(4,1)))

    def test_outside_bound_ambiguous_and_closed_neighbours(self):
        self.assertFalse(edge.strips(parallel(.010001))[0])
        mesh=parallel()+[[(8,.008,0),(0,.008,0),(4,4,0)]]
        patches,log=edge.strips(mesh)
        self.assertFalse(log['corrections'])
        closed=prism(box(0,0,8,8),0,2)+prism(box(8.005,0,16.005,8),0,2)
        self.assertFalse(edge.strips(closed)[0])

    def test_real_missing_cap_stays_missing(self):
        mesh=[t for t in prism(box(0,0,8,8),0,2) if not all(p[2]==2 for p in t)]
        patches,log=edge.strips(mesh)
        with self.assertRaises(CatalogError):g.validate_caps(mesh,lambda:None,seam_surfaces=patches)

    def test_work_receipt_budget_and_cancel(self):
        with patch.object(edge,'MAX_TESTS',0):
            with self.assertRaises(CatalogError):edge.strips(parallel())
        with patch.object(edge,'MAX_CANDIDATES',0):
            with self.assertRaises(CatalogError):edge.strips(parallel())
        with patch.object(edge,'MAX_STRIPS',0):
            with self.assertRaises(CatalogError):edge.strips(parallel())
        with self.assertRaises(InterruptedError):edge.strips(parallel(),lambda:(_ for _ in ()).throw(InterruptedError()))


class VertexEdge(unittest.TestCase):
    def test_only_unique_coplanar_open_rim_corner_moves(self):
        mesh=junction();before=deepcopy(mesh);out,log=corner.repair(mesh,original=mesh)
        self.assertEqual(mesh,before);self.assertEqual(len(out),len(mesh))
        self.assertEqual(out[0][0],(4.,0.,0.));self.assertEqual(out[0][1:],mesh[0][1:])
        self.assertEqual(len(log['corrections']),1);self.assertTrue(log['cumulative_original_shift_checked'])
        self.assertAlmostEqual(log['corrections'][0]['shift_mm'],.006)
        self.assertEqual(log['triangles_added'],0);self.assertEqual(log['triangles_deleted'],0)

    def test_ambiguous_nonplanar_and_large_gap_do_not_guess(self):
        mesh=junction()+[[(0,.003,0),(8,.003,0),(8,-4,0)]]
        self.assertFalse(corner.repair(mesh)[1]['corrections'])
        self.assertFalse(corner.repair(junction(.011))[1]['corrections'])
        mesh=junction();mesh[1]=[(x,y,.004) for x,y,z in mesh[1]]
        self.assertFalse(corner.repair(mesh)[1]['corrections'])

    def test_no_general_surface_simplification_or_closed_vertex_weld(self):
        mesh=prism(box(0,0,8,8),0,2)+prism(box(8.005,0,16.005,8),0,2)
        out,log=corner.repair(mesh);self.assertEqual(out,mesh);self.assertFalse(log['corrections'])
        mesh=junction();mesh[0][0]=(4,.006,0) # no tiny spike across target
        self.assertFalse(corner.repair(mesh)[1]['corrections'])

    def test_cumulative_original_bound_budget_and_cancel(self):
        mesh=junction();original=deepcopy(mesh);original[0][0]=(4,-.011,0)
        with self.assertRaisesRegex(CatalogError,'kumulierte'):corner.repair(mesh,original=original)
        with patch.object(corner,'MAX_TESTS',0):
            with self.assertRaises(CatalogError):corner.repair(mesh)
        with patch.object(corner,'MAX_CORRECTIONS',0):
            with self.assertRaises(CatalogError):corner.repair(mesh)
        with self.assertRaises(InterruptedError):corner.repair(mesh,lambda:(_ for _ in ()).throw(InterruptedError()))


class Integration(unittest.TestCase):
    def test_exact_swept_edge_wedge_not_endpoint_disks_or_general_dilation(self):
        points,edges=open_square();log=SeamLog();p,e,r=stitch(points,edges,log);log.add(.2,'cap-before',r)
        shape=log.envelope(0)
        self.assertTrue(shape.covers(Point(4,.001)))
        self.assertFalse(shape.covers(Point(4,.01)))
        self.assertTrue(log.envelope(1).is_empty)
        self.assertTrue(r[0]['swept_triangles_mm'])

    def test_actual_build_contains_every_source_correction_receipt_no_autostart(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(source(prism(box(0,0,8,8),0,2)),basket(2),d,**settings())
            m=json.loads(Path(files[-1]).read_text());row=m['parts'][0]
            self.assertEqual(m['quantity_check']['generated_instances'],2);self.assertFalse(m['autostart'])
            self.assertIn('source_vertex_seams',row);self.assertIn('source_edge_seams',row)
            self.assertTrue(row['source_vertex_seams']['cumulative_original_shift_checked'])

    def test_geos_failure_is_local_candidate_failure_not_job_traceback(self):
        from r2_bricks_orientation import choose,OrientationError
        mesh=prism(box(0,0,8,8),0,2)
        with patch.object(g,'plan',side_effect=ShapelyError('geometry failed')):
            with self.assertRaises(OrientationError) as caught:choose(mesh,.2,.4,[0,0,220,220],250,'PLA','AUTO')
            self.assertTrue(all('GEOS' in a.get('detail','') for a in caught.exception.bricks_pose_attempts))
            with self.assertRaises(CatalogError):choose(mesh,.2,.4,[0,0,220,220],250,'PLA','ORIGINAL')
        with patch.object(g,'plan',side_effect=InterruptedError()):
            with self.assertRaises(InterruptedError):choose(mesh,.2,.4,[0,0,220,220],250,'PLA','AUTO')


if __name__=='__main__':unittest.main(verbosity=2)
