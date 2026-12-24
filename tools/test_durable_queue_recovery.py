#!/usr/bin/env python3
"""Isolated journal restart and storage-fault checks; not a power-cut test."""
import sqlite3
import tempfile
import unittest
from r2_durable_queue import DurableQueue

class Recovery(unittest.TestCase):
    def test_restart_resumes_running_in_fifo_order(self):
        with tempfile.TemporaryDirectory() as d:
            q = DurableQueue(d)
            ids = [q.enqueue('range', {'source': str(i)}) for i in range(3)]
            q.transition(ids[0], 'queued', 'running')
            with self.assertRaises(BlockingIOError):
                DurableQueue(d)
            q.close()
            q = DurableQueue(d)
            try:
                self.assertEqual(ids, [row[0] for row in q.queued()])
                self.assertEqual(0, q.interrupted_count())
                with self.assertRaises(ValueError):
                    q.transition(ids[0], 'running', 'completed')
            finally:
                q.close()


    def test_committed_plate_batch_recovered_once_without_replanning_parent(self):
        with tempfile.TemporaryDirectory() as d:
            q=DurableQueue(d)
            parent=q.enqueue('frame',{'source':'example'})
            q.transition(parent,'queued','running')
            children=[('a'*32,{'source':'one'}),('b'*32,{'source':'two'})]
            q.enqueue_plate_batch(children,kind='frame',parent_id=parent)
            q.close();q=DurableQueue(d);self.addCleanup(q.close)
            self.assertEqual([x[0] for x in children],[x[0] for x in q.queued()])
            with q._connect() as db:
                self.assertEqual('completed',db.execute('SELECT state FROM jobs WHERE id=?',(parent,)).fetchone()[0])
            q.close();q=DurableQueue(d);self.addCleanup(q.close)
            self.assertEqual([x[0] for x in children],[x[0] for x in q.queued()])

    def test_failed_batch_insert_rolls_back_parent_marker(self):
        with tempfile.TemporaryDirectory() as d:
            q=DurableQueue(d);parent=q.enqueue('frame',{})
            q.transition(parent,'queued','running')
            q.MAX_PENDING=1
            with self.assertRaisesRegex(ValueError,'full'):
                q.enqueue_plate_batch([('a'*32,{})],kind='frame',parent_id=parent)
            q.close();q=DurableQueue(d);self.addCleanup(q.close)
            self.assertEqual([parent],[item[0] for item in q.queued()])

    def test_corrupt_queued_records_do_not_block_healthy_jobs_or_lose_inputs(self):
        import contextlib,io,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            q=DurableQueue(d);self.addCleanup(q.close)
            good1=q.enqueue('range',{'source':'one'})
            bad1=q.enqueue('range',{'source':'bad'})
            bad2=q.enqueue('range',{'source':'bad2'})
            good2=q.enqueue('range',{'source':'two'})
            snapshot=Path(d)/'.r2-queue-inputs'/bad1
            snapshot.mkdir(parents=True);(snapshot/'evidence').write_text('keep')
            with q._connect() as db:
                db.execute('UPDATE jobs SET payload=? WHERE id=?',('{broken',bad1))
                db.execute('UPDATE jobs SET payload=? WHERE id=?',('[]',bad2))
            log=io.StringIO()
            with contextlib.redirect_stdout(log):
                self.assertEqual([good1,good2],[row[0] for row in q.queued()])
                self.assertEqual(2,q.invalid_ready_count())
                self.assertEqual([good1,good2],[row[0] for row in q.queued()])
            self.assertEqual(1,log.getvalue().count(bad1));self.assertEqual(1,log.getvalue().count(bad2))
            self.assertEqual('keep',(snapshot/'evidence').read_text())
            with q._connect() as db:
                self.assertEqual(('queued','{broken'),db.execute('SELECT state,payload FROM jobs WHERE id=?',(bad1,)).fetchone())
                db.execute('UPDATE jobs SET payload=? WHERE id=?',(json.dumps({'schema':1,'data':{'source':'repaired'}}),bad1))
            self.assertEqual([good1,bad1,good2],[row[0] for row in q.queued()])
            self.assertEqual(1,q.invalid_ready_count())
            q.close();q=DurableQueue(d);self.addCleanup(q.close)
            self.assertEqual([good1,bad1,good2],[row[0] for row in q.queued()])
            self.assertEqual(1,q.invalid_ready_count())
            self.assertEqual('keep',(snapshot/'evidence').read_text())

    def test_excessive_or_deep_records_are_retained_without_blocking_feeders(self):
        import contextlib,io,time
        with tempfile.TemporaryDirectory() as d:
            q=DurableQueue(d);self.addCleanup(q.close)
            good=q.enqueue('range',{'source':'good'})
            deep='a'*32;large='b'*32
            with q._connect() as db:
                db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?)',(deep,'catalogplan','['*1100+']'*1100,'queued',time.time(),time.time(),''))
                db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?)',(large,'range','x'*70000,'queued',time.time(),time.time(),''))
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual([good],[row[0] for row in q.queued()])
                self.assertEqual(2,q.invalid_ready_count())
                self.assertEqual((0,0),q.unfed_parts())
            with q._connect() as db:
                self.assertEqual(['queued','queued'],[r[0] for r in db.execute('SELECT state FROM jobs WHERE id IN (?,?) ORDER BY id',(deep,large))])

    def test_read_only_inspector_survives_malformed_records(self):
        import subprocess,sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            q=DurableQueue(d);bad=q.enqueue('range',{});good=q.enqueue('range',{})
            with q._connect() as db:
                db.execute('UPDATE jobs SET payload=? WHERE id=?',('{"schema":1,"data":[]}',bad))
            q.close()
            run=subprocess.run([sys.executable,str(Path(__file__).with_name('r2_durable_queue.py')),'--data-dir',d],capture_output=True,text=True,timeout=10)
            self.assertEqual(0,run.returncode,run.stderr)
            self.assertIn(bad,run.stdout);self.assertIn(good,run.stdout)

    def test_malformed_running_strict_record_does_not_prevent_restart_or_clear(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            q=DurableQueue(d)
            bad='a'*32;q.enqueue_plate_batch([(bad,{})],kind='strictsource')
            good=q.enqueue('range',{'source':'good'})
            q.transition(bad,'queued','running')
            with q._connect() as db:
                db.execute('UPDATE jobs SET payload=? WHERE id=?',(json.dumps({'schema':1,'data':[]}),bad))
            q.close();q=DurableQueue(d);self.addCleanup(q.close)
            self.assertEqual([good],[row[0] for row in q.queued()])
            self.assertEqual(1,q.invalid_ready_count())
            self.assertEqual(1,q.cancel_unclaimed({good}))
            self.assertEqual([good],[row[0] for row in q.queued()])
            self.assertEqual(0,q.invalid_ready_count())
            with q._connect() as db:
                state,payload=db.execute('SELECT state,payload FROM jobs WHERE id=?',(bad,)).fetchone()
            self.assertEqual('cancelled',state);self.assertEqual([],json.loads(payload)['data'])

    def test_invalid_requests_do_not_enter_journal(self):
        with tempfile.TemporaryDirectory() as d:
            q = DurableQueue(d)
            try:
                for kind, payload in [('other', {}), ('range', {'value': float('nan')}),
                                      ('range', {'value': 'x' * 70000})]:
                    with self.assertRaises(ValueError): q.enqueue(kind, payload)
                self.assertEqual([], q.queued())
            finally:
                q.close()

if __name__ == '__main__': unittest.main(verbosity=2)
