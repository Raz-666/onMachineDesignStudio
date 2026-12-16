"""Real macros, independent SQLite snapshots, restart and queue worker."""
import ast
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class SourcefreeQueueTests(unittest.TestCase):
    def test_all_five_macro_families_survive_restart_and_collisions(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            r,i=IntakeTests().rig(root);r.register('_PACE',lambda c:None,extended=True)
            r.register('NOTIFY',lambda c:None,extended=True)
            commands=['GEN_SHAPE HEIGHT=3 WALLS=1 BASE=3',
                      'GEN_SHAPE HEIGHT=3 WALLS=1 BASE=3',
                      'GEN_SEAL OD=60 ID=22 HEIGHT=1.2',
                      'GEN_CABLE_TIES COUNT=1 LENGTH=70 WIDTH=5 LAYERS=3',
                      'GEN_ANGLES COUNT=1 LEG_A=30 LEG_B=30 WIDTH=15 LAYERS=4',
                      'MOLD_BLANK_CREATE SHAPE=MEDALLION DIA=30 THICK=6 POCKET_T=0 PART=TOP']
            for cmd in commands:r.cmd(cmd)
            requests=[i.pending.get_nowait() for _ in commands]
            self.assertEqual(['shape','shape','seal','ties','angles','moldblank'],[x[1] for x in requests])
            self.assertEqual(60,requests[2][2]['seal_od']);self.assertEqual(22,requests[2][2]['seal_id'])
            for req in requests:intake.persist(*req)
            journal=DurableQueue(data)
            for jid, raw, snapshot in journal.queued():
                kind=raw.split(':',1)[1];journal.upgrade_intake(jid,kind,pp._intake_payload(kind,snapshot,str(root)))
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                         '<actual worker>','exec'),env)
            ids=[]
            for n,(jid,kind,payload) in enumerate(journal.queued()):
                key='test'+str(n);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid)
                ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[registry.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            paths=[Path(r['outputs'][0]) for r in records]
            self.assertEqual(['Cylinder40x40x3Vase-Shape.gcode','Cylinder40x40x3Vase-ShapeB.gcode','Flat60x22-Seal.gcode',
                              'Classic70x5-Ties.gcode','Angle90deg30x30-Angle.gcode','Medallion-Mold.gcode'],[p.name for p in paths])
            self.assertTrue(all(pp._is_new_gen_path(str(p.relative_to(root))) for p in paths))
            self.assertEqual(6,sum('_SELECT_FILE FILE=' in m for m in messages))
            self.assertFalse(list(root.rglob('.r2parts-*')))
            self.assertFalse(list(root.rglob('*Medaillon*.gcode')))

    def test_blank_both_publishes_two_files_and_rolls_back_link_failure(self):
        import os
        for fail in (False,True):
            with self.subTest(fail=fail),tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir();rig,queue=IntakeTests().rig(root)
                rig.register('_PACE',lambda c:None,extended=True);rig.register('NOTIFY',lambda c:None,extended=True)
                rig.cmd('MOLD_BLANK_CREATE SHAPE=MEDALLION DIA=30 THICK=6 POCKET_T=0 PART=BOTH')
                intake.persist(*queue.pending.get_nowait());journal=DurableQueue(data);self.addCleanup(journal.close)
                jid,_,snap=journal.queued()[0];payload=pp._intake_payload('moldblank',snap,str(root))
                journal.upgrade_intake(jid,'moldblank',payload)
                state,reg,messages,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_frame_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                             '<blank worker>','exec'),env)
                env['_spawn_job']('Blank mold','blank',env['_durable_job']('moldblank',payload),replay_id=jid)
                rid=state['job_ids']['blank'];real=os.link
                with self.assertRaises(StopWorker):env['_job_worker']()
                self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
                children=journal.queued();self.assertEqual(2,len(children))
                journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
                state,reg,messages,env=QueueLifecycle().make_queue(root);state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_submit_frame_plates']),copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<blank worker>','exec'),env)
                ids=[]
                for jid,kind,payload in journal.queued():
                    env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
                def link(src,dst,*a,**kw):
                    if fail and str(dst).endswith('-Mold2.gcode'):raise OSError('injected second publish failure')
                    return real(src,dst,*a,**kw)
                with patch('r2_output_group.os.link',side_effect=link):
                    with self.assertRaises(StopWorker):env['_job_worker']()
                records=[reg.get(jid) for jid in ids]
                self.assertEqual('succeeded',records[0]['state'],records)
                self.assertEqual('retrying' if fail else 'succeeded',records[1]['state'],records)
                self.assertTrue(Path(records[0]['outputs'][0]).is_file())
                self.assertEqual(1 if fail else 2,sum('_SELECT_FILE FILE=' in m for m in messages))

    def test_blank_nozzle_is_forwarded_to_real_mold(self):
        with tempfile.TemporaryDirectory() as d:
            actual=pp.make_mold; seen=[]
            def spy(*args,**kwargs):
                seen.append(kwargs['nozzle']);return actual(*args,**kwargs)
            with patch.object(pp,'make_mold',side_effect=spy):
                pp.make_mold_blank(dia=30,thick=6,pocket_t=0,part='TOP',
                                   nozzle=.8,out_dir=d)
            self.assertEqual([.8],seen)

    def test_cancel_ticks_prevent_publication(self):
        with tempfile.TemporaryDirectory() as d:
            for maker,kwargs in [(pp.make_shape,dict(height=3)),(pp.make_seal,{}),
                                  (pp.make_cable_ties,dict(count=1,length=60)),
                                  (pp.make_angles,dict(count=1,leg_a=30,leg_b=30,width=15)),
                                  (pp.make_mold_blank,dict(dia=30,thick=6,pocket_t=0))]:
                def stop():raise pp._JobCancelled('SKIP')
                with self.subTest(maker=maker.__name__),self.assertRaises(pp._JobCancelled):
                    maker(out_dir=d,tick=stop,**kwargs)

if __name__=='__main__':unittest.main()
