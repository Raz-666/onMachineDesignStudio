"""Private queue input cleanup and races with real intake and SQLite."""
import os, sqlite3, tempfile, threading, unittest
from pathlib import Path
from unittest.mock import patch
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue

class SnapshotReconciliation(unittest.TestCase):
    def test_only_orphan_and_terminal_are_removed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'one.gcode').write_text('G1 X1\n')
            ids=['a'*32,'b'*32,'c'*32,'d'*32]
            for jid in ids[:3]:intake.persist(str(root),'twist',{'twist_file':'one.gcode','deg':15},jid)
            q=DurableQueue(d);q.transition(ids[0],'queued','running');q.close()
            q=DurableQueue(d);self.addCleanup(q.close)
            base=Path(d)/'.r2-queue-inputs';(base/ids[3]).mkdir();(base/ids[3]/'pending').write_text('orphan');(base/ids[3]/'.r2-managed-v1').touch()
            (base/'not-an-id').mkdir(); (base/('9'*32)).mkdir(); outside=Path(d)/'outside';outside.mkdir()
            os.symlink(outside,base/('e'*32))
            with q._connect() as db:db.execute("UPDATE jobs SET state='completed' WHERE id=?",(ids[1],))
            self.assertEqual(2,q.collect_snapshots())
            self.assertTrue((base/ids[0]).exists()) # interrupted
            self.assertFalse((base/ids[1]).exists()) # completed
            self.assertTrue((base/ids[2]).exists()) # queued
            self.assertFalse((base/ids[3]).exists()) # orphan
            self.assertTrue((base/'not-an-id').exists());self.assertTrue((base/('9'*32)).exists());self.assertTrue(outside.exists())
            self.assertTrue((base/('e'*32)).is_symlink())

    def test_copy_in_progress_is_never_collected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'one.gcode').write_text('original')
            jid='f'*32; started=threading.Event();release=threading.Event(); errors=[]
            real=intake.shutil.copyfileobj
            def slow(*a,**kw):
                started.set()
                if not release.wait(10):raise RuntimeError('copy wait timed out')
                return real(*a,**kw)
            def work():
                try:intake.persist(str(root),'twist',{'twist_file':'one.gcode','deg':15},jid)
                except BaseException as e:errors.append(e)
            with patch('r2_queue_intake.shutil.copyfileobj',side_effect=slow):
                t=threading.Thread(target=work);t.start();self.assertTrue(started.wait(5))
                q=DurableQueue(d);self.addCleanup(q.close)
                self.assertEqual(0,q.collect_snapshots())
                self.assertTrue((Path(d)/'.r2-queue-inputs'/jid).exists())
                release.set();t.join(10)
            self.assertFalse(t.is_alive());self.assertFalse(errors,errors)
            self.assertEqual(jid,q.queued()[0][0]);self.assertEqual(0,q.collect_snapshots())
            self.assertEqual('original',Path(intake.resolve_snapshot(str(root),q.queued()[0][2]['source_copy'])).read_text())

    def test_rejected_full_queue_cleans_uncommitted_copy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'one.gcode').write_text('x')
            jid='7'*32
            with patch.object(intake,'MAX_PENDING',0):
                with self.assertRaisesRegex(ValueError,'queue full'):
                    intake.persist(str(root),'twist',{'twist_file':'one.gcode','deg':15},jid)
            self.assertFalse((Path(d)/'.r2-queue-inputs'/jid).exists())
            q=DurableQueue(d);self.addCleanup(q.close);self.assertEqual([],q.queued())

    def test_watcher_start_cleans_only_managed_orphan(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)/'.r2-queue-inputs';base.mkdir()
            managed=base/('7'*32);managed.mkdir();(managed/'.r2-managed-v1').touch()
            old=base/('8'*32);old.mkdir()
            q=DurableQueue(d);self.addCleanup(q.close)
            self.assertFalse(managed.exists());self.assertTrue(old.exists())

    def test_unknown_state_and_unreadable_database_are_never_deleted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'one.gcode').write_text('x')
            jid='d'*32;intake.persist(str(root),'twist',{'twist_file':'one.gcode','deg':15},jid)
            q=DurableQueue(d);self.addCleanup(q.close)
            with q._connect() as db:db.execute("UPDATE jobs SET state='unknown' WHERE id=?",(jid,))
            self.assertEqual(0,q.collect_snapshots())
            with patch.object(q,'_connect',side_effect=sqlite3.DatabaseError('bad db')):
                with self.assertRaises(sqlite3.DatabaseError):q.collect_snapshots()
            self.assertTrue((Path(d)/'.r2-queue-inputs'/jid).exists())

if __name__=='__main__':unittest.main()
