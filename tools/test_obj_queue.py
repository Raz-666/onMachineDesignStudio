"""OBJ requests own their G-code and never offer an OBJ as a print."""
import ast,copy,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class ObjQueueTests(unittest.TestCase):
    def test_two_requests_after_original_deleted_and_collision(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'part-S110.gcode'
            src.write_text('G90\nM83\nG0 X0 Y0 Z0.2\n;TYPE:External perimeter\nG1 X20 Y0 E0.8315\n')
            r,q=IntakeTests().rig(root);r.p['save_variables']['variables']['preview_file']=src.name
            r.p['gcode_macro _STATE']['mode']='waiting'
            r.cmd('OBJ_EXPORT');r.cmd('OBJ_EXPORT')
            requests=[q.pending.get_nowait(),q.pending.get_nowait()]
            for req in requests:intake.persist(*req)
            src.unlink();db=DurableQueue(data)
            for jid,_,snapshot in db.queued():db.upgrade_intake(jid,'obj',pp._intake_payload('obj',snapshot,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('OBJ',str(i),env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][str(i)])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            self.assertEqual(['part-Obj-S110.obj.gcode','part-ObjB-S110.obj.gcode'],[Path(x['outputs'][0]).name for x in records])
            from r2_preview_data import is_preview
            for record in records:
                obj=Path(record['outputs'][0]);image=Path(str(obj)+'.png.gcode')
                self.assertTrue(image.is_file(),image);self.assertTrue(is_preview(image))
                self.assertEqual(1,len(record['outputs']))
            self.assertFalse(any('_SELECT_FILE FILE=' in m for m in msg))
            self.assertFalse(list(root.rglob('.r2obj-*')))

if __name__=='__main__':unittest.main()
