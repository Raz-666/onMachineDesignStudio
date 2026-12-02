#!/usr/bin/env python3
"""Authorized <=0.01mm numerical seams: bounded evidence, never broad repairs."""
from copy import deepcopy
import json,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box,Point
from r2_catalog import CatalogError
import r2_bricks_gcode as g
import r2_bricks_seams as seams
import r2_bricks_mesh_seams as mesh_seams
from r2_bricks_sections import oriented_union
from test_release49_bricks_gcode import prism,source,basket,settings


def split_face(gap=.006):
    mesh=prism(box(0,0,8,8),0,2)
    return [[(x,y-gap,z) if all(p[1]==0 for p in t) else (x,y,z) for x,y,z in t] for t in mesh]


def open_square(gap=.006):
    return [(0.,0.),(8.,0.),(8.,8.),(0.,8.),(0.,gap)],[(0,1),(1,2),(2,3),(3,4)]


class ContourSeams(unittest.TestCase):
    def test_both_ends_unique_no_source_mutation_and_every_shift_logged(self):
        points,edges=open_square();before=deepcopy((points,edges));log=seams.SeamLog()
        p,e,records=seams.stitch(points,edges,log);shape=oriented_union(p,e,lambda:None,1e-7)
        self.assertEqual((points,edges),before);self.assertAlmostEqual(shape.area,64-.006*8/4)
        log.add(.2,'layer',records);receipt=log.receipt();self.assertEqual(receipt['pairs_joined'],1)
        self.assertAlmostEqual(receipt['max_gap_mm'],.006);self.assertAlmostEqual(receipt['max_endpoint_shift_mm'],.003)
        self.assertFalse(receipt['source_triangles_modified'])

    def test_limit_ambiguous_wrong_valence_and_whole_edge_deletion_rejected(self):
        points,edges=open_square(.0100001)
        with self.assertRaises(CatalogError):seams.stitch(points,edges,seams.SeamLog())
        # Four unmatched ends in the same tolerance ball: no closest guess.
        with self.assertRaises(CatalogError):seams.stitch([(0,0),(1,0),(.002,0),(1,.002),(0,.004),(1,.004),(0,.006),(1,.006)],[(0,1),(2,3),(5,4),(7,6)],seams.SeamLog())
        p,e=open_square()
        with self.assertRaises(CatalogError):seams.stitch(p,e+[e[0]],seams.SeamLog())
        with self.assertRaises(CatalogError):seams.stitch([(0,0),(.005,0)],[(0,1)],seams.SeamLog())

    def test_no_new_crossing_of_unrelated_closed_feature(self):
        p,e=open_square(.008)
        p += [(3.9,.0015),(4.1,.0015),(4.1,.0025),(3.9,.0025)]
        e += [(5,6),(6,7),(7,8),(8,5)]
        with self.assertRaisesRegex(CatalogError,'Kantenkreuzung'):seams.stitch(p,e,seams.SeamLog())

    def test_budgets_and_cancel(self):
        p,e=open_square()
        with patch.object(seams,'MAX_PAIR_TESTS',0):
            with self.assertRaises(CatalogError):seams.stitch(p,e,seams.SeamLog())
        with patch.object(seams,'MAX_CROSS_TESTS',0):
            with self.assertRaises(CatalogError):seams.stitch(p,e,seams.SeamLog())
        with self.assertRaises(InterruptedError):seams.stitch(p,e,seams.SeamLog(lambda:(_ for _ in ()).throw(InterruptedError())))
        log=seams.SeamLog();p,e,records=seams.stitch(p,e,log)
        with patch.object(seams,'MAX_SEAMS',0):
            with self.assertRaises(CatalogError):log.add(.2,'layer',records)


