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
