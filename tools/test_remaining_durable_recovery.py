"""Real worker replays for transforms and directory-producing generators."""
import ast,copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
from test_queue_intake import IntakeTests

class RemainingRecovery(unittest.TestCase):
    def rig(self,root,db):
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        node=copy.deepcopy(FUNCTIONS['_durable_job'])
        exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<remaining recovery>','exec'),env)
        return state,reg,msg,env

    def interrupted_then_resume(self,root,db,jid,kind,payload,block):
        state,reg,msg,env=self.rig(root,db)
        env['_spawn_job'](kind,'job',env['_durable_job'](kind,payload),replay_id=jid)
        actual=db.transition
        def fail(j,s,t,detail=''):
            if j==jid and t=='completed':raise OSError('simulated power cut')
            return actual(j,s,t,detail)
        with patch.object(db,'transition',side_effect=fail):
            with self.assertRaises(StopWorker):env['_job_worker']()
        outputs=[p for p in root.rglob('*') if p.is_file() and not any(x.startswith('.') for x in p.relative_to(root).parts)]
        self.assertTrue(outputs)
        db.close();db=DurableQueue(str(root.parent));self.addCleanup(db.close)
        state,reg,msg,env=self.rig(root,db);block(env)
        jid,kind,payload=next(x for x in db.queued() if x[0]==jid)
        env['_spawn_job'](kind,'job',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['job']
        with self.assertRaises(StopWorker):env['_job_worker']()
        self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
        now=[p for p in root.rglob('*') if p.is_file() and not any(x.startswith('.') for x in p.relative_to(root).parts)]
        self.assertEqual(sorted(outputs),sorted(now))
        self.assertFalse((root/'.r2-output-jobs'/jid).exists())
        self.assertFalse((root/'.r2-tree-jobs'/jid).exists())

    def test_scale_reuses_published_file_after_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            payload={'source':Path(src).name,'revision':list(pp._preview_key('',src)),'args':{'sx':1.1,'sy':1.1}}
            db=DurableQueue(data);jid=db.enqueue('scale',payload)
            self.interrupted_then_resume(root,db,jid,'scale',payload,
                lambda env:env.update(apply_scale=lambda *a,**k:(_ for _ in ()).throw(AssertionError('unexpected rebuild'))))

    def test_blocks_reuses_published_tree_after_restart(self):
        from test_release46_tools import fixture
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src=root/'part.gcode';fixture(src)
            cfg=Path(data)/'config';cfg.mkdir();(cfg/'printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables']['preview_file']=src.name
            rig.cmd('GEN_BLOCKS X=3 Y=3 Z=3');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);jid,_,snap=db.queued()[0];payload=pp._intake_payload('blocks',snap,str(root));db.upgrade_intake(jid,'blocks',payload)
            self.interrupted_then_resume(root,db,jid,'blocks',payload,lambda env:None)

    def test_botanical_kit_reuses_published_tree_after_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();rig,q=IntakeTests().rig(root)
            rig.cmd('GEN_BOTANICALS MODE=NATIVE PLANT=rose QTY=1');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);jid,_,snap=db.queued()[0];payload=pp._intake_payload('botanicals',snap,str(root));db.upgrade_intake(jid,'botanicals',payload)
            self.interrupted_then_resume(root,db,jid,'botanicals',payload,lambda env:None)
