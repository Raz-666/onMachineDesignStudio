"""Independent original-source fields, certificate audit and real byte gate."""
import copy,json,math,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box,Point
import r2_bricks_source_field as reference
import r2_bricks_source_check as checker
from r2_catalog import CatalogError
from test_release49_bricks_gcode import prism,source,basket,settings
from test_release56_bricks_seams import split_face


def walls(edges):
    result=[]
    for a,b in edges:
        aa=(*a,0.);bb=(*b,0.);cc=(*b,1.);dd=(*a,1.)
        result.extend([[aa,bb,cc],[aa,cc,dd]])
    return result


class OriginalSourceFields(unittest.TestCase):
    def test_closed_source_matches_analytic_solid_and_source_unchanged(self):
        raw=prism(box(0,0,8,8));before=copy.deepcopy(raw)
        shape,receipt=reference.field(raw,.5)
        self.assertTrue(shape.equals(box(0,0,8,8)));self.assertEqual(raw,before)
        self.assertFalse(receipt['arithmetic'])

    def test_hole_and_disconnected_components_preserved(self):
        expected=box(0,0,8,8).difference(box(2,2,6,6)).union(box(10,0,12,2))
        result,_=reference.field(prism(expected),.5)
        self.assertTrue(result.equals(expected));self.assertFalse(result.covers(Point(4,4)))

    def test_overlapping_sources_match_analytic_union(self):
        a,b=box(0,0,6,6),box(3,3,9,9)
        result,_=reference.field(prism(a)+prism(b),.5)
        self.assertTrue(result.equals(a.union(b)))

    def test_positive_solid_inside_other_source_hole(self):
        a=box(0,0,10,10).difference(box(2,2,8,8));b=box(4,4,6,6)
        result,_=reference.field(prism(a)+prism(b),.5)
        self.assertTrue(result.equals(a.union(b)))

    def test_distant_internal_sheet_invalidates_one_ray_not_material(self):
        raw=prism(box(0,0,4,4))+walls([((3.,3.),(3.,1.))])
        # At (1,2), outer right wall contributes +1 and this open interior
        # down-going sheet contributes -1: the previous one-ray answer is 0.
        source_edges=[((4,0),(4,4)),((3,3),(3,1))]
        winding=sum(1 if b[1]>a[1]else-1 for a,b in source_edges)
        self.assertEqual(winding,0)
        result,receipt=reference.field(raw,.5)
        self.assertTrue(result.equals(box(0,0,4,4)))
        self.assertTrue(result.covers(Point(1,2)));self.assertGreater(receipt['dangles'],0)

    def test_free_outside_chain_not_filled(self):
        raw=prism(box(0,0,4,4))+walls([((4.,1.),(6.,1.)),((6.,1.),(6.,3.))])
        with self.assertRaises(CatalogError):reference.field(raw,.5)

    def test_real_missing_edge_gap_not_closed_by_source_reference(self):
        edges=[((0.,0.),(4.,0.)),((4.,0.),(4.,4.)),((4.,4.),(0.,4.)),((0.,4.),(0.,.001))]
        with self.assertRaises(CatalogError):reference.field(walls(edges),.5)

    def test_negative_source_solid_not_relabelled_as_positive(self):
        raw=[list(reversed(t))for t in prism(box(0,0,4,4))]
        with self.assertRaises(CatalogError):reference.field(raw,.5)

    def test_recorded_arithmetic_join_is_mutually_unique_and_tiny(self):
        edges=[((0.,0.),(8.,0.)),((8.,0.),(8.,8.)),((8.,8.),(0.,8.)),((0.,8.),(0.,8e-15))]
        result,receipt=reference.field(walls(edges),.5)
        self.assertGreater(result.area,63.99);self.assertTrue(receipt['arithmetic'])
        for a,b,target in receipt['arithmetic']:
            self.assertLessEqual(math.dist(a,b),receipt['eps'])
            self.assertLessEqual(math.dist(a,target),.01)

    def test_arithmetic_join_cannot_delete_complete_source_edge(self):
        with self.assertRaisesRegex(CatalogError,'loeschen'):
            reference.field(walls([((1.,1.),(1.+1e-15,1.))]),.5)

    def test_no_producer_geometry_algorithm_called(self):
        with patch('r2_bricks_gcode.section',side_effect=AssertionError('producer')),patch('r2_bricks_interfaces.resolve',side_effect=AssertionError('producer')),patch('r2_bricks_sections.oriented_union',side_effect=AssertionError('producer')),patch('r2_bricks_mesh_seams.repair',side_effect=AssertionError('producer')):
            shape,_=reference.field(prism(box(0,0,4,4)),.5)
            self.assertEqual(shape.area,16)

    def test_invalid_coordinates_and_planes_rejected(self):
        for raw,z in [([[(0,0,float('nan'))]*3],.5),(prism(box(0,0,4,4)),float('nan'))]:
            with self.assertRaises(CatalogError):reference.field(raw,z)

    def test_budgets_not_relaxed(self):
        for setting,value in [('MAX_TRIANGLES',0),('MAX_EDGES',0),('MAX_ARRANGEMENT',0),('MAX_WORK',0),('MAX_FACES',0)]:
            with patch.object(reference,setting,value):
                with self.assertRaisesRegex(CatalogError,'budget'):reference.field(prism(box(0,0,4,4)),.5)

    def test_cancellation_escapes(self):
        def cancel():raise InterruptedError()
        with self.assertRaises(InterruptedError):reference.field(prism(box(0,0,4,4)),.5,cancel)


