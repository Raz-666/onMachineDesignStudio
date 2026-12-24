"""The print tuning and the underlying source are fixed at acceptance."""
import ast,copy,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class OptimizedQueueTests(unittest.TestCase):
    def test_invalid_source_does_not_claim_submission_or_play_start_sound(self):
        for bad in ('', '../outside.gcode', 'bad;name.gcode', 'bad"name.gcode'):
            with self.subTest(source=bad), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir()
                r,q=IntakeTests().rig(root);sounds=[]
                r.g.gcode_handlers['_SOUND_LIB']=lambda gcmd:sounds.append(gcmd.get('NAME'))
                r.p['save_variables']['variables'].update(opt_file=bad,opt_snap={'flow':80})
                r.cmd('_OPT_QUEUE_JOB')
                self.assertTrue(q.pending.empty())
                self.assertEqual([],sounds)
                messages=[args.get('MSG','') for name,args in r.events if name=='RESPOND']
                self.assertEqual(['[opt] invalid source - request not saved'],messages)

    def test_source_and_tuning_are_owned_by_each_job(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'part.gcode'
            src.write_text('_FILE_INFO FLOW_RATIO=1\nG90\nM83\nG0 X0 Y0 Z.2 F5000\nG1 X10 Y0 E.5 F1000\nG1 X20 Y10 E.5 F1000\nPRINT_END\n')
            r,q=IntakeTests().rig(root);r.g.gcode_handlers['_SOUND_LIB']=lambda gcmd: None;sv=r.p['save_variables']['variables']
            sv.update(opt_file=src.name,opt_snap={'flow_on':True,'flow':80})
            r.cmd('_OPT_QUEUE_JOB');sv['opt_snap']={'flow_on':True,'flow':120};r.cmd('_OPT_QUEUE_JOB')
            requests=[q.pending.get_nowait(),q.pending.get_nowait()]
            for req in requests:intake.persist(*req)
            src.write_text('G1 X999\n');db=DurableQueue(data)
            for jid,_,snapshot in db.queued():db.upgrade_intake(jid,'optimized',pp._intake_payload('optimized',snapshot,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('OPT',str(i),env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][str(i)])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            files=[Path(x['outputs'][0]) for x in records]
            self.assertEqual(['part-Opt.gcode','part-OptB.gcode'],[p.name for p in files])
            self.assertIn('FLOW_RATIO=0.8',files[0].read_text());self.assertIn('FLOW_RATIO=1.2',files[1].read_text())
            self.assertTrue(all('X10' in p.read_text() and 'X999' not in p.read_text() for p in files))

if __name__=='__main__':unittest.main()
