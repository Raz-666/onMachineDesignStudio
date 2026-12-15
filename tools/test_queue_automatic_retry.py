"""Durable retries keep inputs, do not block later jobs and respect cancellation."""
import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle, StopWorker

class AutomaticRetry(unittest.TestCase):
    def test_temporary_error_retries_without_blocking_other_work(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1\n')
            jid='a'*32;intake.persist(str(root),'range',{'range_src':'part.gcode'},jid)
            q=DurableQueue(data);self.addCleanup(q.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            def temporary():raise OSError('temporarily unavailable')
            out=root/'good.gcode'
            def good():out.write_text('G90\nG1 X1\n');return [str(out)]
            env['_spawn_job']('retry','one',temporary,replay_id=jid);first=state['job_ids']['one']
            env['_spawn_job']('other','two',good);second=state['job_ids']['two']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('retrying',reg.get(first)['state'])
            self.assertEqual('succeeded',reg.get(second)['state'])
            self.assertTrue(out.exists());self.assertEqual(1,q.retry_waiting());self.assertEqual([],q.queued())
            with q._connect() as sql:
                text=sql.execute('SELECT payload FROM jobs WHERE id=?',(jid,)).fetchone()[0]
            import json
            ref=json.loads(text)['data']['source_copy']
            self.assertTrue(Path(intake.resolve_snapshot(str(root),ref)).is_file())
            q.close();q=DurableQueue(data);self.addCleanup(q.close);state['durable_journal']=q
            self.assertEqual(1,q.retry_waiting())
            with q._connect() as sql:sql.execute('UPDATE job_retries SET due=0 WHERE job_id=?',(jid,))
            self.assertEqual([jid],[r[0] for r in q.queued()])
            env['_spawn_job']('retry','again',good,replay_id=jid);last=state['job_ids']['again']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(last)['state'])
            self.assertEqual([],q.queued());self.assertEqual(0,q.retry_waiting())
            with self.assertRaises(FileNotFoundError):intake.resolve_snapshot(str(root),ref)

    def test_retry_backoff_and_cancel_barrier_persist(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            jid=q.enqueue('shape',{});q.transition(jid,'queued','running')
            self.assertEqual(('retry',30),q.defer(jid,'temporary'))
            with q._connect() as sql:sql.execute('UPDATE job_retries SET due=0 WHERE job_id=?',(jid,))
            q.transition(jid,'queued','running');self.assertEqual(('retry',60),q.defer(jid,'temporary'))
            self.assertEqual(1,intake.cancel_saved(str(root))[0]);self.assertEqual(0,q.retry_waiting())
            q.close();q=DurableQueue(data);self.addCleanup(q.close);self.assertEqual([],q.queued())

    def test_parent_with_committed_children_is_never_planned_twice(self):
        with tempfile.TemporaryDirectory() as data:
            q=DurableQueue(data);self.addCleanup(q.close)
            parent=q.enqueue('frame',{});q.transition(parent,'queued','running')
            q.enqueue_plate_batch([('b'*32,{})],kind='frame',parent_id=parent)
            self.assertEqual(('completed',0),q.defer(parent,'late I/O error'))
            self.assertEqual(['b'*32],[x[0] for x in q.queued()])

    def test_classification_keeps_validation_errors_explicit(self):
        from r2_catalog import CatalogError
        for error in (OSError('disk'),MemoryError(),CatalogError('Catalogue network failed - old cache retained'),CatalogError('Catalogue HTTP 503 - old cache retained')):
            self.assertTrue(pp._job_retryable(error))
        for error in (ValueError('invalid geometry'),FileExistsError('occupied'),pp._JobCancelled('SKIP'),CatalogError('Catalogue key missing')):
            self.assertFalse(pp._job_retryable(error))

    def test_temporary_catalog_error_is_not_recorded_as_missing_part(self):
        import ast,copy
        import r2_catalog
        import r2_practical as practical
        from r2_catalog import CatalogError
        from test_bricks_plate_jobs import mesh
        from test_catalog_preparation_queue import SETTINGS
        from test_queue_lifecycle_block import FUNCTIONS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_brick_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<retry planner>','exec'),env)
            rows=[dict(id='3001',color='4',quantity=1,data={'part_num':'3001'})]
            with patch.object(practical,'checked_engine',return_value=Path(data)), \
                 patch.object(practical,'source_mesh',side_effect=CatalogError('Catalogue network failed - old cache retained')):
                with self.assertRaisesRegex(CatalogError,'network failed'):
                    practical.build(None,rows,str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)
            self.assertFalse(list(root.rglob('manifest.json')))

    def test_retry_created_before_dispatch_keeps_request(self):
        with tempfile.TemporaryDirectory() as data:
            q=DurableQueue(data);self.addCleanup(q.close);jid=q.enqueue('shape',{})
            self.assertEqual(('retry',30),q.defer(jid,'temporary file access',source='queued'))
            self.assertEqual([],q.queued());self.assertEqual(1,q.retry_waiting())
            self.assertEqual(1,q.cancel_unclaimed(set()));self.assertEqual(0,q.retry_waiting())

    def test_expired_worker_is_retried_after_it_exits_unless_user_cancelled(self):
        class DeadThread:
            def is_alive(self): return False
        for kill in (None,'SKIP'):
            with self.subTest(kill=kill), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
                durable=q.enqueue('shape',{});q.transition(durable,'queued','running')
                state,reg,msg,env=QueueLifecycle().make_queue(root)
                rid,_=reg.enqueue('old','a');reg.transition(rid,'running');reg.transition(rid,'stuck')
                state.update(thread=DeadThread(),zombie=('old','a'),busy=True,keys={'a'},
                             job_ids={'a':rid},kill=kill,durable_journal=q,durable_ready=True,
                             durable_jobs={'a':{'id':durable,'state':'running'}})
                with self.assertRaises(StopWorker):env['_job_worker']()
                self.assertEqual('cancelled' if kill else 'retrying',reg.get(rid)['state'])
                self.assertEqual(0 if kill else 1,q.retry_waiting())
