#!/usr/bin/env python3
"""Whole-list jobs: real source bytes, complete quantities, atomic failure/STOP.

Generated test sources exercise the pipeline, never stand in for catalogue
originals. Pinned real-original receipts are kept separately.
"""
from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from shapely.geometry import box
import r2_bricks_gcode as g
import r2_bricks_job as jobs
import r2_catalog_service as service
import lego_rebrickable_ldraw_catalog as lego
from r2_catalog import CatalogError,Store
from test_release49_bricks_gcode import prism,ldraw,settings,extrusion,basket,source
from test_release40_catalogues import FakeHTTP


def row(name='a',quantity=1,color=4):
    return dict(id=name,color=str(color),quantity=quantity,data=dict(part_num=name,color_id=color,color_rgb='C91A09'))


def client(names=('a','b','c')):
    return FakeHTTP({lego.BASE+'parts/'+name+'/':dict(external_ids={'LDraw':[name]}) for name in names},
                    {'https://library.ldraw.org/library/official/parts/'+name+'.dat':ldraw(prism(box(0,0,8,8),0,1)) for name in names})


class OrientedSectionTests(unittest.TestCase):
    def test_closed_touching_and_overlapping_original_surfaces_union_not_xor(self):
        for a,b in [(box(0,0,8,8),box(4,0,12,8)),(box(0,0,8,8),box(8,0,12,8)),
                    (box(0,0,8,8),box(2,-2,6,10))]:
            mesh=prism(a)+prism(b);before=deepcopy(mesh)
            cut=g.section(mesh,.1)
            self.assertLess(cut.symmetric_difference(a.union(b)).area,1e-8)
            self.assertEqual(mesh,before)
            p=g.plan(mesh,.2,.4)
            self.assertTrue(p['layers'])

    def test_nested_positive_solid_is_not_invented_hole_real_cavity_stays_void(self):
        outer=box(0,0,12,12);inner=box(4,4,8,8)
        solid=g.section(prism(outer)+prism(inner),.1)
        self.assertLess(solid.symmetric_difference(outer).area,1e-8)
        cavity=g.section(prism(outer.difference(inner)),.1)
        self.assertLess(cavity.symmetric_difference(outer.difference(inner)).area,1e-8)

    def test_open_misoriented_and_opposite_duplicate_surfaces_not_closed_or_guessed(self):
        mesh=prism(box(0,0,8,8))+prism(box(4,0,12,8))
        # Delete an intersected side triangle, not a horizontal cap.
        for candidate in (mesh[1:],[[*reversed(t)] for t in mesh],mesh+[[*reversed(t)] for t in mesh]):
            with self.assertRaises(CatalogError):g.section(candidate,.1)

    def test_oriented_union_budget_and_stop(self):
        import r2_bricks_sections as sections
        mesh=prism(box(0,0,8,8))+prism(box(4,0,12,8))
        with patch.object(sections,'MAX_WINDING_TESTS',1):
            with self.assertRaises(CatalogError):g.section(mesh,.1)
        with self.assertRaises(InterruptedError):g.section(mesh,.1,tick=lambda:(_ for _ in ()).throw(InterruptedError()))