class ExactSourceChains(unittest.TestCase):
    def fixture(self):
        from test_release68_bricks_interfaces import fixture
        points,edges=fixture();points.append((0.,0.));edges=[(0,8),(8,1)]+edges[1:]
        return points,edges

    def test_existing_collinear_chain_is_same_geometry_not_a_new_closing_edge(self):
        from r2_bricks_interfaces import resolve
        from r2_bricks_seams import SeamLog
        p,e=self.fixture();before=copy.deepcopy((p,e))
        shape,records=resolve(p,e,SeamLog(),1e-7)
        self.assertEqual(shape.area,10);self.assertEqual((p,e),before)
        self.assertTrue(records[0]['source_edge_chain_mm'])
        self.assertEqual(records[0]['new_closing_edges'],0)

    def test_near_collinear_corner_not_straightened(self):
        from r2_bricks_interfaces import resolve
        from r2_bricks_seams import SeamLog
        p,e=self.fixture();p[8]=(0.,1e-12)
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_missing_interval_not_invented_between_disconnected_source_segments(self):
        from r2_bricks_interfaces import resolve
        from r2_bricks_seams import SeamLog
        p,e=self.fixture();p.append((.001,0.));e[1]=(9,1)
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_branch_at_intermediate_source_vertex_is_not_guessed(self):
        from r2_bricks_interfaces import resolve
        from r2_bricks_seams import SeamLog
        p,e=self.fixture();p.extend([(0.,1.),(1.,1.),(1.,0.)]);e.extend([(8,9),(9,10),(10,11),(11,8)])
        self.assertIsNone(resolve(p,e,SeamLog(),1e-7))

    def test_chain_construction_obeys_shared_work_budget(self):
        from r2_bricks_interfaces import _collinear_chains
        from r2_bricks_seams import SeamLog
        p,e=self.fixture()
        with patch('r2_bricks_seams.MAX_PAIR_TESTS',0):
            with self.assertRaisesRegex(CatalogError,'budget'):_collinear_chains(p,e,SeamLog())

    def test_chain_construction_cancellation_escapes(self):
        from r2_bricks_interfaces import _collinear_chains
        from r2_bricks_seams import SeamLog
        p,e=self.fixture();log=SeamLog(lambda:(_ for _ in()).throw(InterruptedError()))
        log.pairs=127
        with self.assertRaises(InterruptedError):_collinear_chains(p,e,log)


