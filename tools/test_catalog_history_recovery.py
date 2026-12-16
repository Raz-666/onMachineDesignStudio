"""Bounded idle reconciliation reaches beyond the recent startup window."""
import json
import tempfile
import unittest
from pathlib import Path
from r2_durable_queue import DurableQueue


class CatalogHistoryRecovery(unittest.TestCase):
    def test_old_receipts_beyond_recent_window_are_repaired_in_batches(self):
        with tempfile.TemporaryDirectory() as data:
            root = Path(data) / 'gcodes'
            plan = root / 'Bricks' / ('Teileplan-' + 'b' * 32)
            plan.mkdir(parents=True)
            first = 'a' * 32
            doc = {'schema': 'r2-strict-source-plates/1', 'plates': [
                {'job_id': first, 'number': 1, 'status': 'QUEUED'}],
                'pending_parts': [], 'missing_parts': [], 'complete_requested_bom': False}
            manifest = plan / 'manifest.json'
            manifest.write_text(json.dumps(doc))
            db = DurableQueue(data)
            self.addCleanup(db.close)
            source = {'schema': 1, 'data': {'plan': plan.name, 'plan_root': 'gcodes', 'number': 1}}
            with db._connect() as sql:
                sql.execute("INSERT INTO jobs VALUES(?,?,?,'completed',0,0,'')", (first, 'strictsource', json.dumps(source)))
                rows = [('%032x' % (i + 1), 'bricksplate', json.dumps({'schema':1,'data':{'batch':'c'*32, 'instances':[{}]}}), 1.0)
                        for i in range(1001)]
                sql.executemany("INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,'completed',?,?)",
                                [(jid,kind,payload,t,t) for jid,kind,payload,t in rows])
            db.reconcile_catalog_completed()
            self.assertEqual('QUEUED', json.loads(manifest.read_text())['plates'][0]['status'])
            cursor, done = db.reconcile_catalog_history(0, 64)
            self.assertFalse(done)
            self.assertEqual('DONE', json.loads(manifest.read_text())['plates'][0]['status'])
            seen = cursor
            while not done:
                cursor, done = db.reconcile_catalog_history(cursor, 64)
                self.assertGreaterEqual(cursor, seen)
                seen = cursor
            self.assertEqual(1002, cursor)

    def test_invalid_cursor_and_limit_are_rejected(self):
        with tempfile.TemporaryDirectory() as data:
            db = DurableQueue(data)
            self.addCleanup(db.close)
            for args in [(-1, 10), (0, 0), (0, 257), (True, 1)]:
                with self.assertRaises(ValueError):
                    db.reconcile_catalog_history(*args)
