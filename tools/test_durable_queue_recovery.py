#!/usr/bin/env python3
"""Isolated journal restart and storage-fault checks; not a power-cut test."""
import sqlite3
import tempfile
import unittest
from r2_durable_queue import DurableQueue

class Recovery(unittest.TestCase):
    def test_restart_preserves_fifo_but_never_replays_running(self):
        with tempfile.TemporaryDirectory() as d:
            q = DurableQueue(d)
            ids = [q.enqueue('range', {'source': str(i)}) for i in range(3)]
            q.transition(ids[0], 'queued', 'running')
            with self.assertRaises(BlockingIOError):
                DurableQueue(d)
            q.close()
            q = DurableQueue(d)
            try:
                self.assertEqual(ids[1:], [row[0] for row in q.queued()])
                self.assertEqual(1, q.interrupted_count())
                with self.assertRaises(ValueError):
                    q.transition(ids[0], 'running', 'completed')
            finally:
                q.close()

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
