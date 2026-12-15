"""Real Klipper macros, queued snapshots, restart, multi-plate workers."""
import ast, copy, tempfile, unittest
from pathlib import Path
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class BricksQueueTests(unittest.TestCase):
    def test_real_queue_multi_plate_collision_snapshot(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();r,q=IntakeTests().rig(root)
            r.register('_PACE',lambda c:None,extended=True);r.register('NOTIFY',lambda c:None,extended=True)
            r.p['save_variables']['variables']['bricks_layer_h']=.24
            commands=['GEN_BRICKS CODES="AX4:1|B2x2:1" COLORS=2 BRIM=0',
                      'GEN_BRICKS CODES="AX4:1|B2x2:1" COLORS=2 BRIM=0',
                      'GEN_FIGURES COUNT=1 SCALE=100 MODE=PARTS COLORS=2 BRIM=0',
                      'GEN_FIGURES COUNT=1 SCALE=100 MODE=SINGLE COLORS=1 BRIM=0',
                      'GEN_BRICKS CODES="AX4:1|B2x2:1" MODE=BY_OBJECT COLORS=2 BRIM=0',
                      'GEN_FIGURES COUNT=1 SCALE=100 MODE=PARTS COLORMODE=BY_OBJECT COLORS=2 BRIM=0']
            for cmd in commands:r.cmd(cmd)
            reqs=[q.pending.get_nowait() for _ in commands]
            self.assertEqual(['bricks','bricks','figures','figures','bricks','figures'],[x[1] for x in reqs])
            self.assertEqual(.24,reqs[2][2]['bricks_layer_h'])
            self.assertEqual(0,reqs[0][2]['brick_brim']);self.assertEqual('AX4:1|B2x2:1',reqs[0][2]['brick_jobs'])
            for req in reqs:intake.persist(*req)
            db=DurableQueue(data)
            for jid,raw,snap in db.queued():
                kind=raw.split(':')[1];db.upgrade_intake(jid,kind,pp._intake_payload(kind,snap,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for index,(jid,kind,payload) in enumerate(db.queued()):
                key=str(index);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(x) for x in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            names=[[Path(p).name for p in rec['outputs']] for rec in records]
            self.assertEqual([['AX41More-Bricks1.gcode'],['AX41More-Bricks2.gcode'],
                              ['AX41More-Bricks1B.gcode'],['AX41More-Bricks2B.gcode'],
                              ['Figure100-Figures1.gcode'],['Figure100-Figures2.gcode'],
                              ['Figure100-Figures.gcode'],['AX41More-Bricks.gcode'],['Figure100-FiguresB.gcode']],names)
            self.assertTrue(all('M600' in Path(rec['outputs'][0]).read_text() for rec in records[-2:]))
            self.assertTrue(all(pp._is_new_gen_path(str(Path(p).relative_to(root))) for rec in records for p in rec['outputs']))
            self.assertEqual(9,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertFalse(list(root.rglob('.r2parts-*')))

    def test_bad_parts_and_cancel(self):
        snap={'values':{'brick_jobs':'BOGUS:1'},'source':'','revision':[]}
        with self.assertRaises(ValueError):pp._intake_payload('bricks',snap,'.')
        with tempfile.TemporaryDirectory() as d:
            def stop():raise pp._JobCancelled('SKIP')
            for fn,kw in [(pp.make_bricks,dict(jobs=[('B2x2',1)])),(pp.make_figures,dict(count=1))]:
                with self.subTest(fn=fn.__name__),self.assertRaises(pp._JobCancelled):fn(out_dir=d,tick=stop,**kw)
            self.assertFalse(list(Path(d).glob('*.gcode')))

if __name__=='__main__':unittest.main()
