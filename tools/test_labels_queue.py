"""Labels: actual macro to persistent queue, restart and actual worker."""
import ast, copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class LabelsQueueTests(unittest.TestCase):
    def test_macro_snapshots_restart_and_worker(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            r,q=IntakeTests().rig(root);r.register('NOTIFY',lambda c:None,extended=True)
            sv=r.p['save_variables']['variables']
            sv.update(label_texts='Alpha',label_w=50,label_h=25,label_color2=False,label_brim=False)
            r.cmd('LABEL_GENERATE');sv.update(label_texts='Beta',label_w=70)
            r.cmd('LABEL_GENERATE');sv.update(label_texts='Alpha',label_w=50)
            r.cmd('LABEL_GENERATE');requests=[q.pending.get_nowait() for _ in range(3)]
            self.assertEqual(['Alpha','Beta','Alpha'],[req[2]['label_texts'] for req in requests])
            for req in requests:intake.persist(*req)
            db=DurableQueue(data)
            for jid,_,snap in db.queued():db.upgrade_intake(jid,'labels',pp._intake_payload('labels',snap,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_label_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for n,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('Labels',str(n),env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][str(n)])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[registry.get(jid) for jid in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            self.assertEqual(['Alpha-Labels.gcode','Beta-Labels.gcode','Alpha-LabelsB.gcode'],[Path(x['outputs'][0]).name for x in records])
            self.assertEqual(3,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertFalse(list(root.rglob('.r2labels-*')))

    def test_stamp_separate_handle_and_publication_failure(self):
        import os
        for fail in (False, True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir()
                r,q=IntakeTests().rig(root);r.register('NOTIFY',lambda c:None,extended=True)
                r.p['save_variables']['variables'].update(label_texts='Stamp',label_stamp=True,label_handle=2,label_color2=False)
                r.cmd('LABEL_GENERATE');intake.persist(*q.pending.get_nowait())
                db=DurableQueue(data);self.addCleanup(db.close)
                jid,_,snap=db.queued()[0];payload=pp._intake_payload('labels',snap,str(root));db.upgrade_intake(jid,'labels',payload)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_label_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
                env['_spawn_job']('Labels','one',env['_durable_job']('labels',payload),replay_id=jid);rid=state['job_ids']['one']
                with self.assertRaises(StopWorker):env['_job_worker']()
                record=reg.get(rid);self.assertEqual('succeeded',record['state'],record)
                children=db.queued();self.assertEqual(2,len(children))
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_label_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
                ids=[]
                for jid,kind,child in children:
                    env['_spawn_job']('Labels',jid,env['_durable_job'](kind,child),replay_id=jid);ids.append(state['job_ids'][jid])
                real=os.link
                def link(src,dst,*a,**kw):
                    if fail and str(dst).endswith('-Handle.gcode'):raise OSError('injected link failure')
                    return real(src,dst,*a,**kw)
                with patch('r2_output_group.os.link',side_effect=link):
                    with self.assertRaises(StopWorker):env['_job_worker']()
                records=[reg.get(x) for x in ids]
                self.assertEqual('succeeded',records[0]['state'],records)
                self.assertEqual('retrying' if fail else 'succeeded',records[1]['state'],records)
                self.assertTrue(Path(records[0]['outputs'][0]).is_file())
                if not fail:self.assertEqual('Stamp-Handle.gcode',Path(records[1]['outputs'][0]).name)

    def test_split_plates_and_cooperative_cancel(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir(); r,q=IntakeTests().rig(root)
            r.register('NOTIFY',lambda c:None,extended=True)
            r.p['save_variables']['variables'].update(label_texts='A|B|C|D|E',label_w=100,label_h=100,label_color2=False,label_brim=False)
            r.cmd('LABEL_GENERATE');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('labels',snap,str(root));db.upgrade_intake(jid,'labels',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_label_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('Labels','plates',env['_durable_job']('labels',payload),replay_id=jid);rid=state['job_ids']['plates']
            with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(rid);self.assertEqual('succeeded',record['state'],record)
            children=db.queued();self.assertGreater(len(children),1)
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_label_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for jid,kind,child in db.queued():
                env['_spawn_job']('Labels',jid,env['_durable_job'](kind,child),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            self.assertEqual(len(records),sum('_SELECT_FILE' in m for m in msg))
            def stop():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_labels(['A'],out_dir=str(root),tick=stop)

    def test_bad_stamp_request_fails_before_execution(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'exactly one'):
                pp._intake_payload('labels',{'values':{'label_texts':'One|Two','label_stamp':True}},d)

if __name__ == '__main__':unittest.main()
