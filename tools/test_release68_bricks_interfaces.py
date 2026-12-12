"""Source-covered primitive interfaces, not permission to fill missing faces."""
import copy
import unittest
from unittest.mock import patch
from shapely.geometry import box,Polygon
from r2_bricks_interfaces import resolve
from r2_bricks_seams import SeamLog,stitch
from r2_catalog import CatalogError


def fixture():
    points=[(-2.,0.),(2.,0.),(2.,2.),(-2.,2.),(-1.,0.),(-1.,-1.),(1.,-1.),(1.,0.)]
    directed=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7)]
    return points,directed


class EmbeddedSourceInterfaces(unittest.TestCase):
    def test_exact_union_of_source_backed_open_primitive(self):
        p,e=fixture();before=copy.deepcopy((p,e))
        shape,records=resolve(p,e,SeamLog(),1e-7)
        expected=box(-2,0,2,2).union(box(-1,-1,1,0))
        self.assertTrue(shape.symmetric_difference(expected).is_empty)
        self.assertEqual((p,e),before)
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]['endpoint_shift_mm'],0)
        self.assertEqual(records[0]['new_closing_edges'],0)
        self.assertEqual(shape.area,10)

    def test_real_triangle_cutter_uses_fallback_and_separate_receipt(self):
        from r2_bricks_gcode import section
        points,edges=fixture();mesh=[]
        points[4:8]=[(-1.5,0.),(-1.5,-1.),(-.5,-1.),(-.5,0.)]
        for a,b in edges:
            aa=(*points[a],0.);bb=(*points[b],0.);cc=(*points[b],1.);dd=(*points[a],1.)
            mesh.extend([[aa,bb,cc],[aa,cc,dd]])
        before=copy.deepcopy(mesh);log=SeamLog()
        result=section(mesh,.5,seams=log)
        self.assertEqual(result.area,9)
        self.assertEqual(mesh,before)
        self.assertTrue(log.interfaces)
        self.assertFalse(log.records)

    def test_unverified_real_source_interfaces_cannot_publish_gcode(self):
        import tempfile,json
        from pathlib import Path
        import r2_bricks_orientation as orientation
        from r2_bricks_gcode import build
        from r2_bricks_job import BricksJobError
        from test_release49_bricks_gcode import source,prism,basket,settings
        real_choose=orientation.choose
        def unverified(*args,**kwargs):
            plan,receipt=real_choose(*args,**kwargs)
            plan['source_seams']['exact_internal_source_interfaces']=[{'unverified':True}]
            return plan,receipt
        with tempfile.TemporaryDirectory() as output,patch.object(orientation,'choose',side_effect=unverified),patch('r2_bricks_source_check.verify_plate',return_value=None):
            with self.assertRaises(BricksJobError) as error:
                build(source(prism(box(0,0,8,8))),basket(),output,**settings())
            report=json.loads(Path(error.exception.report).read_text())
            self.assertFalse(report['partial_gcode_published'])
            self.assertFalse(report['actual_gcode'])
            self.assertIn('Volumennachweis',report['failures'][0]['detail'])
            self.assertEqual(list(Path(output).rglob('*.gcode')),[])

    def test_original_numerical_seam_rejects_this_non_numeric_interface(self):
        p,e=fixture()
        with self.assertRaises(CatalogError):stitch(p,e,SeamLog())

    def test_no_tolerance_for_end_off_existing_edge(self):
        for delta in (1e-15,1e-6,.001,.01,.1):
            p,e=fixture();p[4]=(p[4][0],delta)
            self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_no_missing_face_fill_without_source_interval(self):
        p,e=fixture();p[0]=(-2.,.1);p[1]=(2.,.1)
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_unit_opposite_incidence_required(self):
        p,e=fixture();e=e[:4]+[(b,a)for a,b in e[4:]]
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_duplicate_primitive_interface_is_ambiguous(self):
        p,e=fixture();p.extend([(-2.,-2.),(2.,-2.)]);e.extend([(0,1),(1,9),(9,8),(8,0)])
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_higher_imbalance_not_accepted(self):
        p,e=fixture();e.extend(e[4:])
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_balanced_old_sections_unchanged(self):
        p,e=fixture()
        self.assertIsNone(resolve(p,e[:4],SeamLog(),1e-7))

    def test_unrelated_balanced_hole_is_preserved(self):
        p,e=fixture();p.extend([(-.5,.5),(-.5,1.5),(.5,1.5),(.5,.5)])
        e.extend([(8,9),(9,10),(10,11),(11,8)])
        result,_=resolve(p,e,SeamLog(),1e-7)
        self.assertEqual(len(result.interiors),1)
        self.assertEqual(result.area,9)

    def test_multiple_disjoint_intervals_on_same_source_edge(self):
        p,e=fixture();p[4]=(-1.5,0.);p[5]=(-1.5,-1.);p[6]=(-.5,-1.);p[7]=(-.5,0.)
        p.extend([(.5,0.),(.5,-1.),(1.5,-1.),(1.5,0.)]);e.extend([(8,9),(9,10),(10,11)])
        result,records=resolve(p,e,SeamLog(),1e-7)
        self.assertEqual(len(records),2)
        self.assertEqual(result.area,10)

    def test_interval_must_be_inside_proved_material_not_just_balanced(self):
        p,e=fixture()
        for result in (box(10,10,11,11),box(-1,0,1,1)):
            with patch('r2_bricks_sections.oriented_union',return_value=result):
                self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_positive_length_exterior_or_hole_edge_cannot_be_removed(self):
        p,e=fixture()
        for result in (box(-2,0,2,2),box(-2,-2,2,2).difference(box(-1,0,1,1))):
            with patch('r2_bricks_sections.oriented_union',return_value=result):
                self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_geometry_guard_failure_not_swallowed(self):
        p,e=fixture()
        with patch('r2_bricks_sections.oriented_union',side_effect=CatalogError('guard')):
            with self.assertRaisesRegex(CatalogError,'guard'):resolve(p,e,SeamLog(),1e-7)

    def test_cancellation_escapes(self):
        def cancel():raise InterruptedError()
        p,e=fixture()
        with self.assertRaises(InterruptedError):resolve(p,e,SeamLog(cancel),1e-7)

    def test_existing_pair_budget_is_not_relaxed(self):
        p,e=fixture()
        with patch('r2_bricks_seams.MAX_PAIR_TESTS',0):
            with self.assertRaisesRegex(CatalogError,'budget'):resolve(p,e,SeamLog(),1e-7)

    def test_open_end_budget(self):
        p,e=fixture()
        with patch('r2_bricks_interfaces.MAX_OPEN_ENDS',1):
            self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_receipt_separates_exact_union_from_numerical_seams(self):
        p,e=fixture();log=SeamLog();_,records=resolve(p,e,log,1e-7)
        log.add_interfaces(.5,'cap-before',records)
        receipt=log.receipt()
        self.assertFalse(receipt['used'])
        self.assertEqual(receipt['pairs_joined'],0)
        self.assertEqual(receipt['corrections'],[])
        self.assertEqual(receipt['exact_internal_source_interfaces'][0]['z_mm'],.5)
        self.assertTrue(log.envelope(0).is_empty)

    def test_exact_receipt_budget(self):
        p,e=fixture();_,records=resolve(p,e,SeamLog(),1e-7)
        with patch('r2_bricks_seams.MAX_SEAMS',0):
            with self.assertRaisesRegex(CatalogError,'budget'):SeamLog().add_interfaces(0,'section',records)

    def test_no_new_optional_receipt_field_for_legacy_paths(self):
        self.assertNotIn('exact_internal_source_interfaces',SeamLog().receipt())


if __name__=='__main__':unittest.main()
