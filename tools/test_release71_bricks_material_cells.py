#!/usr/bin/env python3
"""Source-backed material retry, independent corner audit and fail-closed output."""
import copy,math,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box,Point
from r2_catalog import CatalogError
from r2_bricks_seams import SeamLog,stitch
import r2_bricks_material_cells as cells
import r2_bricks_corner_audit as corners
import r2_bricks_gcode as gc
from test_release49_bricks_gcode import prism,source,basket,settings
from test_release57_bricks_junctions import junction
from test_release69_bricks_source_reference import walls


def local(mesh,z=.5):return cells.section(mesh,z,lambda:None,SeamLog(),'test')


class LocalSourceCells(unittest.TestCase):
    def test_closed_source_and_holes_match_exact_analytic_shape(self):
        expected=box(0,0,8,8).difference(box(2,2,6,6)).union(box(10,0,12,2))
        mesh=prism(expected);before=copy.deepcopy(mesh)
        self.assertTrue(local(mesh).equals(expected));self.assertEqual(mesh,before)
        mixed=[[list(p)if i%2 else tuple(p)for i,p in enumerate(tri)]for tri in mesh]
        self.assertTrue(local(mixed).equals(expected))

    def test_open_internal_sheet_cannot_change_material_by_global_ray_count(self):
        mesh=prism(box(0,0,4,4))+walls([((3.,3.),(3.,1.))])
        self.assertTrue(local(mesh).equals(box(0,0,4,4)))

    def test_negative_boundary_stays_a_hole_despite_two_positive_outer_crossings(self):
        a,b=box(0,0,8,8),box(2,2,10,10);hole=box(3,3,4,4)
        mesh=prism(a)+prism(b)+[list(reversed(t))for t in prism(hole)]
        result=local(mesh);self.assertTrue(result.equals(a.union(b).difference(hole)))
        self.assertFalse(result.covers(Point(3.5,3.5)))

    def test_positive_island_inside_a_negative_hole_remains_present(self):
        outer=box(0,0,10,10).difference(box(2,2,8,8));island=box(4,4,6,6)
        self.assertTrue(local(prism(outer)+prism(island)).equals(outer.union(island)))

    def test_no_free_outside_trace_or_real_missing_edge_closure(self):
        for mesh in [prism(box(0,0,4,4))+walls([((4.,1.),(6.,1.))]),
                     walls([((0.,0.),(4.,0.)),((4.,0.),(4.,4.)),((4.,4.),(0.,4.)),((0.,4.),(0.,.001))])]:
            with self.assertRaises(CatalogError):local(mesh)

    def test_no_inverted_solid_relabelled_as_positive(self):
        with self.assertRaises(CatalogError):local([list(reversed(t))for t in prism(box(0,0,4,4))])

    def test_reference_checker_and_its_field_never_called_by_producer(self):
        with patch('r2_bricks_source_field.field',side_effect=AssertionError('reference')),patch('r2_bricks_source_check.verify_plate',side_effect=AssertionError('reference')):
            self.assertEqual(local(prism(box(0,0,4,4))).area,16)

    def test_all_cell_resource_limits_and_cancel_fail_closed(self):
        for name in ('MAX_EDGES','MAX_ARRANGEMENT','MAX_FACE_EDGE_TESTS','MAX_NODE_TESTS'):
            with self.subTest(limit=name),patch.object(cells,name,0):
                with self.assertRaisesRegex(CatalogError,'budget'):local(prism(box(0,0,4,4)))
        with self.assertRaises(InterruptedError):cells.section(prism(box(0,0,4,4)),.5,lambda:(_ for _ in()).throw(InterruptedError()),SeamLog(),'test')

    def test_partially_joined_ends_restricted_to_machine_roundoff(self):
        p=[(0.,0.),(4.,0.),(4.,4.),(0.,4.),(0.,8e-15)]
        e=[(0,1),(1,2),(2,3),(3,4)]
        with self.assertRaisesRegex(CatalogError,'Rechenenden'):stitch(p,e,SeamLog(),allow_partial=True,gap_limit=.001)
        for limit in (.01001,float('inf'),float('nan'),0):
            with self.assertRaises(CatalogError):stitch(p,e,SeamLog(),gap_limit=limit)
        result=stitch(p,e,SeamLog(),allow_partial=True,gap_limit=64*math.ulp(4.))
        self.assertEqual(len(result[2]),1);self.assertLessEqual(result[2][0]['gap_mm'],64*math.ulp(4.))