class MeshSeams(unittest.TestCase):
    def test_whole_opposite_boundary_edges_colors_index_order_and_point_bounds(self):
        mesh=split_face();before=deepcopy(mesh);repaired,receipt=mesh_seams.repair(mesh)
        self.assertEqual(mesh,before);self.assertTrue(receipt['used']);self.assertEqual(len(repaired),len(mesh))
        self.assertEqual(receipt['triangles_added'],0);self.assertEqual(receipt['triangles_deleted'],0)
        self.assertLessEqual(receipt['max_vertex_shift_mm'],.01)
        for original,actual in zip(mesh,repaired):
            for a,b in zip(original,actual):self.assertLessEqual(math.dist(a,b),.01)
        self.assertTrue(receipt['vertex_corrections']);self.assertTrue(receipt['affected_triangles'])
        self.assertTrue(mesh_seams.surfaces(receipt));g.validate_caps(repaired,lambda:None,seam_surfaces=mesh_seams.surfaces(receipt))

    def test_long_gap_and_missing_large_cap_not_repaired(self):
        mesh=split_face(.0100001);out,receipt=mesh_seams.repair(mesh)
        self.assertFalse(receipt['used']);self.assertEqual(out,mesh)
        missing=[t for t in prism(box(0,0,8,8),0,2) if not all(p[2]==2 for p in t)]
        out,receipt=mesh_seams.repair(missing)
        with self.assertRaises(CatalogError):g.validate_caps(out,lambda:None,seam_surfaces=mesh_seams.surfaces(receipt))

    def test_no_wholesale_weld_of_nearby_closed_solids(self):
        mesh=prism(box(0,0,8,8),0,2)+prism(box(8.005,0,16.005,8),0,2)
        out,receipt=mesh_seams.repair(mesh);self.assertFalse(receipt['used']);self.assertEqual(out,mesh)

    def test_mesh_budgets_and_stop(self):
        with patch.object(mesh_seams,'MAX_TESTS',0):
            with self.assertRaises(CatalogError):mesh_seams.repair(split_face())
        with patch.object(mesh_seams,'MAX_CORRECTIONS',0):
            with self.assertRaises(CatalogError):mesh_seams.repair(split_face())
        with self.assertRaises(InterruptedError):mesh_seams.repair(split_face(),lambda:(_ for _ in ()).throw(InterruptedError()))

    def test_actual_build_keeps_full_repair_receipt_and_no_autostart(self):
        mesh=split_face()
        with tempfile.TemporaryDirectory() as d:
            files=g.build(source(mesh),basket(2),d,**settings())
            m=json.loads(Path(files[-1]).read_text());row=m['parts'][0]
            self.assertEqual(m['quantity_check']['generated_instances'],2);self.assertFalse(m['autostart'])
            self.assertTrue(row['source_mesh_seams']['used']);self.assertTrue(row['source_mesh_seams']['vertex_corrections'])
            self.assertIn('source_seams',row);self.assertEqual(row['geometry']['part_num'],'fixture')


class SourceSlab(unittest.TestCase):
    def test_only_clipped_actual_shallow_faces_can_close_a_slab(self):
        from r2_bricks_caps import surface_slab
        tri=[(0,0,0),(8,0,.001),(0,8,.001)]
        section=surface_slab([tri],0,.00025,lambda:None)
        self.assertLess(section.area,3);self.assertFalse(section.covers(Point(4,1)))
        self.assertTrue(section.covers(Point(.5,.5)))
        self.assertTrue(surface_slab([tri],1,2,lambda:None).is_empty)
        with self.assertRaises(InterruptedError):surface_slab([tri],0,.001,lambda:(_ for _ in ()).throw(InterruptedError()))


class SupportAndGeometryContracts(unittest.TestCase):
    def test_collection_extracts_only_material_not_contact_lines(self):
        from shapely.geometry import GeometryCollection,LineString
        shape=GeometryCollection([box(0,0,2,2),LineString([(3,0),(4,0)]),Point(5,0)])
        self.assertEqual(sum(p.area for p in g.polygons(shape)),4.)
        self.assertEqual(g.polygons(GeometryCollection([Point(0,0)])),[])

    def test_existing_model_support_keeps_original_footprint_and_source(self):
        from test_release53_bricks_printing import balcony
        mesh=balcony();before=deepcopy(mesh)
        plan=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before)
        self.assertTrue(plan['support']['bounds_within_source_xy'])
        self.assertEqual(plan['support']['allowed_xy_margin_mm'],0.)

    def test_margin_retry_does_not_mask_cancel_or_exhausted_budget(self):
        import r2_bricks_support_model as model
        for exc in (InterruptedError(),CatalogError('Arbeitsbudget')):
            with patch.object(model,'_attach',side_effect=exc) as run:
                with self.assertRaises(type(exc)):model.attach({})
                self.assertEqual(run.call_count,1)

    def test_candidate_plans_are_isolated_and_margin_is_explicit(self):
        import r2_bricks_support_model as model
        original={'untouched':[]};calls=[]
        def candidate(plan,tick,expanded):
            calls.append(expanded);plan['untouched'].append('working')
            if not expanded:raise CatalogError('kein freier Stuetzkopf')
            return plan
        with patch.object(model,'_attach',side_effect=candidate):
            result=model.attach(original)
        self.assertEqual(calls,[False,True]);self.assertEqual(original,{'untouched':[]})
        self.assertEqual(result['untouched'],['working'])


if __name__=='__main__':unittest.main(verbosity=2)
