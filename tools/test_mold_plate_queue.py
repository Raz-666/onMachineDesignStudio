"""Mold plans commit individually frozen, cancellable half-plate jobs."""
import ast,copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from r2_preview_data import is_preview
from r270_mold_check import write_shape
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class MoldPlateQueue(unittest.TestCase):
    def test_mold_frozen_split_and_late_failure_retains_first(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();source=Path(write_shape(str(root),'shape.gcode',lambda z:10,n_lay=20))
            values={'mold_file':source.name,'mold_layout':'FLAT','mold_part':'BOTH','mold_plane':'MID'}
            intake.persist(str(root),'mold',values,'a'*32)
            journal=DurableQueue(data);jid,_,snap=journal.queued()[0]
            payload=pp._intake_payload('mold',snap,str(root));journal.upgrade_intake(jid,'mold',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[x]) for x in ('_submit_stencil_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<mold worker>','exec'),env)
            env['_spawn_job']('Mold','parent',env['_durable_job']('mold',payload),replay_id=jid);pid=state['job_ids']['parent']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(pid)['state'],reg.get(pid))
            children=journal.queued();self.assertEqual(2,len(children));source.unlink()
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<mold worker>','exec'),env)
            prior=root/'Molds'/'shape-Mold1.gcode';prior.write_bytes(b'older output')
            ids=[];actual=env['make_mold']
            def fail_second(*args,**kw):
                if kw.get('plate_index')==1:raise ValueError('injected second plate failure')
                return actual(*args,**kw)
            env['make_mold']=fail_second
            for jid,kind,payload in journal.queued():
                env['_spawn_job']('Mold',jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in ids]
            self.assertEqual(['succeeded','failed'],[r['state'] for r in records],records)
            self.assertTrue(Path(records[0]['outputs'][0]).is_file())
            self.assertEqual('shape-Mold1B.gcode',Path(records[0]['outputs'][0]).name)
            self.assertEqual(b'older output',prior.read_bytes())
            self.assertTrue(pp._is_new_gen_path(str(Path(records[0]['outputs'][0]).relative_to(root))))

if __name__=='__main__':unittest.main()

class MoldPublicationRecovery(unittest.TestCase):
    def test_restart_after_output_before_queue_commit_reuses_same_file(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();source=Path(write_shape(str(root),'shape.gcode',lambda z:10,n_lay=20))
            values={'mold_file':source.name,'mold_layout':'FLAT','mold_part':'BOTH','mold_plane':'MID'}
            intake.persist(str(root),'mold',values,'a'*32)
            journal=DurableQueue(data);jid,_,snap=journal.queued()[0]
            payload=pp._intake_payload('mold',snap,str(root));journal.upgrade_intake(jid,'mold',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[x]) for x in ('_submit_stencil_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<mold recovery>','exec'),env)
            env['_spawn_job']('Mold','parent',env['_durable_job']('mold',payload),replay_id=jid)
            with self.assertRaises(StopWorker):env['_job_worker']()
            child,kind,payload=journal.queued()[0]
            env['_spawn_job']('Mold','child',env['_durable_job'](kind,payload),replay_id=child)
            actual=journal.transition
            def lose_commit(jid,source,target,detail=''):
                if jid==child and target=='completed':raise OSError('simulated power loss')
                return actual(jid,source,target,detail)
            with patch.object(journal,'transition',side_effect=lose_commit):
                with self.assertRaises(StopWorker):env['_job_worker']()
            files=list((root/'Molds').glob('*.gcode'))
            mains=[p for p in files if not is_preview(p)]
            previews=[p for p in files if is_preview(p)]
            self.assertEqual(1,len(mains));first=mains[0]
            self.assertEqual([Path(str(first)+'.png.gcode')],previews)
            preview_bytes=previews[0].read_bytes()
            self.assertTrue((root/'.r2-output-jobs'/child/'receipt.json').is_file())
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<mold restart>','exec'),env)
            env['make_mold']=lambda *a,**k: (_ for _ in ()).throw(AssertionError('unexpected rebuild'))
            found=next(x for x in journal.queued() if x[0]==child)
            env['_spawn_job']('Mold','child',env['_durable_job'](found[1],found[2]),replay_id=child);rid=state['job_ids']['child']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            recovered=list((root/'Molds').glob('*.gcode'))
            self.assertEqual({first,previews[0]},set(recovered))
            self.assertEqual(preview_bytes,previews[0].read_bytes())
            self.assertFalse((root/'.r2-output-jobs'/child).exists())
