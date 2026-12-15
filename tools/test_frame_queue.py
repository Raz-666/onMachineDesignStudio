"""End-to-end frame queue and staged multi-plate publication tests."""
import ast
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class FrameQueueTests(unittest.TestCase):
    def test_macro_restart_multi_collision_and_injected_failure(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            rig,q=IntakeTests().rig(root)
            rig.register('_PACE',lambda c:None,extended=True);rig.register('NOTIFY',lambda c:None,extended=True)
            for _ in range(2):rig.cmd('GEN_FRAME W=180 H=180 DEPTH=3 BORDER=6 IRONING=0')
            reqs=[q.pending.get_nowait() for _ in range(2)]
            rig.cmd('GEN_FRAME W=50 H=60 DEPTH=3 BORDER=6 IRONING=0')
            reqs.append(q.pending.get_nowait())
            self.assertEqual(180,reqs[0][2]['frame_w']);self.assertEqual(50,reqs[2][2]['frame_w'])
            for req in reqs:intake.persist(*req)
            db=DurableQueue(data)
            for jid,_,snap in db.queued():db.upgrade_intake(jid,'frame',pp._intake_payload('frame',snap,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_frame_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])), '<worker>','exec'),env)
            ids=[]
            for index,(jid,kind,payload) in enumerate(db.queued()):
                key=str(index);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            results=[registry.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in results),results)
            self.assertEqual('.json',Path(results[0]['outputs'][0]).suffix)
            self.assertEqual('.json',Path(results[1]['outputs'][0]).suffix)
            self.assertEqual('Rect50x60-Frame.gcode',Path(results[2]['outputs'][0]).name)
            children=db.queued();self.assertEqual(4,len(children))
            db.transition(children[1][0],'queued','cancelled')
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_frame_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for jid,kind,payload in db.queued():
                env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            results=[registry.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in results),results)
            self.assertEqual(['Rect180x180-Frame1.gcode','Rect180x180-Frame1B.gcode','Rect180x180-Frame2.gcode'],[Path(x['outputs'][0]).name for x in results])
            self.assertEqual(3,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertFalse(list(root.rglob('.r2parts-*')))

    def test_cancel_and_invalid_frame(self):
        with tempfile.TemporaryDirectory() as d:
            def stop():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_frame(width=50,height=60,out_dir=d,tick=stop)
            with self.assertRaises(ValueError):pp.make_frame(preset='UNKNOWN',out_dir=d)
            self.assertFalse(list(Path(d).glob('*.gcode')))

if __name__=='__main__':unittest.main()
