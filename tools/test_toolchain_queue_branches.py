"""Branch jobs own frozen inputs and publish independently after restart."""
import ast, copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
import toolchain_steps
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class BranchQueueTests(unittest.TestCase):
    def test_restart_and_late_failure_keeps_first_output(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0|twist:deg=15')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            env['_spawn_job']('Toolchain','plan',env['_durable_job']('toolchain',payload),replay_id=jid);parent=state['job_ids']['plan']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(parent)['state'],reg.get(parent))
            self.assertTrue(any('no print file ready' in m for m in msg))
            self.assertFalse(any('Generator output ready in file list' in m for m in msg))
            children=db.queued();self.assertEqual(2,len(children));self.assertEqual(['1','2'],[p['chain_branch'] for _,_,p in children])
            copies=[Path(intake.resolve_snapshot(str(root),p['source_copy'])) for _,_,p in children]
            self.assertTrue(all(p.is_file() for p in copies));Path(src).unlink()
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            ids=[]
            for jid,kind,p in db.queued():
                env['_spawn_job']('Toolchain '+p['chain_branch'],jid,env['_durable_job'](kind,p),replay_id=jid);ids.append(state['job_ids'][jid])
            real=toolchain_steps.plan_step_runner;calls=[]
            def factory(*args,**kwargs):
                runner=real(*args,**kwargs)
                def invoke(*args):
                    if args[0]['tool']=='twist':
                        calls.append(1)
                        if len(calls)==2:raise RuntimeError('later failure')
                    return runner(*args)
                return invoke
            with patch.object(toolchain_steps,'plan_step_runner',side_effect=factory):
                with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in ids]
            self.assertEqual(['succeeded','failed'],[r['state'] for r in records],records)
            self.assertTrue(Path(records[0]['outputs'][0]).is_file())
            self.assertEqual(1,sum('_SELECT_FILE FILE=' in m for m in msg))
            self.assertFalse(any(p.exists() for p in copies));self.assertFalse(list(root.rglob('.r2chain-*')))

    def test_two_split_steps_make_four_independent_final_jobs(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0|cake:zoff=0.6,part=BOTH,reorient=0')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);done=[]
            for generation in range(3):
                items=db.queued();self.assertEqual([1,2,4][generation],len(items))
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
                ids=[]
                for jid,kind,p in items:
                    env['_spawn_job']('Toolchain',jid,env['_durable_job'](kind,p),replay_id=jid);ids.append(state['job_ids'][jid])
                with self.assertRaises(StopWorker):env['_job_worker']()
                done=[reg.get(i) for i in ids]
                self.assertTrue(all(r['state']=='succeeded' for r in done),done)
            self.assertEqual(4,len({r['outputs'][0] for r in done}));self.assertEqual([],db.queued())
            self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in done))

    def test_cancel_one_half_before_generation(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];p=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',p)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            env['_spawn_job']('Toolchain','plan',env['_durable_job']('toolchain',p),replay_id=jid)
            with self.assertRaises(StopWorker):env['_job_worker']()
            jobs=db.queued();self.assertEqual(2,len(jobs))
            self.assertEqual(['UPPER','LOWER'],[row[2]['preset']['steps'][0]['params']['part'] for row in jobs])
            self.assertFalse(list((root/'Toolchain').glob('*.gcode')))
            deleted=Path(intake.resolve_snapshot(str(root),jobs[1][2]['source_copy']))
            db.transition(jobs[1][0],'queued','cancelled');self.assertFalse(deleted.exists())
            self.assertEqual(1,len(db.queued()))
