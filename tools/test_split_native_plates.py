"""Colour plates are committed as a unit and cancel independently."""
import ast,copy,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_queue_intake as intake
import r2_postproc as pp
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class NativePlateTests(unittest.TestCase):
    def test_atomic_capacity_and_independent_cancel(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            values={'brick_jobs':'AX4:1|B2x2:1|P2x2:1','brick_colors':3,'brick_mode':'BY_LAYER'}
            with patch.object(intake,'MAX_PENDING',2):
                with self.assertRaisesRegex(ValueError,'queue full'):intake.persist(str(root),'bricks',values,'a'*32)
            with sqlite3.connect(str(Path(d)/'.r2-generator-queue.sqlite3')) as db:self.assertEqual(0,db.execute('SELECT count(*) FROM jobs').fetchone()[0])
            intake.persist(str(root),'bricks',values,'a'*32)
            q=DurableQueue(d);raw=q.queued();self.assertEqual(3,len(raw))
            for jid,_,snap in raw:q.upgrade_intake(jid,'bricks',pp._intake_payload('bricks',snap,str(root)))
            q.transition(raw[1][0],'queued','cancelled');q.close();q=DurableQueue(d);self.addCleanup(q.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=q,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for jid,kind,payload in q.queued():
                env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(rec['state']=='succeeded' for rec in records),records)
            self.assertEqual(['AX41More-Bricks1.gcode','AX41More-Bricks3.gcode'],[Path(rec['outputs'][0]).name for rec in records])

    def test_figure_color_count_and_no_split_for_single(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            intake.persist(str(root),'figures',{'figures_mode':'PARTS','figures_colormode':'BY_LAYER','figures_colors':4},'b'*32)
            intake.persist(str(root),'figures',{'figures_mode':'SINGLE','figures_colors':4},'c'*32)
            q=DurableQueue(d);self.addCleanup(q.close)
            rows=q.queued();self.assertEqual(5,len(rows));self.assertEqual([0,1,2,3],[row[2]['values']['r2_plate_index'] for row in rows[:4]])

if __name__=='__main__':unittest.main()