class OriginalSeamCertificate(unittest.TestCase):
    def fixture(self):
        from r2_bricks_mesh_seams import repair
        raw=split_face();fixed,receipt=repair(raw)
        return raw,fixed,receipt

    def test_audit_independently_reconstructs_certified_mesh(self):
        raw,fixed,receipt=self.fixture();before=copy.deepcopy(raw)
        with patch('r2_bricks_mesh_seams.repair',side_effect=AssertionError('must not call producer')):
            actual,audit=checker.audit_mesh(raw,receipt)
        self.assertEqual(actual,fixed);self.assertEqual(raw,before)
        self.assertGreater(audit['audited_edge_pairs'],0)
        self.assertLessEqual(audit['max_original_vertex_shift_mm'],.01)

    def test_unbacked_vertex_movement_rejected(self):
        raw,_,receipt=self.fixture();receipt['vertex_corrections'][0]['to_mm'][0]+=.001
        with self.assertRaises(CatalogError):checker.audit_mesh(raw,receipt)

    def test_removed_pair_cannot_leave_its_point_movements(self):
        raw,_,receipt=self.fixture();receipt['matched_edge_pairs']=[]
        with self.assertRaises(CatalogError):checker.audit_mesh(raw,receipt)

    def test_duplicate_pair_rejected(self):
        raw,_,receipt=self.fixture();receipt['matched_edge_pairs'].append(receipt['matched_edge_pairs'][0])
        with self.assertRaises(CatalogError):checker.audit_mesh(raw,receipt)

    def test_wrong_vertex_identity_and_claimed_shift_rejected(self):
        for key in ('vertex','shift_mm'):
            raw,_,receipt=self.fixture();receipt['vertex_corrections'][0][key]+=1
            with self.assertRaises(CatalogError):checker.audit_mesh(raw,receipt)

    def test_audit_budget_and_cancellation(self):
        raw,_,receipt=self.fixture()
        with patch.object(checker,'MAX_AUDIT_WORK',0):
            with self.assertRaisesRegex(CatalogError,'budget'):checker.audit_mesh(raw,receipt)
        with self.assertRaises(InterruptedError):checker.audit_mesh(raw,receipt,lambda:(_ for _ in()).throw(InterruptedError()))


class AuthorizedHornSeams(unittest.TestCase):
    def test_only_53451_can_use_user_approved_gap(self):
        from r2_bricks_mesh_seams import repair
        raw=split_face(.012)
        for part in (None,'fixture','53451a','60474'):
            _,receipt=repair(raw,part_num=part)
            self.assertEqual(receipt['limit_mm'],.01);self.assertFalse(receipt['used'])
        fixed,receipt=repair(raw,part_num='53451')
        self.assertTrue(receipt['used']);self.assertEqual(receipt['limit_mm'],.013)
        self.assertLessEqual(receipt['max_vertex_shift_mm'],.0065)
        self.assertEqual(checker.audit_mesh(raw,receipt,part_num='53451')[0],fixed)

    def test_authorized_hard_gap_limit_not_exceeded(self):
        from r2_bricks_mesh_seams import repair
        raw=split_face(.013001);fixed,receipt=repair(raw,part_num='53451')
        self.assertFalse(receipt['used']);self.assertEqual(fixed,raw)

    def test_independent_audit_rejects_exception_for_any_other_part(self):
        from r2_bricks_mesh_seams import repair
        raw=split_face(.012);_,receipt=repair(raw,part_num='53451')
        for part in (None,'fixture','60474','53451a'):
            with self.assertRaises(CatalogError):checker.audit_mesh(raw,receipt,part_num=part)

    def test_smaller_point_shift_bound_is_explicitly_preserved(self):
        from r2_bricks_mesh_seams import repair
        raw=split_face(.0128);fixed,receipt=repair(raw,part_num='53451')
        for old,new in zip(raw,fixed):
            for a,b in zip(old,new):self.assertLessEqual(math.dist(a,b),.0065)
        self.assertEqual(len(raw),len(fixed));self.assertEqual(receipt['triangles_deleted'],0)

    def test_tampered_exception_target_cannot_pass_audit(self):
        from r2_bricks_mesh_seams import repair
        raw=split_face(.012);_,receipt=repair(raw,part_num='53451')
        receipt['vertex_corrections'][0]['to_mm'][0]+=.001
        with self.assertRaises(CatalogError):checker.audit_mesh(raw,receipt,part_num='53451')

    def test_sorted_endpoint_index_matches_exhaustive_pair_uniqueness(self):
        from r2_bricks_mesh_seams import repair
        from collections import Counter
        for gap in (.0001,.004,.009,.012):
            raw=split_face(gap);fixed,receipt=repair(raw,part_num='53451')
            balance=Counter()
            for tri in raw:
                for a,b in zip(tri,tri[1:]+tri[:1]):
                    a,b=tuple(a),tuple(b)
                    if a!=b:balance[tuple(sorted((a,b)))]+=1 if a<b else -1
            edges=[(a,b)if v==1 else(b,a)for(a,b),v in balance.items()if abs(v)==1]
            for record in receipt['matched_edge_pairs']:
                a,b,c,d=map(tuple,record['edges'])
                matches=[(e,f)for e,f in edges if(e,f)!=(a,b)and math.dist(a,f)<=.013 and math.dist(b,e)<=.013]
                self.assertEqual(matches,[(c,d)])
            self.assertEqual(checker.audit_mesh(raw,receipt,part_num='53451')[0],fixed)

    def test_global_section_seam_limit_is_still_001(self):
        import r2_bricks_seams as seams
        import r2_bricks_edge_strips as strips
        self.assertEqual(seams.MAX_GAP_MM,.01)
        self.assertEqual(strips.MAX_GAP_MM,.01)