class WholeJobTests(unittest.TestCase):
    def test_entire_inventory_to_frozen_fifo_service_real_gcode_not_32_part_limit(self):
        http=client()
        inventory=[dict(part=dict(part_num='a',name='A'),color=dict(id=4,name='Red',rgb='C91A09'),quantity=65,is_spare=False),
                   dict(part=dict(part_num='b',name='B'),color=dict(id=14,name='Yellow',rgb='F2CD37'),quantity=7,is_spare=False),
                   dict(part=dict(part_num='c',name='Spare'),color=dict(id=4,name='Red'),quantity=9,is_spare=True)]
        http.pages[lego.BASE+'sets/test-1/parts/?page_size=1000&inc_minifig_parts=1']=dict(results=inventory,next=None)
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');push=[]
            try:
                lego.add_set(store,http,'test-1')
                requested=store.snapshot('bricks');self.assertEqual(sum(r['quantity'] for r in requested),72)
                token=service.put_token(store.root,'snapshots',dict(domain='bricks',parts=requested))
                # Live edits must not alter the already confirmed original inventory.
                store.clear('bricks')
                files=service.run_action(dict(catalog_action='gcode',catalog_snapshot=token,catalog_gcode_request=repr(settings())),d,push.append,store=store,http=http)
                m=json.loads(Path(files[-1]).read_text())
                self.assertEqual(m['quantity_check'],dict(requested_instances=72,generated_instances=72,requested_rows=2,generated_rows=2,exact=True))
                self.assertTrue(m['complete_parts_list']);self.assertFalse(m['assembled_set']);self.assertFalse(m['physical_fit_verified'])
                self.assertEqual(m['parts'][0]['data']['contributions'],{'set:test-1':65})
                self.assertEqual(len(m['plates']),4)
                seen={};total=0
                for p,f in zip(m['plates'],files[:-1]):
                    text=Path(f).read_text();moves=list(extrusion(text));self.assertTrue(moves)
                    definitions=[line for line in text.splitlines() if line.startswith('EXCLUDE_OBJECT_DEFINE ')]
                    self.assertEqual(len(definitions),len(p['instances']))
                    self.assertLessEqual(len(definitions),32)
                    self.assertEqual(p['gcode_sha256'],hashlib.sha256(Path(f).read_bytes()).hexdigest())
                    self.assertTrue(p['extrusion_check']['exact'])
                    for item in p['instances']:
                        self.assertEqual(str(item['color']),str(p['requested_color']))
                        seen.setdefault(item['part'],[]).append(item['row_copy'])
                        obj=[v for v in moves if v['obj']==item['name']]
                        self.assertTrue(obj)
                        self.assertTrue(all(v['feed']<=1200 for v in obj if abs(v['z']-.2)<1e-6))
                    total+=len(definitions)
                self.assertEqual(total,72);self.assertEqual(sorted(seen['a']),list(range(1,66)))
                self.assertEqual(sorted(seen['b']),list(range(1,8)))
                with (Path(files[-1]).parent/'BOM.csv').open() as stream:bom=list(csv.DictReader(stream))
                self.assertEqual([(r['part'],r['requested'],r['generated']) for r in bom],[('a','65','65'),('b','7','7')])
                for name,sha in m['documents'].items():self.assertEqual(hashlib.sha256((Path(files[-1]).parent/name).read_bytes()).hexdigest(),sha)
                self.assertIn('Original-Farb-ID',(Path(files[-1]).parent/'DRUCKPLAN.md').read_text())
                for cmd in ('M23','M24','SDCARD_PRINT_FILE','PRINT_START'):self.assertNotIn(cmd,'\n'.join(push))
            finally:store.close()

    def test_different_original_parts_still_share_color_plate_within_bounded_batch(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(client(),[row('a',2),row('b',3)],d,**settings())
            m=json.loads(Path(files[-1]).read_text())
            self.assertEqual(len(m['plates']),1)
            self.assertEqual({i['part'] for i in m['plates'][0]['instances']},{'a','b'})
            self.assertEqual(m['plates'][0]['extrusion_check']['objects'],5)

    def test_batch_move_budget_splits_quantity_instead_of_discarding_original(self):
        original=g._build_batch;attempts=[]
        def bounded(http,rows,*a,**kw):
            attempts.append(rows[0]['quantity'])
            if rows[0]['quantity']>2:raise jobs.BatchCapacityError('split')
            return original(http,rows,*a,**kw)
        with tempfile.TemporaryDirectory() as d,patch.object(g,'_build_batch',side_effect=bounded):
            files=g.build(client(),[row(quantity=9)],d,**settings())
            m=json.loads(Path(files[-1]).read_text())
            self.assertEqual(m['quantity_check']['generated_instances'],9)
            self.assertIn(9,attempts);self.assertTrue(all(len(p['instances'])<=2 for p in m['plates']))
            self.assertEqual(sorted(i['row_copy'] for p in m['plates'] for i in p['instances']),list(range(1,10)))

    def test_real_move_limit_is_per_bounded_batch_not_entire_inventory(self):
        moves=g.plan(prism(box(0,0,8,8)),.2,.4)['moves']
        with tempfile.TemporaryDirectory() as d,patch.object(g,'MAX_MOVES',moves*2):
            files=g.build(client(),[row(quantity=5)],d,**settings())
            self.assertEqual(json.loads(Path(files[-1]).read_text())['quantity_check']['generated_instances'],5)

    def test_missing_rows_do_not_block_usable_rows_or_overwrite_old_output(self):
        http=client()
        for part in ('missing','absent'):
            http.pages[lego.BASE+'parts/'+part+'/']=dict(external_ids={'LDraw':[part]})
        with tempfile.TemporaryDirectory() as d:
            old=g.build(http,[row()],d,**settings());oldbytes={f:Path(f).read_bytes() for f in old}
            selection=[row('a',40),row('missing',2),row('b',3),row('absent',4)]
            files=g.build(http,selection,d,**settings())
            manifest=json.loads(Path(files[-1]).read_text())
            self.assertEqual([r['part'] for r in manifest['missing_parts']],['missing','absent'])
            self.assertEqual([],manifest['failed_parts'])
            self.assertEqual(43,manifest['quantity_check']['generated_instances'])
            self.assertEqual(49,manifest['quantity_check']['requested_instances'])
            self.assertFalse(manifest['complete_parts_list'])
            self.assertEqual({f:Path(f).read_bytes() for f in old},oldbytes)
            self.assertEqual(len(list((Path(d)/'Bricks').glob('OriginalGcode-*'))),2)
            self.assertEqual(list((Path(d)/'Bricks').glob('.original-gcode-*')),[])
            self.assertTrue(any('parts/b/' in call[0] for call in http.calls))

    def test_cancel_after_first_hidden_batch_leaves_nothing_published(self):
        with tempfile.TemporaryDirectory() as d:
            def tick():
                if list(Path(d).glob('Bricks/.original-gcode-*/plate-*.gcode')):raise InterruptedError('STOP')
            with self.assertRaises(InterruptedError):g.build(client(),[row(quantity=65)],d,**settings(),tick=tick)
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])
            self.assertEqual(list(Path(d).rglob('pruefung.json')),[])
            self.assertEqual(list((Path(d)/'Bricks').glob('.original-gcode-*')),[])

    def test_cancel_at_outer_manifest_is_before_only_atomic_publication(self):
        with tempfile.TemporaryDirectory() as d:
            def tick():
                if list(Path(d).glob('Bricks/.original-gcode-*/manifest.json')):raise InterruptedError()
            with self.assertRaises(InterruptedError):g.build(client(),[row(quantity=35)],d,**settings(),tick=tick)
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_changed_source_between_batches_fails_closed(self):
        original=g._build_batch;calls=0
        def changed(*a,**kw):
            nonlocal calls
            result=original(*a,**kw);calls+=1
            if calls>1:
                p=Path(result[-1]);m=json.loads(p.read_text());m['parts'][0]['geometry']['ldraw']='changed.dat';p.write_text(json.dumps(m))
            return result
        with tempfile.TemporaryDirectory() as d,patch.object(g,'_build_batch',side_effect=changed):
            with self.assertRaises(jobs.BricksJobError) as e:g.build(client(),[row(quantity=33)],d,**settings())
            report=json.loads(Path(e.exception.report).read_text())
            self.assertEqual(report['failures'][0]['error_type'],'SourceChanged')
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_global_plate_bytes_and_disk_limits_are_not_silent_partial_success(self):
        for field,value in [('MAX_PLATES',1),('MAX_OUTPUT_BYTES',1),('DISK_RESERVE_BYTES',10**20)]:
            with tempfile.TemporaryDirectory() as d,patch.object(jobs,field,value):
                with self.assertRaises(CatalogError):g.build(client(),[row(quantity=65)],d,**settings())
                self.assertEqual(list(Path(d).rglob('*.gcode')),[])
                self.assertEqual(list((Path(d)/'Bricks').glob('OriginalGcode-*')),[])

    def test_invalid_list_identity_or_numeric_settings_before_source_access(self):
        http=client()
        for rows in ([],[row(quantity=True)],[row(quantity=100001)],[row()|dict(id=None)],
                     [row()|dict(color='4\nM112')],[row()|dict(data={'part_num':'b'})]):
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(CatalogError):g.build(http,rows,d,**settings())
        for kw in (dict(nozzle='bad'),dict(max_z=None),dict(bed=[0,0,True,220])):
            with tempfile.TemporaryDirectory() as d:
                with self.assertRaises(CatalogError):g.build(http,[row()],d,**(settings()|kw))
        self.assertEqual(http.calls,[])

    def test_reconcile_rejects_wrong_color_copies_missing_and_extra_instances(self):
        rows=[row(quantity=2)]
        good=dict(requested_color='4',instances=[dict(row=0,part='a',color='4',row_copy=i) for i in (1,2)])
        self.assertTrue(jobs.reconcile(rows,[good])['exact'])
        bads=[good|dict(requested_color='14'),good|dict(instances=good['instances'][:1]),
              good|dict(instances=[good['instances'][0]]*2),
              good|dict(instances=[good['instances'][0],good['instances'][1]|dict(row_copy=3)])]
        for bad in bads:
            with self.assertRaises(CatalogError):jobs.reconcile(rows,[bad])

    def test_actual_file_objects_checked_not_only_manifest_counts(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(client(),[row(quantity=2)],d,**settings());m=json.loads(Path(files[-1]).read_text())
            p=m['plates'][0];p['instances']=p['instances'][:1]
            with self.assertRaises(CatalogError):jobs.verify_plate(files[0],p)

    def test_source_support_failures_are_a_report_not_recolored_success(self):
        mesh=prism(box(0,0,8,8))
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(mesh,dict(fixed_face_palette={'4':'#FFFFFF'}))):
            with self.assertRaises(jobs.BricksJobError) as e:g.build(client(),[row(quantity=40)],d,**settings())
            report=json.loads(Path(e.exception.report).read_text())
            self.assertIn('Farbseparation',report['failures'][0]['detail'])
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_blocked_row_next_to_usable_rows_publishes_marked_partial_gcode(self):
        # Teilweise vorhanden: gesperrte Position fehlt, die druckbaren Teile sind als G-Code da und
        # als Teilauftrag markiert (complete_parts_list False, failed_parts mit Grund, BOM/Plan).
        good=prism(box(0,0,8,8)); original=lego.part_mesh
        def mixed(http,row,*a,**k):
            if row.get('part_num')=='bad':return (good,dict(fixed_face_palette={'4':'#FFFFFF'}))
            return original(http,row,*a,**k)
        with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',side_effect=mixed):
            files=g.build(client(('a','bad','b')),[row('a',5),row('bad',2),row('b',3)],d,**settings())
            manifest=json.loads(Path(files[-1]).read_text())
            self.assertFalse(manifest['complete_parts_list'])
            self.assertEqual(['bad'],[item['part'] for item in manifest['failed_parts']])
            self.assertEqual(8,manifest['quantity_check']['generated_instances'])
            self.assertEqual(10,manifest['quantity_check']['requested_instances'])
            self.assertFalse(manifest['quantity_check']['exact'])
            self.assertTrue(any(p.endswith('.gcode') for p in files))
            plan=(Path(files[-1]).parent/'DRUCKPLAN.md').read_text(encoding='utf-8')
            self.assertIn('Teilauftrag',plan)

    def test_small_job_source_gcode_bytes_unchanged_from_batch_producer(self):
        with tempfile.TemporaryDirectory() as d:
            a=g._build_batch(client(),[row(quantity=2)],Path(d)/'batch',**settings())
            b=g.build(client(),[row(quantity=2)],Path(d)/'job',**settings())
            self.assertEqual(Path(a[0]).read_bytes(),Path(b[0]).read_bytes())

    def test_input_settings_are_frozen_against_later_caller_edits(self):
        opts=settings();called=False
        def tick():
            nonlocal called
            if not called:opts['bed'][:]=[0,0,1,1];called=True
        with tempfile.TemporaryDirectory() as d:
            files=g.build(client(),[row(quantity=33)],d,**opts,tick=tick)
            m=json.loads(Path(files[-1]).read_text())
            self.assertEqual(m['settings']['bed'],[0,0,220,220])
            self.assertEqual(m['quantity_check']['generated_instances'],33)

    def test_same_id_color_repeated_rows_have_distinct_copy_identity(self):
        with tempfile.TemporaryDirectory() as d:
            rows=[row(quantity=2),row(quantity=3)];before=deepcopy(rows)
            files=g.build(client(),rows,d,**settings());m=json.loads(Path(files[-1]).read_text())
            self.assertEqual(rows,before)
            self.assertEqual(sorted(i['copy'] for p in m['plates'] for i in p['instances']),list(range(1,6)))
            self.assertEqual(m['quantity_check']['generated_instances'],5)

    def test_service_failure_status_unlock_and_no_raw_remote_gcode(self):
        http=client()
        http.pages[lego.BASE+'parts/a/']=CatalogError('REMOTE"\nM112\n')
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');push=[]
            try:
                token=service.put_token(store.root,'snapshots',dict(domain='bricks',parts=[row(quantity=40)]))
                with self.assertRaises(jobs.BricksJobError):service.run_action(dict(catalog_action='gcode',catalog_snapshot=token,catalog_gcode_request=repr(settings())),d,push.append,store=store,http=http)
                text='\n'.join(push)
                self.assertIn('Pruefbericht',text);self.assertIn('pending VALUE=False',text)
                self.assertIn('Gesperrt: 1',text)
                self.assertNotIn('M112',text);self.assertNotIn('REMOTE',text)
                self.assertEqual(list(Path(d).rglob('*.gcode')),[])
            finally:store.close()


if __name__=='__main__':unittest.main(verbosity=2)
