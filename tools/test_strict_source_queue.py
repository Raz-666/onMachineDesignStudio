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
            manifest=env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),rows,settings(),lambda:None)[0]
            doc=json.loads(Path(manifest).read_text());self.assertEqual(1,len(db.queued()))
            self.assertEqual(('absent',2),(doc['missing_parts'][0]['part'],doc['missing_parts'][0]['quantity']))

    def test_cancel_and_processing_error_are_not_missing_parts(self):
        import r2_postproc as pp
        for error,expected in ((pp._JobCancelled('SKIP'),'CANCELLED'),(OSError('disk full'),'FAILED')):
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
                self.assertFalse(doc['complete_requested_bom'])
                self.assertEqual([],doc['missing_parts'])
                self.assertFalse(any('CATALOG_MISSING ACTION=append' in m for m in msg))