class IndependentCornerAudit(unittest.TestCase):
    def fixture(self):
        from r2_bricks_vertex_seams import repair
        raw=junction();fixed,receipt=repair(raw,original=raw)
        return raw,fixed,receipt

    def test_reconstruction_is_independent_and_source_mesh_is_unchanged(self):
        raw,fixed,receipt=self.fixture();before=copy.deepcopy(raw)
        with patch('r2_bricks_vertex_seams.repair',side_effect=AssertionError('producer')),patch('r2_bricks_edge_index.EdgeIndex',side_effect=AssertionError('producer index')):
            result,proof=corners.audit(raw,raw,receipt)
        self.assertEqual(result,fixed);self.assertEqual(raw,before)
        self.assertEqual(proof['audited_corner_corrections'],1)
        self.assertEqual(proof['max_original_vertex_shift_mm'],.006)

    def test_duplicate_certificate_is_rejected(self):
        raw,_,r=self.fixture();r['corrections'].append(copy.deepcopy(r['corrections'][0]))
        with self.assertRaises(CatalogError):corners.audit(raw,raw,r)

    def test_forged_target_shift_neighbours_and_source_edge_are_rejected(self):
        for key in ('to_mm','shift_mm','open_rim_neighbors_mm','source_edge_mm','from_mm'):
            raw,_,r=self.fixture();record=r['corrections'][0]
            if key=='shift_mm':record[key]+=.001
            elif key in('to_mm','from_mm'):record[key]=list(record[key]);record[key][0]+=.001
            else:record[key]=[]
            with self.subTest(key=key),self.assertRaises(CatalogError):corners.audit(raw,raw,r)

    def test_omitted_reverse_competitor_makes_target_ambiguous(self):
        raw,_,r=self.fixture();raw.append([(x+.005,y,z)for x,y,z in raw[0]])
        with self.assertRaises(CatalogError):corners.audit(raw,raw,r)

    def test_nonplanar_nonspike_and_oversized_source_do_not_authenticate(self):
        for kind in ('nonplanar','nonspike','large'):
            raw,_,r=self.fixture()
            if kind=='nonplanar':raw[1]=[(x,y,.004)for x,y,z in raw[1]]
            elif kind=='nonspike':raw[0][0]=(4,.006,0)
            else:raw[0][0]=(4,-.011,0)
            with self.subTest(kind=kind),self.assertRaises(CatalogError):corners.audit(raw,raw,r)

    def test_metadata_and_affected_triangle_claims_are_not_trusted(self):
        for key,value in [('limit_mm',.013),('matching','guessed'),('source_files_modified',True),
                          ('triangles_added',1),('triangles_deleted',1),('triangle_order_preserved',False),
                          ('cumulative_original_shift_checked',False),('max_original_vertex_shift_mm',0),('affected_triangles',[])]:
            raw,_,r=self.fixture();r[key]=value
            with self.subTest(key=key),self.assertRaises(CatalogError):corners.audit(raw,raw,r)

    def test_original_cumulative_displacement_not_just_last_corner_step(self):
        base,_,r=self.fixture();raw=copy.deepcopy(base);raw[0][0]=(4,-.011,0)
        with self.assertRaises(CatalogError):corners.audit(raw,base,r)
        base,_,r=self.fixture();raw=copy.deepcopy(base);raw[0][0]=(4,-.007,0)
        r['max_original_vertex_shift_mm']=.007
        with self.assertRaises(CatalogError):corners.audit(raw,base,r,part_num='53451')

    def test_audit_budget_is_shared_with_prior_mesh_audit_and_cancel_escapes(self):
        raw,_,r=self.fixture()
        with self.assertRaisesRegex(CatalogError,'budget'):corners.audit(raw,raw,r,work=2000000)
        with self.assertRaises(InterruptedError):corners.audit(raw,raw,r,lambda:(_ for _ in()).throw(InterruptedError()))