class ActualSourceByteGate(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'staged.gcode';self.raw=prism(box(0,0,4,4))
        identity=[[1,0,0],[0,1,0],[0,0,1]]
        self.parts=[dict(source_mesh_seams={},source_vertex_seams={},print_orientation=dict(matrix=identity),slice=dict(layer_h=.2))]
        self.plate=dict(instances=[dict(name='BRICK_1',row=0,placement=dict(rotated=False),source_to_bed=dict(matrix=identity,translation_mm=[0,0,0],scale=1))])
        self.text='G90\nM83\nEXCLUDE_OBJECT_START NAME=BRICK_1\nAPPLY_TYPE TYPE=WALL-OUTER\nG0 X1 Y1 Z0.2\nG1 X2 Y1 E0.1 F1200\nEXCLUDE_OBJECT_END NAME=BRICK_1\n'
    def verify(self,text=None):
        self.path.write_text(text or self.text)
        return checker.verify_plate(self.path,self.plate,self.parts,{0:self.raw})

    def test_actual_bytes_whole_centerline_not_only_midpoint(self):
        proof=self.verify();self.assertEqual(proof['checked_body_centerline_segments'],1)
        self.assertTrue(proof['actual_gcode_read']);self.assertEqual(proof['coordinate_tolerance_mm'],0)

    def test_actual_endpoint_outside_rejected_even_with_midpoint_inside(self):
        with self.assertRaisesRegex(CatalogError,'ausserhalb'):
            self.verify(self.text.replace('G1 X2 Y1','G1 X4.1 Y1'))

    def test_modified_actual_gcode_cannot_pass_old_manifest(self):
        with self.assertRaises(CatalogError):self.verify(self.text.replace('G1 X2 Y1','G1 X100 Y100'))

    def test_missing_or_unknown_object_rejected(self):
        for text in [self.text.replace('BRICK_1','OTHER'),self.text.replace('EXCLUDE_OBJECT_END NAME=BRICK_1\n','')]:
            with self.assertRaises(CatalogError):self.verify(text)

    def test_wrong_units_or_motion_modes_rejected(self):
        for token in ('G91','G20','M82'):
            with self.assertRaises(CatalogError):self.verify(self.text.replace('G90','G90\n'+token))

    def test_inverted_scaled_or_different_transform_rejected(self):
        for matrix in ([[2,0,0],[0,1,0],[0,0,1]],[[-1,0,0],[0,1,0],[0,0,1]]):
            self.parts[0]['print_orientation']['matrix']=matrix
            with self.assertRaises(CatalogError):self.verify()

    def test_quarter_turn_packing_is_independently_inverted(self):
        self.plate['instances'][0]['placement']['rotated']=True
        self.plate['instances'][0]['source_to_bed']['matrix']=[[0,-1,0],[1,0,0],[0,0,1]]
        result=self.verify(self.text.replace('X1 Y1','X-1 Y1').replace('X2 Y1','X-1 Y2'))
        self.assertEqual(result['outside_segments'],0)

    def test_unimplemented_corner_certificate_stays_blocked(self):
        self.parts[0]['source_vertex_seams']={'corrections':[{}]}
        with self.assertRaisesRegex(CatalogError,'Ecknaht'):self.verify()

    def test_file_line_body_field_and_work_limits(self):
        for name in ('MAX_FILE_BYTES','MAX_LINES','MAX_BODY_SEGMENTS','MAX_FIELDS','MAX_TOTAL_FIELD_WORK'):
            with patch.object(checker,name,0):
                with self.assertRaisesRegex(CatalogError,'budget'):self.verify()

    def test_actual_producer_calls_reference_before_publication_and_keeps_proof(self):
        import r2_bricks_gcode as g
        import r2_bricks_orientation as orientation
        real_choose=orientation.choose
        def interfaces(*args,**kwargs):
            plan,receipt=real_choose(*args,**kwargs);plan['source_seams']['exact_internal_source_interfaces']=[{'fixture':True}]
            return plan,receipt
        with patch.object(orientation,'choose',side_effect=interfaces):
            files=g.build(source(self.raw),basket(),self.temp.name,**settings())
        manifest=json.loads(Path(files[-1]).read_text());proof=manifest['plates'][0]['independent_original_source_check']
        self.assertTrue(proof['whole_centerlines_inside']);self.assertGreater(proof['checked_body_centerline_segments'],1)

    def test_whole_job_rebinds_local_proof_rows_after_multiple_batches(self):
        import r2_bricks_gcode as g
        import r2_bricks_orientation as orientation
        real_choose=orientation.choose
        def interfaces(*args,**kwargs):
            plan,receipt=real_choose(*args,**kwargs);plan['source_seams']['exact_internal_source_interfaces']=[{'fixture':True}]
            return plan,receipt
        request=basket(32,color=4)+basket(1,color=2)
        with patch.object(orientation,'choose',side_effect=interfaces):
            files=g.build(source(self.raw),request,self.temp.name,**settings())
        manifest=json.loads(Path(files[-1]).read_text())
        self.assertEqual(manifest['quantity_check']['generated_instances'],33)
        for plate in manifest['plates']:
            rows={item['row']for item in plate['instances']};proof=plate['independent_original_source_check']
            self.assertEqual({int(row)for row in proof['mesh_audits']},rows)
            self.assertEqual({field['row']for field in proof['source_fields']},rows)
        self.assertIn(1,{field['row']for p in manifest['plates']for field in p['independent_original_source_check']['source_fields']})

    def test_missing_reference_proof_still_cannot_publish_any_gcode(self):
        import r2_bricks_gcode as g
        import r2_bricks_orientation as orientation
        from r2_bricks_job import BricksJobError
        real_choose=orientation.choose
        def interfaces(*args,**kwargs):
            plan,receipt=real_choose(*args,**kwargs);plan['source_seams']['exact_internal_source_interfaces']=[{'fixture':True}]
            return plan,receipt
        with patch.object(orientation,'choose',side_effect=interfaces),patch.object(checker,'verify_plate',return_value=None):
            with self.assertRaises(BricksJobError):g.build(source(self.raw),basket(),self.temp.name,**settings())
        self.assertEqual(list(Path(self.temp.name).rglob('*.gcode')),[])


if __name__=='__main__':unittest.main()
