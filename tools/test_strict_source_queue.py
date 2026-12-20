"""Strict plate sources are copied before individual queue jobs run."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box
from test_release49_bricks_gcode import prism,source,basket,settings
from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS,StopWorker
from r2_durable_queue import DurableQueue
from r2_queue_intake import resolve_snapshot

class StrictSources(unittest.TestCase):
    def test_independent_generation_and_cancel_after_restart(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict queue>','exec'),env)
            http=source(prism(box(0,0,8,8)))
            manifest=env['_submit_strict_source_plates'](http,basket(2),settings(),lambda:None)[0]
            records=db.queued();self.assertEqual(2,len(records));self.assertEqual('strictsource',records[0][1])
            first=Path(resolve_snapshot(str(root),records[0][2]['source_copy']))
            second=Path(resolve_snapshot(str(root),records[1][2]['source_copy']))
            self.assertTrue(first.exists() and second.exists());self.assertNotEqual(first.stat().st_ino,second.stat().st_ino)
            http.files.clear();http.pages.clear();db.close();db=DurableQueue(d);self.addCleanup(db.close)
            db.transition(records[0][0],'queued','cancelled');self.assertFalse(first.exists());self.assertTrue(second.exists())
            report=json.loads(Path(manifest).read_text())
            self.assertEqual('CANCELLED',report['plates'][0]['status'])
            self.assertFalse(report['complete_requested_bom'])
            state.update(durable_journal=db)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('strict plate','p',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['p']
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            self.assertTrue(any(str(p).endswith('.gcode') and Path(p).is_file() for p in result['outputs']))
            self.assertEqual(2,len(json.loads(Path(manifest).read_text())['plates']))

    def test_missing_part_does_not_discard_others(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict planner>','exec'),env)
            rows=basket(1)+[{'id':'absent','color':'4','quantity':2,'data':{'part_num':'absent'}}]
            import r2_frozen_catalog as frozen
            from r2_catalog import CatalogSourceMissing
            capture=frozen.capture_part
            def checked_missing(http,row,config,tick):
                if row['id']=='absent':raise CatalogSourceMissing('source definitively absent')
                return capture(http,row,config,tick)
            with patch.object(frozen,'capture_part',side_effect=checked_missing):
                manifest=env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),rows,settings(),lambda:None)[0]
            doc=json.loads(Path(manifest).read_text());self.assertEqual(1,len(db.queued()))
            self.assertEqual(('absent',2),(doc['missing_parts'][0]['part'],doc['missing_parts'][0]['quantity']))

    def test_all_missing_manual_empty_job_without_child_jobs(self):
        import r2_frozen_catalog as frozen
        from r2_catalog import CatalogSourceMissing, CatalogError
        for error, progress, expected in ((CatalogSourceMissing('missing'), None, True),
                                           (CatalogError('invalid geometry'), None, False),
                                           (CatalogSourceMissing('missing'), {'plan':'parent'}, False)):
            with self.subTest(error=type(error).__name__, progress=progress), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict planner>','exec'),env)
                with patch.object(frozen,'capture_part',side_effect=error):
                    report=Path(env['_submit_strict_source_plates'](None,basket(1),settings(),lambda:None,progress_parent=progress)[0])
                doc=json.loads(report.read_text());self.assertEqual(expected,doc['empty_job']);self.assertFalse(db.queued())
                if expected:
                    text=(report.parent/doc['empty_gcode']).read_text()
                    self.assertEqual(1,text.count('PRINT_START MATERIAL='));self.assertEqual(1,sum(line == 'PRINT_END' for line in text.splitlines()))
                    self.assertFalse(doc['autostart'])
                else:self.assertFalse(list(root.rglob('*.gcode')))

    def test_cancel_and_processing_error_are_not_missing_parts(self):
        import r2_postproc as pp
        for error,expected in ((pp._JobCancelled('SKIP'),'CANCELLED'),(OSError('disk full'),'QUEUED')):
            with self.subTest(expected=expected), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_durable_job')]
                exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict queue>','exec'),env)
                manifest=env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0]
                jid,kind,payload=db.queued()[0]
                env['_spawn_job']('strict plate','p',env['_durable_job'](kind,payload),replay_id=jid)
                with patch('r2_bricks_gcode.build',side_effect=error):
                    with self.assertRaises(StopWorker):env['_job_worker']()
                doc=json.loads(Path(manifest).read_text())
                self.assertEqual(expected,doc['plates'][0]['status'])
                self.assertEqual(expected=='QUEUED',doc['complete_requested_bom'])
                self.assertEqual([],doc['missing_parts'])
                self.assertFalse(any('CATALOG_MISSING ACTION=append' in m for m in msg))

    def test_barrier_and_unclaimed_cancellation_update_separate_plate_receipts(self):
        import r2_queue_intake as intake
        for mode in ('barrier','unclaimed'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict planner>','exec'),env)
                manifest=env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(2),settings(),lambda:None)[0]
                records=db.queued()
                if mode=='barrier':self.assertEqual(2,intake.cancel_saved(str(root))[0])
                else:self.assertEqual(2,db.cancel_unclaimed(set()))
                doc=json.loads(Path(manifest).read_text())
                self.assertEqual(['CANCELLED','CANCELLED'],[plate['status'] for plate in doc['plates']])
                self.assertFalse(doc['complete_requested_bom'])
                self.assertEqual([],doc['missing_parts'])
                for _,_,payload in records:
                    with self.assertRaises(FileNotFoundError):resolve_snapshot(str(root),payload['source_copy'])
                self.assertEqual([],db.queued())

    def test_report_rejects_mismatched_job_without_modifying_manifest(self):
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict planner>','exec'),env)
            manifest=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            _,_,payload=db.queued()[0];before=manifest.read_bytes()
            with self.assertRaisesRegex(ValueError,'mismatch'):
                intake.update_strict_report(str(root),payload,'f'*32,'CANCELLED')
            self.assertEqual(before,manifest.read_bytes())

    def test_restart_preserves_user_cancel_and_resumes_interrupted(self):
        for state,expected in (('cancelled','CANCELLED'),('running','QUEUED')):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d)
                state_obj,reg,msg,env=QueueLifecycle().make_queue(root);state_obj.update(durable_journal=db,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict planner>','exec'),env)
                manifest=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
                jid,_,payload=db.queued()[0]
                # Simulate process loss between the SQLite commit and report write.
                with db._connect() as sql:sql.execute('UPDATE jobs SET state=? WHERE id=?',(state,jid))
                db.close();db=DurableQueue(d);self.addCleanup(db.close)
                doc=json.loads(manifest.read_text());self.assertEqual(expected,doc['plates'][0]['status'])
                if state=='running':
                    self.assertEqual([jid],[row[0] for row in db.queued()])
                    self.assertTrue(Path(resolve_snapshot(str(root),payload['source_copy'])).exists())
                else:
                    self.assertFalse(doc['complete_requested_bom']);self.assertEqual([],db.queued())

    def test_parallel_receipt_updates_keep_both_plates(self):
        import threading
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict planner>','exec'),env)
            manifest=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(2),settings(),lambda:None)[0])
            records=db.queued();errors=[];barrier=threading.Barrier(2)
            def update(jid,payload):
                try:
                    barrier.wait();intake.update_strict_report(str(root),payload,jid,'CANCELLED')
                except Exception as exc:errors.append(exc)
            threads=[threading.Thread(target=update,args=(jid,payload)) for jid,_,payload in records]
            for thread in threads:thread.start()
            for thread in threads:thread.join()
            self.assertEqual([],errors)
            self.assertEqual(['CANCELLED','CANCELLED'],[p['status'] for p in json.loads(manifest.read_text())['plates']])

    def test_completed_receipt_is_reused_after_crash_before_queue_commit(self):
        import r2_bricks_gcode
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict queue>','exec'),env)
            manifest=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            jid,kind,payload=db.queued()[0];db.transition(jid,'queued','running')
            original=env['_durable_job'](kind,payload)()
            self.assertEqual('DONE',json.loads(manifest.read_text())['plates'][0]['status'])
            db.close();db=DurableQueue(d);self.addCleanup(db.close);state['durable_journal']=db
            self.assertEqual('DONE',json.loads(manifest.read_text())['plates'][0]['status'])
            with patch.object(r2_bricks_gcode,'build',side_effect=AssertionError('must not rebuild')):
                restored=env['_durable_job'](kind,db.queued()[0][2])()
            self.assertEqual(original,restored)
            self.assertTrue(all(Path(path).is_file() for path in restored))

def print_files(root):
    from r2_preview_data import is_preview
    return [path for path in root.rglob('*.gcode') if not is_preview(path)]

class OwnedStrictRecovery(unittest.TestCase):
    def test_after_publication_report_failure_reuses_same_plate_after_restart(self):
        import r2_queue_intake as intake
        import r2_bricks_gcode
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<owned strict>','exec'),env)
            report=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('strict','first',env['_durable_job'](kind,payload),replay_id=jid)
            with patch.object(intake,'update_strict_report',side_effect=OSError('simulated loss of receipt')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            files=print_files(root);self.assertEqual(1,len(files));first=files[0]
            from r2_preview_data import is_preview
            image=Path(str(first)+'.png.gcode');self.assertTrue(is_preview(image))
            from r2_strict_plate_recovery import recover
            image_bytes=image.read_bytes();image.write_bytes(image_bytes+b'tampered')
            with self.assertRaisesRegex(ValueError,'preview differs'):recover(str(root),payload)
            image.write_bytes(image_bytes)
            self.assertTrue(payload['owned_output']);self.assertTrue(first.is_file())
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            with db._connect() as sql:sql.execute('UPDATE job_retries SET due=0')
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<owned strict restart>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('strict','second',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['second']
            with patch.object(r2_bricks_gcode,'build',side_effect=AssertionError('must reuse existing output')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            self.assertEqual([first],print_files(root))
            doc=json.loads(report.read_text());self.assertEqual('DONE',doc['plates'][0]['status'])
            self.assertEqual(1,doc['plates'][0]['finished_quantity'])

    def test_owned_job_does_not_trust_unverified_plan_paths(self):
        import r2_postproc as pp
        import r2_bricks_gcode
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<owned strict proof>','exec'),env)
            manifest=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            jid,kind,payload=db.queued()[0]
            unrelated,_=pp.make_shape(shape='SQUARE',size_x=20,size_y=20,height=2,out_dir=str(root))
            doc=json.loads(manifest.read_text());doc['plates'][0]['status']='DONE';doc['plates'][0]['files']=[Path(unrelated).name]
            manifest.write_text(json.dumps(doc))
            with patch.object(r2_bricks_gcode,'build',side_effect=RuntimeError('actual builder reached')):
                with self.assertRaisesRegex(RuntimeError,'actual builder reached'):
                    env['_durable_job'](kind,payload)()
            self.assertTrue(Path(unrelated).is_file())

    def test_recovery_rejects_changed_output(self):
        from r2_strict_plate_recovery import recover
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);plan='Teileplan-'+'a'*32;jid='b'*32
            parent=root/'Bricks'/plan/'Platte-00001'/'Bricks'/'OriginalGcode-V0001'
            parent.mkdir(parents=True)
            f=parent/'V0001_Bricks_C4_P0001.gcode';f.write_text('modified\n')
            (parent/'manifest.json').write_text(json.dumps({'plates':[{'file':f.name,'gcode_sha256':hashlib.sha256(b'original').hexdigest()}]}))
            payload={'plan':plan,'number':1,'job_id':jid}
            with self.assertRaisesRegex(ValueError,'differs'):recover(str(root),payload)

    def test_published_strict_plate_recovers_without_frozen_source(self):
        import r2_queue_intake as intake
        import r2_bricks_gcode
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict missing source>','exec'),env)
            report=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('strict','first',env['_durable_job'](kind,payload),replay_id=jid)
            with patch.object(intake,'update_strict_report',side_effect=OSError('temporary report error')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            files=print_files(root);self.assertEqual(1,len(files))
            from r2_preview_data import is_preview
            self.assertTrue(is_preview(str(files[0])+'.png.gcode'))
            Path(resolve_snapshot(str(root),payload['source_copy'])).unlink()
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            with db._connect() as sql:sql.execute('UPDATE job_retries SET due=0')
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict recovery>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('strict','replay',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['replay']
            with patch.object(r2_bricks_gcode,'build',side_effect=AssertionError('must not rebuild')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            self.assertEqual(files,print_files(root))
            self.assertEqual('DONE',json.loads(report.read_text())['plates'][0]['status'])
