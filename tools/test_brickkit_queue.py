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
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_kit_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                key=str(i);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            self.assertTrue(all(Path(rec['outputs'][0]).suffix=='.json' for rec in records))
            children=db.queued();self.assertEqual(6,len(children))
            self.assertEqual([0,1]*3,[p['plate_index'] for _,_,p in children])
            src.unlink();other.unlink()
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_kit_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                key='child'+str(i);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            names=[Path(rec['outputs'][0]).name for rec in records]
            self.assertEqual(['source-object-Kit1.gcode','source-object-Kit2.gcode',
                              'source-object-Kit1B.gcode','source-object-Kit2B.gcode',
                              'index-Kit1.gcode','index-Kit2.gcode'],names)
            self.assertEqual(6,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertFalse(list(root.rglob('.r2kit-*')))

    def test_changed_original_still_runs_and_cancel_stops(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'model.gcode'
            path,_=pp.make_shape(shape='SQUARE',size_x=25,size_y=25,height=5,out_dir=str(root));Path(path).rename(source)
            r,q=self.rig(root);r.cmd('GEN_BRICKKIT SRC=model.gcode')
            intake.persist(*q.pending.get_nowait());db=DurableQueue(d);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('brickkit',snap,str(root));payload['plate_index']=0
            source.write_text(source.read_text()+'; modified\n')
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_kit_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            outputs=env['_durable_job']('brickkit',payload)()
            self.assertTrue(outputs)
            def cancel():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_brick_kit(str(source),out_dir=str(root),tick=cancel)
            self.assertEqual([source],list(root.glob('*.gcode')))

    def test_input_changed_before_publication_uses_private_copy(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            p,_=pp.make_shape(shape='SQUARE',size_x=25,size_y=25,height=5,out_dir=str(root));source=Path(p)
            r,q=self.rig(root);r.cmd('GEN_BRICKKIT SRC='+source.name+' DETAIL=BIG')
            intake.persist(*q.pending.get_nowait());db=DurableQueue(d);self.addCleanup(db.close)
            _,_,snap=db.queued()[0];payload=pp._intake_payload('brickkit',snap,str(root));payload['plate_index']=0
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_kit_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            real=pp.make_brick_kit
            def mutate(*a,**kw):
                result=real(*a,**kw);source.write_text(source.read_text()+'; changed\n');return result
            env['make_brick_kit']=mutate
            outputs=env['_durable_job']('brickkit',payload)()
            self.assertTrue(outputs)
            self.assertTrue(all(Path(p).is_file() for p in outputs))
            self.assertFalse(list(root.rglob('.r2kit-*')))

if __name__=='__main__':unittest.main()
