"""Recovery keeps receipts replayable and independent on restart."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_durable_output as output
import r2_durable_tree as tree
from r2_durable_queue import DurableQueue

class DurableIntegrity(unittest.TestCase):
    def test_duplicate_group_rejected_before_receipt_and_can_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a';b=root/'b';a.write_text('one');b.write_text('two');target=root/'Target-Mold.gcode';jid='a'*32
            with self.assertRaisesRegex(ValueError,'duplicate output target'):
                output.publish(d,jid,[(str(a),str(target)),(str(b),str(target))])
            self.assertIsNone(output.recover(d,jid));self.assertFalse(target.exists())
            paths=output.publish(d,jid,[(str(a),str(target)),(str(b),str(root/'Other-Mold.gcode'))])
            self.assertEqual(['one','two'],[Path(x).read_text() for x in paths])

    def test_output_source_modified_during_copy_is_not_receipted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);a=root/'a';a.write_bytes(b'x'*1024);target=root/'A-Shape.gcode';calls=[];jid='b'*32
            def tick():
                calls.append(1)
                if len(calls)==2:
                    with a.open('ab') as f:f.write(b'edit')
            with self.assertRaisesRegex(ValueError,'changed while copying'):
                output.publish(d,jid,[(str(a),str(target))],tick=tick)
            self.assertIsNone(output.recover(d,jid));self.assertFalse(target.exists())
            paths=output.publish(d,jid,[(str(a),str(target))]);self.assertEqual(a.read_bytes(),Path(paths[0]).read_bytes())

    def test_tree_file_changed_during_hash_not_published(self):
        with tempfile.TemporaryDirectory() as d:
            jid='c'*32;work=Path(tree.prepare(d,jid,'blocks'));src=work/'part.json';src.write_text('data')
            mutated=[]
            def mutate():
                if not mutated:
                    mutated.append(True)
                    with src.open('a') as f:f.write('edited')
            with self.assertRaisesRegex(ValueError,'changed while hashing'):
                tree.commit(d,jid,'blocks',[str(src)],tick=mutate)
            self.assertIsNone(tree.recover(d,jid,'blocks'));self.assertFalse((Path(d)/'Blocks'/('Auftrag-'+jid)).exists())
            paths=tree.commit(d,jid,'blocks',[str(src)])
            self.assertEqual('dataedited',Path(paths[0]).read_text())

    def test_malformed_tree_receipt_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            jid='d'*32;work=Path(tree.prepare(d,jid,'blocks'));src=work/'part.json';src.write_text('{}')
            class Stop(BaseException):pass
            with patch.object(tree,'_rename_noreplace',side_effect=Stop):
                with self.assertRaises(Stop):tree.commit(d,jid,'blocks',[str(src)])
            receipt=work/'.r2-tree-result.json';doc=json.loads(receipt.read_text());doc['assets']=[doc['files'][0]];receipt.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,'duplicate directory output'):
                tree.recover(d,jid,'blocks')
            self.assertFalse((Path(d)/'Blocks'/('Auftrag-'+jid)).exists())

    def test_bad_terminal_spool_does_not_block_other_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();q=DurableQueue(d);self.addCleanup(q.close)
            bad=q.enqueue('shape',{});good=q.enqueue('shape',{})
            with q._connect() as db:
                db.execute("UPDATE jobs SET state='completed'")
            base=root/'.r2-output-jobs';base.mkdir()
            for jid in (bad,good):(base/jid).mkdir()
            calls=[]
            def discard(root,jid):
                calls.append(jid)
                if jid==bad:raise ValueError('damaged spool')
            with patch('r2_queue_intake.discard_output_stage',side_effect=discard):
                self.assertEqual(1,q.collect_output_stages())
            self.assertEqual({bad,good},set(calls))

    def test_restart_independent_reconcilers_continue_after_failure(self):
        calls=[]
        def fail(self):calls.append('snapshots');raise ValueError('damaged area')
        def mark(name):
            def record(self,*args):calls.append(name)
            return record
        with tempfile.TemporaryDirectory() as d, \
            patch.object(DurableQueue,'collect_snapshots',fail), \
            patch.object(DurableQueue,'collect_output_stages',mark('output')), \
            patch.object(DurableQueue,'collect_tree_stages',mark('tree')), \
            patch.object(DurableQueue,'_sync_strict_resumed',mark('strict')), \
            patch.object(DurableQueue,'reconcile_strict_reports',mark('reports')), \
            patch.object(DurableQueue,'reconcile_deferred_plans',mark('deferred')), \
            patch.object(DurableQueue,'reconcile_catalog_terminal',mark('terminal')), \
            patch.object(DurableQueue,'reconcile_catalog_completed',mark('completed')):
            q=DurableQueue(d);q.close()
        self.assertEqual(['snapshots','output','tree','strict','reports','deferred','terminal','completed'],calls)

if __name__=='__main__':unittest.main()
