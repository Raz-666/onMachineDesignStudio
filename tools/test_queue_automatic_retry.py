"""Durable retries keep inputs, do not block later jobs and respect cancellation."""
import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle, StopWorker

class AutomaticRetry(unittest.TestCase):
    def test_valid_saved_job_runs_while_invalid_record_remains_owned(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            bad=q.enqueue('shape',{});good=q.enqueue('shape',{})
            with q._connect() as sql:sql.execute('UPDATE jobs SET payload=? WHERE id=?',('{invalid',bad))
            snapshot=Path(data)/'.r2-queue-inputs'/bad;snapshot.mkdir(parents=True);(snapshot/'source').write_text('retain')
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            def build():
                result=root/'good.gcode';result.write_text('G90\nG1 X1\n');return [str(result)]
            records=q.queued();self.assertEqual([good],[row[0] for row in records]);self.assertEqual(1,q.invalid_ready_count())
            env['_spawn_job']('valid','valid',build,replay_id=good);rid=state['job_ids']['valid']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertTrue((root/'good.gcode').is_file());self.assertEqual('retain',(snapshot/'source').read_text())
            with q._connect() as sql:
                self.assertEqual('queued',sql.execute('SELECT state FROM jobs WHERE id=?',(bad,)).fetchone()[0])
                self.assertEqual('completed',sql.execute('SELECT state FROM jobs WHERE id=?',(good,)).fetchone()[0])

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

    def test_permission_error_finishes_as_failed_without_retry(self):
        import errno
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1\n')
            jid='c'*32;intake.persist(str(root),'range',{'range_src':'part.gcode'},jid)
            q=DurableQueue(data);self.addCleanup(q.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            def denied(): raise PermissionError(errno.EACCES, 'permission denied')
            env['_spawn_job']('denied','one',denied,replay_id=jid);job=state['job_ids']['one']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('failed',reg.get(job)['state'])
            self.assertEqual(0,q.retry_waiting())
            self.assertEqual([],q.queued())

    def test_permanent_os_errors_fail_instead_of_retrying_forever(self):
        import errno
        from r2_retry_policy import is_transient
        for code in (errno.EACCES, errno.EPERM, errno.EROFS, errno.ENOTDIR,
                     errno.EISDIR, errno.ENAMETOOLONG, errno.EINVAL, errno.ELOOP):
            with self.subTest(errno=code):
                self.assertFalse(is_transient(OSError(code, 'error')))
        for code in (errno.ENOSPC, errno.EAGAIN, errno.ETIMEDOUT):
            with self.subTest(errno=code):
                self.assertTrue(is_transient(OSError(code, 'temporary')))
        self.assertTrue(is_transient(OSError('unspecified')))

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

class FinalizationRetry(unittest.TestCase):
    def test_finished_output_is_committed_after_storage_returns_without_rebuilding(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            q=DurableQueue(data);self.addCleanup(q.close)
            jid=q.enqueue('shape',{})
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            calls=[]
            def make():
                calls.append(1);p=root/'result.gcode';p.write_text('G90\nG1 X1\n');return [str(p)]
            env['_spawn_job']('part','one',make,replay_id=jid)
            def other():
                p=root/'other.gcode';p.write_text('G90\nG1 X2\n');return [str(p)]
            env['_spawn_job']('other','two',other)
            real=q.transition
            def failing(jid_,source,target,detail=''):
                if target=='completed':raise OSError('temporary journal failure')
                return real(jid_,source,target,detail)
            with patch.object(q,'transition',side_effect=failing):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual([1],calls)
            self.assertTrue((root/'other.gcode').is_file())
            self.assertEqual('completed',state['durable_finalization_pending'][jid]['outcome'])
            with q._connect() as sql:self.assertEqual('running',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])
            self.assertEqual(1,pp._retry_durable_finalizations(state))
            self.assertEqual({},state['durable_finalization_pending'])
            with q._connect() as sql:self.assertEqual('completed',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])
            self.assertEqual([1],calls)

    def test_committed_but_unacknowledged_completion_and_cancel_are_idempotent(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            jid=q.enqueue('shape',{});q.transition(jid,'queued','running')
            q.transition(jid,'running','completed')
            self.assertEqual('completed',q.settle_finished(jid,'completed','done'))
            jid=q.enqueue('shape',{});q.transition(jid,'queued','running')
            q.defer(jid,'offline')
            self.assertEqual(1,intake.cancel_saved(str(root))[0])
            self.assertEqual('cancelled',q.settle_finished(jid,'retry','offline'))
            self.assertEqual([],q.queued())

    def test_completion_commit_then_error_does_not_duplicate_output(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            jid=q.enqueue('shape',{});state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            calls=[]
            def produce():
                calls.append(1);p=root/'result.gcode';p.write_text('G90\nG1 X1\n');return [str(p)]
            env['_spawn_job']('part','one',produce,replay_id=jid)
            original=q.transition
            def committed_then_error(job,source,target,detail=''):
                original(job,source,target,detail)
                if target=='completed':raise OSError('lost acknowledgement')
            with patch.object(q,'transition',side_effect=committed_then_error):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual(1,pp._retry_durable_finalizations(state))
            self.assertEqual([1],calls)
            self.assertEqual([],q.queued())
            self.assertEqual(1,len(list(root.glob('*.gcode'))))

    def test_failed_retry_persistence_is_retried_without_a_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            jid=q.enqueue('shape',{})
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            def unavailable():raise OSError('temporary source error')
            env['_spawn_job']('part','one',unavailable,replay_id=jid)
            with patch.object(q,'defer',side_effect=OSError('journal unavailable')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('retry',state['durable_finalization_pending'][jid]['outcome'])
            self.assertEqual(1,pp._retry_durable_finalizations(state))
            self.assertEqual(1,q.retry_waiting())
            self.assertIn(jid,state['durable_retry_forget'])

    def test_clear_cancels_retry_even_if_retry_commit_was_uncertain(self):
        for committed in (False,True):
            with self.subTest(committed=committed), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
                jid=q.enqueue('shape',{});q.transition(jid,'queued','running')
                if committed:q.defer(jid,'network')
                state,reg,msg,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=q,durable_jobs={'one':{'id':jid,'state':'running'}},
                             durable_finalization_pending={jid:{'key':'one','outcome':'retry','detail':'network'}})
                with state['lock']:pp._job_drop_pending_locked(state)
                self.assertEqual('cancelled',state['durable_finalization_pending'][jid]['outcome'])
                self.assertEqual(1,pp._retry_durable_finalizations(state))
                with q._connect() as sql:
                    self.assertEqual('cancelled',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])
                self.assertEqual([],q.queued())

    def test_uncertain_claim_recovers_without_reboot_or_duplicate(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
            jid=q.enqueue('shape',{});state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            calls=[]
            def produce():
                calls.append(1);p=root/'part.gcode';p.write_text('G90\nG1 X1\n');return [str(p)]
            env['_spawn_job']('part','one',produce,replay_id=jid)
            original=q.transition
            def commit_but_lose_ack(job,source,target,detail=''):
                original(job,source,target,detail)
                if target=='running':raise OSError('claim acknowledgement lost')
            with patch.object(q,'transition',side_effect=commit_but_lose_ack):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual([],calls)
            self.assertTrue(state['durable_jobs']['one']['claim_uncertain'])
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual([1],calls)
            with q._connect() as sql:
                self.assertEqual('completed',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])

    def test_clear_after_unacknowledged_claim_cancels_without_running(self):
        for committed in (False, True):
            with self.subTest(committed=committed), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir();q=DurableQueue(data);self.addCleanup(q.close)
                jid=q.enqueue('shape',{})
                if committed:q.transition(jid,'queued','running')
                state,reg,msg,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=q,durable_jobs={'one':{'id':jid,'state':'queued','claim_uncertain':True}},
                             queue=[('part','one',lambda:[],None,0,0,0,0)],keys={'one'})
                with state['lock']:self.assertEqual(1,pp._job_drop_pending_locked(state))
                self.assertFalse(state['queue'])
                with q._connect() as sql:
                    self.assertEqual('cancelled',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])

    def test_recent_retry_cannot_permanently_jump_a_new_ready_job(self):
        with tempfile.TemporaryDirectory() as data:
            q=DurableQueue(data);self.addCleanup(q.close)
            older=q.enqueue('shape',{});q.transition(older,'queued','running')
            later=q.enqueue('shape',{})
            q.defer(older,'temporary')
            with q._connect() as sql:
                created=sql.execute('SELECT created FROM jobs WHERE id=?',(later,)).fetchone()[0]
                sql.execute('UPDATE jobs SET created=? WHERE id=?',(created-100,later))
                sql.execute('UPDATE job_retries SET due=? WHERE job_id=?',(created-10,older))
            self.assertEqual([later,older],[row[0] for row in q.queued()])
