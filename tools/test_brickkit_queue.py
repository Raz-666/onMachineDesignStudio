"""Actual macros -> acknowledged SQLite snapshots -> restart -> kit worker."""
import ast,copy,os,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class BrickKitQueueTests(unittest.TestCase):
    def rig(self, root):
        r,q=IntakeTests().rig(root)
        r.register('_PACE',lambda c:None,extended=True);r.register('NOTIFY',lambda c:None,extended=True)
        return r,q
    def test_snapshot_index_multi_collision_and_subfolder(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();sub=root/'nested';sub.mkdir()
            src,_=pp.make_shape(shape='SQUARE',size_x=25,size_y=25,height=7,walls=2,base=2,out_dir=str(sub))
            Path(src).rename(sub/'source object.gcode');src=sub/'source object.gcode'
            other=root/'index.gcode';other.write_bytes(src.read_bytes())
            r,q=self.rig(root)
            for cmd in ['GEN_BRICKKIT SRC="nested/source object.gcode" DETAIL=BIG COLORS=2',
                        'GEN_BRICKKIT SRC="nested/source object.gcode" DETAIL=BIG COLORS=2',
                        'GEN_BRICKKIT INDEX=0 DETAIL=BIG COLORS=2']:
                r.cmd(cmd)
            req=[q.pending.get_nowait() for _ in range(3)]
            self.assertEqual(['brickkit']*3,[x[1] for x in req])
            for request in req:intake.persist(*request)
            db=DurableQueue(d)
            raw=db.queued();self.assertEqual('index.gcode',raw[2][2]['source'])
            # A later candidate must not redirect an already accepted INDEX.
            (root/'newer.gcode').write_text('G1 X1 E1\n')
            for jid,kind,snap in raw:
                db.upgrade_intake(jid,'brickkit',pp._intake_payload('brickkit',snap,str(root)))
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                key=str(i);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            allnames=[[Path(p).name for p in rec['outputs']] for rec in records]
            self.assertTrue(allnames[0]);self.assertEqual(len(allnames[0]),len(allnames[1]))
            self.assertTrue(all(a[:-6]+'B.gcode'==b for a,b in zip(allnames[0],allnames[1])),allnames)
            self.assertTrue(all('index-Kit' in n for n in allnames[2]))
            self.assertTrue(all(pp._is_new_gen_path(str(Path(p).relative_to(root))) for rec in records for p in rec['outputs']))
            self.assertEqual(sum(map(len,allnames)),sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertEqual(src.read_bytes(),other.read_bytes());self.assertFalse(list(root.rglob('.r2kit-*')))

    def test_changed_source_and_cancel_refuse_without_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'model.gcode'
            path,_=pp.make_shape(shape='SQUARE',size_x=25,size_y=25,height=5,out_dir=str(root));Path(path).rename(source)
            r,q=self.rig(root);r.cmd('GEN_BRICKKIT SRC=model.gcode')
            intake.persist(*q.pending.get_nowait());db=DurableQueue(d);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('brickkit',snap,str(root))
            source.write_text(source.read_text()+'; modified\n')
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            with self.assertRaisesRegex(ValueError,'changed'):env['_durable_job']('brickkit',payload)()
            def cancel():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_brick_kit(str(source),out_dir=str(root),tick=cancel)
            self.assertEqual([source],list(root.glob('*.gcode')))

    def test_input_changed_before_publication_stays_private(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            p,_=pp.make_shape(shape='SQUARE',size_x=25,size_y=25,height=5,out_dir=str(root));source=Path(p)
            r,q=self.rig(root);r.cmd('GEN_BRICKKIT SRC='+source.name+' DETAIL=BIG')
            intake.persist(*q.pending.get_nowait());db=DurableQueue(d);self.addCleanup(db.close)
            _,_,snap=db.queued()[0];payload=pp._intake_payload('brickkit',snap,str(root))
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            real=pp.make_brick_kit
            def mutate(*a,**kw):
                result=real(*a,**kw);source.write_text(source.read_text()+'; changed\n');return result
            env['make_brick_kit']=mutate
            with self.assertRaisesRegex(ValueError,'changed'):env['_durable_job']('brickkit',payload)()
            self.assertFalse(list((root/'Kit').glob('*.gcode')))
            self.assertFalse(list(root.rglob('.r2kit-*')))

if __name__=='__main__':unittest.main()
