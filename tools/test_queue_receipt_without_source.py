"""Completed queue output must replay without requiring obsolete inputs."""
import ast
import copy
import tempfile
import unittest
from pathlib import Path

from r2_durable_queue import DurableQueue
import r2_durable_output as out
import r2_durable_tree as tree
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


class ReceiptWithoutSource(unittest.TestCase):
    def rig(self, root, db):
        state, registry, messages, env = QueueLifecycle().make_queue(root)
        state.update(durable_journal=db, durable_jobs={}, durable_ready=True)
        node = copy.deepcopy(FUNCTIONS['_durable_job'])
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])),
                     '<durable replay>', 'exec'), env)
        return state, registry, messages, env

    def run_job(self, root, db, jid, kind, payload):
        state, reg, messages, env = self.rig(root, db)
        env['_spawn_job'](kind, 'job', env['_durable_job'](kind, payload), replay_id=jid)
        rid = state['job_ids']['job']
        with self.assertRaises(StopWorker): env['_job_worker']()
        return reg.get(rid), messages

    def test_completed_outputs_recover_without_source_or_map(self):
        for kind in ('scale', 'twist', 'mirror', 'texture', 'mold', 'toolchain', 'obj', 'filefix'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();stage=Path(d)/'stage';stage.write_text('completed output')
                content = 'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n' if kind=='obj' else 'completed output'
                stage.write_text(content)
                target=root/('finished.obj.gcode' if kind=='obj' else 'finished.gcode')
                payload={'source':'removed.gcode','source_copy':'nonexistent', 'revision':[1,2,3],
                         'map_revision':[1,2,3], 'args':{'map_file':'missing.png'}}
                db=DurableQueue(d);self.addCleanup(db.close);jid=db.enqueue(kind,payload)
                out.publish(str(root),jid,[(str(stage),str(target))]);stage.unlink()
                result,messages=self.run_job(root,db,jid,kind,payload)
                self.assertEqual('succeeded',result['state'],result)
                self.assertEqual(content,target.read_text())
                self.assertEqual([target.name],[p.name for p in root.iterdir() if p.is_file()])
                self.assertTrue(any('wiedergefunden' in x for x in messages))

    def test_blocks_tree_replays_without_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            payload={'source':'gone.gcode','source_copy':'nonexistent','revision':[1,2,3]}
            jid=db.enqueue('blocks',payload);work=Path(tree.prepare(str(root),jid,'blocks'))
            f=work/'model.json';f.write_text('{}');paths=tree.commit(str(root),jid,'blocks',[str(f)])
            result,_=self.run_job(root,db,jid,'blocks',payload)
            self.assertEqual('succeeded',result['state'],result)
            self.assertEqual('{}',Path(paths[0]).read_text())

    def test_missing_input_still_fails_when_there_is_no_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();db=DurableQueue(d);self.addCleanup(db.close)
            payload={'source':'gone.gcode','source_copy':'nonexistent','revision':[1,2,3]}
            jid=db.enqueue('scale',payload);result,_=self.run_job(root,db,jid,'scale',payload)
            self.assertNotEqual('succeeded',result['state'])
            self.assertFalse(list(root.glob('*.gcode')))

    def test_tampered_receipt_is_not_bypassed_when_source_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();stage=Path(d)/'staged';stage.write_text('good')
            payload={'source':'gone.gcode','source_copy':'nonexistent','revision':[1,2,3]}
            db=DurableQueue(d);self.addCleanup(db.close);jid=db.enqueue('scale',payload)
            target=root/'finished.gcode';out.publish(str(root),jid,[(str(stage),str(target))])
            target.write_text('modified')
            result,_=self.run_job(root,db,jid,'scale',payload)
            self.assertNotEqual('succeeded',result['state']);self.assertEqual('modified',target.read_text())

    def test_practical_plate_recovery_still_reports_progress(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();stage=Path(d)/'staged';stage.write_text('G90\n')
            batch='a'*32
            folder=root/'BricksPractical'/('Batch-'+batch);folder.mkdir(parents=True)
            db=DurableQueue(d);self.addCleanup(db.close)
            payload={'source':'gone.stl','source_copy':'nonexistent','revision':[1,2,3],
                     'number':1,'total':1,'batch':batch,'instances':[{'id':'3001'}]}
            jid='b'*32;payload['job_id']=jid;db.enqueue_plate_batch([(jid,payload)])
            target=folder/'Plate-1-Color-1.gcode';out.publish(str(root),jid,[(str(stage),str(target))])
            with patch('r2_queue_intake.mark_catalog_plate',return_value=(1,1)) as progress:
                result,messages=self.run_job(root,db,jid,'bricksplate',payload)
            self.assertEqual('succeeded',result['state'],result)
            progress.assert_called_once()
            self.assertTrue(any('CATALOG_PROGRESS' in x for x in messages))
            self.assertTrue(target.is_file())

    def test_old_strict_plate_hash_recovers_without_source(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();folder=root/'Bricks'/'OriginalGcode-V1';folder.mkdir(parents=True)
            target=folder/'V1_Bricks_C4_P1.gcode';target.write_text('G90\n')
            payload={'source':'gone.gcode','source_copy':'nonexistent','revision':[1,2,3],
                     'folder':folder.name,'plate_name':target.name,
                     'sha256':hashlib.sha256(target.read_bytes()).hexdigest()}
            db=DurableQueue(d);self.addCleanup(db.close);jid='c'*32
            db.enqueue_plate_batch([(jid,payload)],kind='strictplate')
            result,_=self.run_job(root,db,jid,'strictplate',payload)
            self.assertEqual('succeeded',result['state'],result)
            self.assertEqual('G90\n',target.read_text())

    def test_changed_old_strict_plate_never_accepts_or_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();folder=root/'Bricks'/'OriginalGcode-V1';folder.mkdir(parents=True)
            target=folder/'V1_Bricks_C4_P1.gcode';target.write_text('G90\n')
            payload={'source':'gone.gcode','source_copy':'nonexistent','revision':[1,2,3],
                     'folder':folder.name,'plate_name':target.name,'sha256':'0'*64}
            db=DurableQueue(d);self.addCleanup(db.close);jid='c'*32
            db.enqueue_plate_batch([(jid,payload)],kind='strictplate')
            result,_=self.run_job(root,db,jid,'strictplate',payload)
            self.assertNotEqual('succeeded',result['state']);self.assertEqual('G90\n',target.read_text())
