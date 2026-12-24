"""Stencil plate publication keeps input names and does not expose temporary files."""
import ast,copy,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageDraw
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class StencilOutput(unittest.TestCase):
    def test_stencil_uses_clean_final_name(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();image=Image.new('L',(32,32),255)
            ImageDraw.Draw(image).rectangle((8,8,24,24),fill=0);image.save(root/'bild_test.png')
            intake.persist(str(root),'stencil',{'stencil_file':'bild_test.png','stencil_steps':1,'stencil_size':30},'a'*32)
            db=DurableQueue(d);self.addCleanup(db.close);jid,_,snapshot=db.queued()[0]
            payload=pp._intake_payload('stencil',snapshot,str(root));db.upgrade_intake(jid,'stencil',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[x]) for x in ('_submit_stencil_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<stencil worker>','exec'),env)
            env['_spawn_job']('Stencil','item',env['_durable_job']('stencil',payload),replay_id=jid);ident=state['job_ids']['item']
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(ident);self.assertEqual('succeeded',result['state'],result)
            self.assertEqual('bild-test-Stencil.gcode',Path(result['outputs'][0]).name)
            self.assertTrue(Path(result['outputs'][0]).is_file())

    def test_failed_bridge_plate_does_not_block_other_saved_plate_after_restart(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();image=Image.new('L',(64,64),255)
            draw=ImageDraw.Draw(image);draw.rectangle((6,6,40,54),fill=125);draw.ellipse((26,20,56,50),fill=0)
            image.save(root/'bild.png')
            intake.persist(str(root),'stencil',{'stencil_file':'bild.png','stencil_steps':2,'stencil_size':40},'b'*32)
            db=DurableQueue(d);self.addCleanup(db.close);jid,_,snapshot=db.queued()[0]
            payload=pp._intake_payload('stencil',snapshot,str(root));db.upgrade_intake(jid,'stencil',payload)
            nodes=[copy.deepcopy(FUNCTIONS[x]) for x in ('_submit_stencil_plates','_durable_job')]
            def environment(db):
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<stencil independence>','exec'),env)
                return state,reg,env
            state,reg,env=environment(db)
            env['_spawn_job']('Stencil','parent',env['_durable_job']('stencil',payload),replay_id=jid)
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual(2,len(db.queued()));(root/'bild.png').unlink();db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,env=environment(db);ids=[]
            for jid,kind,item in db.queued():
                env['_spawn_job']('Stencil',jid,env['_durable_job'](kind,item),replay_id=jid);ids.append(state['job_ids'][jid])
            real=pp._stencil_bridges267;counter=[0]
            def once(*args,**kwargs):
                counter[0]+=1
                return (0,False) if counter[0]==1 else real(*args,**kwargs)
            with patch.object(pp,'_stencil_bridges267',side_effect=once):
                with self.assertRaises(StopWorker):env['_job_worker']()
            done=[reg.get(i) for i in ids]
            self.assertEqual(['failed','succeeded'],[x['state'] for x in done],done)
            self.assertTrue(Path(done[1]['outputs'][0]).is_file())
            self.assertFalse(list(root.rglob('.r2stencil-*')))
