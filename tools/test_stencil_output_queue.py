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
