"""Available parts survive missing catalog rows; manifest records omissions."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_practical as practical
from r2_catalog import CatalogError, CatalogSourceMissing
from r2_durable_queue import DurableQueue
from test_bricks_plate_jobs import mesh
from test_catalog_preparation_queue import SETTINGS
from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS

class PartialBricksTests(unittest.TestCase):
    def test_practical_queue_keeps_available_and_reports_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_brick_plates']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            rows=[dict(id='3001',color='4',quantity=2,data={'part_num':'3001'}),dict(id='missing',color='4',quantity=3,data={'part_num':'missing'})]
            def source(http,row,tick):
                if row['id']=='missing':raise CatalogSourceMissing('nicht vorhanden')
                return mesh(),{'kind':'fixture'}
            with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'source_mesh',side_effect=source):
                result=practical.build(None,rows,str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)
            doc=json.loads(Path(result[0]).read_text())
            self.assertFalse(doc['complete_requested_bom']);self.assertEqual(5,doc['requested_instances'])
            self.assertEqual(('missing',3),(doc['missing_parts'][0]['part'],doc['missing_parts'][0]['quantity']))
            self.assertEqual(2,len(db.queued()[0][2]['instances']))

    def test_real_part_survives_unknown_set_inventory(self):
        from shapely.geometry import box
        from test_release49_bricks_gcode import prism,source,basket,settings
        import r2_bricks_gcode as strict
        marker=dict(id='SET-11515-1',color='0',quantity=2,data=dict(part_num='SET-11515-1',source_set='11515-1',inventory_unavailable=True))
        with tempfile.TemporaryDirectory() as d:
            files=strict.build(source(prism(box(0,0,8,8))),basket(1)+[marker],d,**settings())
            doc=json.loads(Path(files[-1]).read_text())
            self.assertEqual(1,doc['quantity_check']['generated_instances'])
            self.assertEqual(2,doc['quantity_check']['unknown_inventory_sets'])
            self.assertEqual('inventory-unknown',doc['missing_parts'][0]['source_status'])
            self.assertTrue(Path(files[0]).is_file())

    def test_strict_real_produces_available_plates_and_bom(self):
        from shapely.geometry import box
        from test_release49_bricks_gcode import prism,source,basket,settings
        import r2_bricks_gcode as strict
        with tempfile.TemporaryDirectory() as d:
            rows=basket(1)+[dict(id='missing',color='4',quantity=2,data={'part_num':'missing'})]
            import lego_rebrickable_ldraw_catalog as lego
            fake=source(prism(box(0,0,8,8)))
            fake.pages[lego.BASE+'parts/missing/']={'external_ids':{'LDraw':['missing']}}
            files=strict.build(fake,rows,d,**settings())
            manifest=json.loads(Path(files[-1]).read_text())
            self.assertFalse(manifest['complete_parts_list']);self.assertEqual('missing',manifest['missing_parts'][0]['part'])
            self.assertEqual((1,3),(manifest['quantity_check']['generated_instances'],manifest['quantity_check']['requested_instances']))
            self.assertIn('missing',(Path(files[-1]).parent/'DRUCKPLAN.md').read_text())
            self.assertTrue(Path(files[0]).is_file())

class BotanicalQueueTests(unittest.TestCase):
    def test_botanical_intake_and_partial_queue(self):
        import r2_queue_intake as intake
        from test_queue_lifecycle_block import StopWorker
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            values={'botanical_plant':'rose','botanical_posture':'gerade','botanical_quantity':1,
                    'botanical_export_mode':'PARTS','botanical_request':SETTINGS}
            intake.persist(str(root),'botanicals',values,'e'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_large_strict_plan','_feed_large_strict','_submit_brick_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<botanical watcher>','exec'),env)
            jid,kind,snap=db.queued()[0];payload=env['_intake_payload']('botanicals',snap,str(root));db.upgrade_intake(jid,'botanicals',payload)
            def run(record):
                jid,kind,payload=record;env['_spawn_job']('Botanicals',jid,env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids'][jid]
                with self.assertRaises(StopWorker):env['_job_worker']()
                return reg.get(rid)
            parent=run((jid,'botanicals',payload));self.assertEqual('succeeded',parent['state'],parent)
            manifest=Path(parent['outputs'][0]);self.assertEqual('succeeded',run(db.queued()[0])['state'])
            def source(http,row,tick):
                if row['id'] != '30374':raise CatalogSourceMissing('nicht vorhanden')
                return mesh(),{'kind':'fixture'}
            with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'source_mesh',side_effect=source):
                for record in [x for x in db.queued() if x[1]=='catalogplan']:run(record)
            doc=json.loads(manifest.read_text());self.assertGreater(len(doc['missing_parts']),0)
            self.assertFalse(doc['complete_requested_bom'])
            self.assertTrue(any(x[1]=='bricksplate' for x in db.queued()))

    def test_all_missing_still_produces_readable_report(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_brick_plates']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            rows=[dict(id='missing',color='4',quantity=3,data={'part_num':'missing'})]
            with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'source_mesh',side_effect=CatalogSourceMissing('nicht gefunden')):
                result=practical.build(None,rows,str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)
            path=Path(result[0]);report=json.loads(path.read_text())
            self.assertEqual('NO_PARTS',report['status']);self.assertEqual(3,report['missing_parts'][0]['quantity']);self.assertEqual([],db.queued())
            self.assertTrue(report['empty_job']);self.assertFalse(report['autostart'])
            text=(path.parent/report['empty_gcode']).read_text()
            self.assertEqual(1,text.count('PRINT_START MATERIAL='));self.assertEqual(1,sum(line == 'PRINT_END' for line in text.splitlines()))
            self.assertNotIn('_PURGE_SMART',text)

    def test_empty_queue_cancel_before_commit_removes_only_new_folder(self):
        class Stop(BaseException): pass
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_brick_plates']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            missing=[dict(position=1,part='absent',color='4',quantity=2,reason='missing')]
            prior=Path(env['_submit_brick_plates']([],SETTINGS,[],lambda:None,missing_parts=missing,requested_instances=2)[0]).parent
            original={p.name:p.read_bytes() for p in prior.iterdir() if p.is_file()}
            def stop():raise Stop()
            with self.assertRaises(Stop):
                env['_submit_brick_plates']([],SETTINGS,[],stop,missing_parts=missing,requested_instances=2)
            self.assertEqual(original,{p.name:p.read_bytes() for p in prior.iterdir() if p.is_file()})
            self.assertEqual([prior],list((root/'BricksPractical').glob('Batch-*')))
            self.assertEqual([],db.queued())

    def test_partial_failures_and_deferred_single_never_publish_empty_job(self):
        for reason,progress in ((CatalogError('invalid geometry'),None),
                                (CatalogSourceMissing('missing'),dict(plan='some-parent'))):
            with self.subTest(reason=type(reason).__name__), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_submit_brick_plates']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
                rows=[dict(id='missing',color='4',quantity=3,data={'part_num':'missing'})]
                def submit(planned,config,selected,tick,**kwargs):
                    return env['_submit_brick_plates'](planned,config,selected,tick,progress_parent=progress,**kwargs)
                with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'source_mesh',side_effect=reason):
                    result=practical.build(None,rows,str(root),submit_plates=submit,**SETTINGS)
                self.assertFalse(json.loads(Path(result[0]).read_text())['empty_job'])
                self.assertFalse(list(root.rglob('*.gcode')))