class RetryAndPublication(unittest.TestCase):
    def fixture(self):
        mesh=prism(box(0,0,8,8),0,1)
        return mesh,gc._plan(mesh,.2,.4,lambda:None)

    def test_valid_legacy_source_is_not_replaced_or_retried(self):
        mesh,expected=self.fixture()
        with patch('r2_bricks_material_cells.section',side_effect=AssertionError('no retry')):
            actual=gc.plan(mesh,.2,.4)
        self.assertEqual(actual,expected)

    def test_source_retry_does_not_make_duplicate_source_triangles_acceptable(self):
        mesh,_=self.fixture()
        for duplicate in (mesh[0],list(reversed(mesh[0])),mesh[0][1:]+mesh[0][:1]):
            with self.assertRaises(CatalogError):gc.plan(mesh+[duplicate],.2,.4)

    def test_source_retry_reserves_both_passes_and_reports_extra_work(self):
        mesh,result=self.fixture();calls=[]
        def run(*a,**kw):
            calls.append(kw)
            if not kw.get('local_material_cells'):raise CatalogError('Bricks: fehlende Quellflaeche am Z-Ereignis')
            return copy.deepcopy(result)
        with patch.object(gc,'_plan',side_effect=run):actual=gc.plan(mesh,.2,.4)
        receipt=actual['source_seams']['local_material_cells']
        self.assertEqual(len(calls),2);self.assertGreater(receipt['retry_source_work'],0)
        for kwargs in [dict(source_retry_work_budget=0),{}]:
            with patch.object(gc,'_plan',side_effect=run),patch.object(gc,'MAX_WORK',1):
                with self.assertRaisesRegex(CatalogError,'Wiederholungsbudget'):gc.plan(mesh,.2,.4,**kwargs)

    def test_no_retry_for_crossing_width_support_or_budget_rejections(self):
        mesh,_=self.fixture()
        for message in ['Bricks: Nahtkorrektur erzeugt neue fremde Kantenkreuzung',
                        'Bricks: Detail kleiner als druckbare Linienbreite',
                        'Bricks: Schicht braucht nicht erzeugte Supports oder Brueckenanker',
                        'Bricks: Schicht-/Arbeitsbudget ueberschritten']:
            with patch.object(gc,'_plan',side_effect=CatalogError(message))as run:
                with self.assertRaises(CatalogError):gc.plan(mesh,.2,.4)
                self.assertEqual(run.call_count,1)

    def test_failed_retry_carries_its_work_to_the_six_axis_search(self):
        mesh,_=self.fixture();calls=[]
        def run(*a,**kw):
            calls.append(kw)
            if not kw.get('local_material_cells'):raise CatalogError('Bricks: offene Naht ohne eindeutig')
            raise CatalogError('candidate rejected')
        with patch.object(gc,'_plan',side_effect=run):
            with self.assertRaises(CatalogError)as error:gc.plan(mesh,.2,.4)
        self.assertGreater(error.exception.bricks_extra_source_work,0)
        from r2_bricks_orientation import choose,OrientationError
        with patch.object(gc,'_plan',side_effect=run):
            with self.assertRaises(OrientationError)as error:choose(mesh,.2,.4,[0,0,220,220],250,'PLA','AUTO')
        self.assertTrue(all(r.get('extra_source_work',0)>0 for r in error.exception.bricks_pose_attempts))

    def test_retry_cannot_spend_the_next_axes_reserved_search_budget(self):
        from r2_bricks_orientation import choose,OrientationError
        import r2_bricks_orientation as orientation
        mesh,_=self.fixture();calls=[]
        reserve=len(mesh)*(5+4*2)
        def run(*a,**kw):
            calls.append(kw)
            if kw.get('local_material_cells'):raise CatalogError('candidate rejected')
            raise CatalogError('Bricks: offene Naht ohne eindeutig')
        with patch.object(gc,'_plan',side_effect=run),patch.object(orientation,'MAX_SEARCH_WORK',3*reserve+1):
            with self.assertRaises(OrientationError)as error:choose(mesh,.2,.4,[0,0,220,220],250,'PLA','AUTO')
        self.assertEqual(len(calls),3)
        self.assertEqual(error.exception.bricks_pose_attempts[0]['extra_source_work'],reserve)
        self.assertTrue(all(r.get('reason')=='Suchbudget erreicht' for r in error.exception.bricks_pose_attempts[2:]))

    def test_support_failure_after_successful_retry_keeps_its_source_work_charge(self):
        mesh,result=self.fixture()
        def run(*a,**kw):
            if not kw.get('local_material_cells'):raise CatalogError('Bricks: offene Naht ohne eindeutig')
            return copy.deepcopy(result)
        with patch.object(gc,'_plan',side_effect=run),patch('r2_bricks_start_support.prepare',side_effect=CatalogError('support rejected')):
            with self.assertRaises(CatalogError)as error:gc.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertGreater(error.exception.bricks_extra_source_work,0)

    def test_actual_byte_checker_uses_independent_corner_audit_and_final_maximum(self):
        from r2_bricks_mesh_seams import repair
        from r2_bricks_vertex_seams import repair as repair_corner
        from r2_bricks_source_check import verify_plate,MAX_AUDIT_WORK
        raw=prism(box(0,-4,8,4))+junction();base,edge_receipt=repair(raw)
        _,corner_receipt=repair_corner(base,original=raw)
        self.assertEqual(len(corner_receipt['corrections']),1)
        identity=[[1,0,0],[0,1,0],[0,0,1]]
        parts=[dict(id='fixture',source_mesh_seams=edge_receipt,source_vertex_seams=corner_receipt,
                    print_orientation=dict(matrix=identity),slice=dict(layer_h=.2))]
        plate=dict(instances=[dict(name='BRICK_1',row=0,placement=dict(rotated=False),
                   source_to_bed=dict(matrix=identity,translation_mm=[0,0,0],scale=1))])
        text='G90\nM83\nEXCLUDE_OBJECT_START NAME=BRICK_1\nAPPLY_TYPE TYPE=WALL-OUTER\nG0 X1 Y1 Z0.2\nG1 X2 Y1 E0.1 F1200\nEXCLUDE_OBJECT_END NAME=BRICK_1\n'
        with tempfile.TemporaryDirectory()as out:
            path=Path(out)/'staged.gcode';path.write_text(text)
            with patch.object(corners,'audit',wraps=corners.audit)as audit:
                proof=verify_plate(path,plate,parts,{0:raw})
            self.assertGreaterEqual(audit.call_args.kwargs['work'],0)
            self.assertEqual(audit.call_args.kwargs['budget'],MAX_AUDIT_WORK)
            self.assertEqual(proof['mesh_audits'][0]['max_original_vertex_shift_mm'],.006)
            self.assertEqual(proof['mesh_audits'][0]['corner_audit']['audited_corner_corrections'],1)

    def test_new_path_cannot_publish_if_independent_staged_gate_has_no_proof(self):
        from r2_bricks_job import BricksJobError
        import r2_bricks_orientation as orientation
        real=orientation.choose
        def tagged(*a,**kw):
            plan,receipt=real(*a,**kw)
            plan['source_seams']['local_material_cells']={'independent_actual_bytes_required':True}
            return plan,receipt
        with tempfile.TemporaryDirectory()as out,patch.object(orientation,'choose',side_effect=tagged),patch('r2_bricks_source_check.verify_plate',return_value=None):
            with self.assertRaises(BricksJobError):gc.build(source(prism(box(0,0,8,8))),basket(),out,**settings())
            self.assertEqual(list(Path(out).rglob('*.gcode')),[])


if __name__=='__main__':unittest.main()
