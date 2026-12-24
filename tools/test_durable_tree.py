"""Recovery of atomically published generator directory trees."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_durable_tree as tree
from r2_durable_queue import DurableQueue

class Interrupted(BaseException):pass

class DurableTrees(unittest.TestCase):
    def test_tree_recovers_before_and_after_atomic_rename(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();jid='a'*32
            work=Path(tree.prepare(str(root),jid,'blocks'));folder=work/'Blocks'/'model';folder.mkdir(parents=True)
            stl=folder/'blocks.stl';stl.write_bytes(b'mesh');report=folder/'report.json';report.write_text('{}')
            (folder/'drawing.svg').write_text('<svg/>')
            with patch.object(tree,'_rename_noreplace',side_effect=Interrupted()):
                with self.assertRaises(Interrupted):tree.commit(str(root),jid,'blocks',[str(stl),str(report)])
            self.assertFalse((root/'Blocks'/('Auftrag-'+jid)).exists())
            paths=tree.recover(str(root),jid,'blocks')
            self.assertEqual(['blocks.stl','report.json'],[Path(p).name for p in paths])
            self.assertTrue(Path(paths[0]).with_name('drawing.svg').exists())
            self.assertEqual(paths,tree.recover(str(root),jid,'blocks'))

    def test_no_replace_and_changed_output_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);jid='b'*32;work=Path(tree.prepare(str(root),jid,'blocks'))
            f=work/'x.json';f.write_text('{}')
            dest=root/'Blocks'/('Auftrag-'+jid);dest.mkdir(parents=True);(dest/'user').write_text('mine')
            with self.assertRaises(ValueError):tree.commit(str(root),jid,'blocks',[str(f)])
            self.assertEqual('mine',(dest/'user').read_text())
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);jid='c'*32;work=Path(tree.prepare(str(root),jid,'botanicals'))
            f=work/'kit.json';f.write_text('{}');paths=tree.commit(str(root),jid,'botanicals',[str(f)])
            Path(paths[0]).write_text('{"edited":true}')
            with self.assertRaisesRegex(ValueError,'changed'):tree.recover(str(root),jid,'botanicals')

    def test_terminal_cleanup_never_deletes_published_tree(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();q=DurableQueue(d);jid=q.enqueue('blocks',{})
            q.transition(jid,'queued','running');work=Path(tree.prepare(str(root),jid,'blocks'))
            f=work/'result.json';f.write_text('{}');result=tree.commit(str(root),jid,'blocks',[str(f)])
            q.transition(jid,'running','completed');q.close()
            self.assertFalse((root/'.r2-tree-jobs'/jid).exists());self.assertTrue(Path(result[0]).exists())
            self.assertFalse((root/'Blocks'/('Auftrag-'+jid)/'.r2-tree-result.json').exists())

class TreeReceiptInventory(unittest.TestCase):
    def staged(self,root):
        jid='e'*32;work=Path(tree.prepare(str(root),jid,'blocks'))
        source=work/'result.json';source.write_text('{}')
        class Stop(BaseException):pass
        with patch.object(tree,'_rename_noreplace',side_effect=Stop):
            with self.assertRaises(Stop):tree.commit(str(root),jid,'blocks',[str(source)])
        return jid,work
    def test_extra_file_before_restart_never_published_and_retry_is_possible(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);jid,work=self.staged(root);extra=work/'injected.gcode';extra.write_text('untracked')
            with self.assertRaisesRegex(ValueError,'differs from receipt'):tree.recover(d,jid,'blocks')
            self.assertFalse((root/'Blocks'/('Auftrag-'+jid)).exists())
            self.assertEqual('untracked',extra.read_text())
            extra.unlink();paths=tree.recover(d,jid,'blocks');self.assertEqual('{}',Path(paths[0]).read_text())
    def test_private_tree_symlink_after_receipt_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);jid,work=self.staged(root);(work/'other').symlink_to(root,target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'symlink'):tree.recover(d,jid,'blocks')
            self.assertFalse((root/'Blocks'/('Auftrag-'+jid)).exists())
    def test_public_user_additions_remain_untouched_during_replay(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);jid,work=self.staged(root);paths=tree.recover(d,jid,'blocks')
            extra=Path(paths[0]).parent/'personal.txt';extra.write_text('user')
            self.assertEqual(paths,tree.recover(d,jid,'blocks'));self.assertEqual('user',extra.read_text())

    def test_scan_error_is_not_treated_as_complete_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);jid,work=self.staged(root)
            def failed_walk(path, *, topdown, followlinks, onerror):
                onerror(PermissionError('cannot inspect tree'))
                yield  # keep this a generator, like os.walk
            with patch.object(tree.os,'walk',side_effect=failed_walk):
                with self.assertRaisesRegex(PermissionError,'cannot inspect'):
                    tree.recover(d,jid,'blocks')
            self.assertFalse((root/'Blocks'/('Auftrag-'+jid)).exists())
