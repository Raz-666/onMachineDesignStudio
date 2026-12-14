#!/usr/bin/env python3
"""Real parser to async intake snapshot to persistent journal recovery."""
import os
import ast
import copy
import time
import queue
import tempfile
import threading
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import unittest

import r2_queue_intake as intake
import r2_postproc as pp
from r2_durable_queue import DurableQueue
from test_release43_flow_sd import Rig


class IntakeTests(unittest.TestCase):
    def rig(self, root):
        r = Rig(root)
        r.register('G4', lambda c: None)
        i = object.__new__(intake.QueueIntake)
        i.root = str(root)
        i.pending = queue.Queue(maxsize=128)
        i.reactor = SimpleNamespace(monotonic=lambda: 0.)
        class Variables:
            def get_status(self, eventtime): return {'variables': r.p['save_variables']['variables']}
        i.printer = SimpleNamespace(lookup_object=lambda name: Variables())
        r.register('_GEN_QUEUE_INTAKE', i.cmd_submit, extended=True)
        r.p['gcode_macro _STATE']['mode'] = 'idle'
        return r, i

    def test_multiple_immutable_requests_before_watcher_and_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            (root/'part with spaces.gcode').write_text('G1 X1 E1\n')
            r, obj = self.rig(root)
            r.p['save_variables']['variables']['preview_file']='part with spaces.gcode'
            r.cmd('SET_LAYER_RANGE START=2 END=3')
            r.cmd('SET_LAYER_RANGE START=5 END=7')
            one=obj.pending.get_nowait();two=obj.pending.get_nowait()
            self.assertNotEqual(one[3],two[3])
            self.assertEqual((2,3), (one[2]['range_start'],one[2]['range_end']))
            self.assertEqual((5,7), (two[2]['range_start'],two[2]['range_end']))
            for req in (one,two): intake.persist(*req)
            q=DurableQueue(data)
            try:
                rows=q.queued();self.assertEqual([one[3],two[3]],[r[0] for r in rows])
                for jid, raw_kind, snapshot in rows:
                    self.assertEqual('intake:range',raw_kind)
                    payload=pp._intake_payload('range',snapshot,str(root))
                    q.upgrade_intake(jid,'range',payload)
            finally: q.close()
            q=DurableQueue(data)
            try:
                rows=q.queued();self.assertEqual([one[3],two[3]],[r[0] for r in rows])
                self.assertEqual([2,5],[r[2]['start'] for r in rows])
            finally: q.close()

    def test_revision_change_fails_closed_before_transfer(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();source=root/'part.gcode';source.write_text('first')
            jid='a'*32
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':3},jid)
            source.write_text('replacement with different size')
            q=DurableQueue(data)
            try:
                snapshot=q.queued()[0][2]
                with self.assertRaises(ValueError):pp._intake_payload('blocks',snapshot,str(root))
            finally:q.close()

    def test_real_watcher_polls_and_imports_new_jobs_without_restart(self):
        tree=ast.parse(Path(pp.__file__).read_text())
        watch=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='watch')
        nodes=[n for n in ast.walk(watch) if isinstance(n,ast.If) and '_durable_try' in ast.unparse(n.test)]
        self.assertEqual(1,len(nodes))
        code=compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(nodes[0])],type_ignores=[])), '<watcher poll>', 'exec')
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            q=DurableQueue(data);self.addCleanup(q.close)
            calls=[]
            env=dict(vars(pp), directory=str(root), journal=q, busy=False,
                     _JOB_STATE={'durable_journal':q,'durable_ready':True,'durable_jobs':{},'lock':threading.Lock()},
                     _durable_seen=set(),_durable_try=[-1e9],
                     _durable_job=lambda kind,payload:(lambda:None),
                     _spawn_job=lambda name,key,fn,**kw: calls.append((name,key,kw['replay_id'])) or True,
                     _moonraker_gcode=lambda *a,**kw:True)
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':3},'1'*32)
            exec(code,env);self.assertEqual(['1'*32],[x[2] for x in calls])
            env['_durable_try'][0]=-1e9;exec(code,env);self.assertEqual(1,len(calls))
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':4},'2'*32)
            env['_durable_try'][0]=-1e9;exec(code,env)
            self.assertEqual(['1'*32,'2'*32],[x[2] for x in calls])
            self.assertEqual(['blocks','blocks'],[x[1] for x in q.queued()])

    def test_real_klipper_parser_dispatches_generator_hold(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d)
            r.p['gcode_macro _STATE']['mode']='idle'
            r.cmd('_GEN_ACQUIRE_HOLD')
            self.assertEqual(1,r.p['save_variables']['variables']['gen_busy'])

    def test_cancel_before_watcher_transfer_and_resume(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            jid='b'*32;intake.persist(str(root),'blocks',{'blocks_src':'part.gcode','blocks_x':3},jid)
            q=DurableQueue(data)
            try:
                self.assertEqual(1,q.cancel_unclaimed(set()))
                self.assertEqual([],q.queued())
            finally:q.close()
            q=DurableQueue(data)
            try:self.assertEqual([],q.queued())
            finally:q.close()

    def test_texture_snapshot_keeps_preset_and_zero_seed_without_disk_setting_writes(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            r,obj=self.rig(root)
            sv=r.p['save_variables']['variables'];sv.update(texture_pattern='MAP',texture_map='',img_pick_file='')
            r.cmd('TEXTURE_APPLY FILE=part.gcode PRESET=BASKET SEED=0')
            req=obj.pending.get_nowait()
            self.assertEqual('BASKET',req[2]['texture_pattern'])
            self.assertEqual(0,req[2]['texture_seed'])
            self.assertEqual('MAP',sv['texture_pattern'])
            intake.persist(*req)
            q=DurableQueue(data)
            try:
                payload=pp._intake_payload('texture',q.queued()[0][2],str(root))
                self.assertEqual('BASKET',payload['args']['bump_pattern'])
                self.assertEqual(0,payload['args']['seed'])
            finally:q.close()

    def test_barrier_cancels_before_watcher_restart_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('hi')
            jid='e'*32;intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},jid)
            q=DurableQueue(data)
            try:
                self.assertEqual(1,intake.cancel_saved(str(root))[0])
                q.transition(jid,'queued','cancelled')
                self.assertEqual([],q.queued())
            finally:q.close()
            q=DurableQueue(data)
            try:self.assertEqual([],q.queued())
            finally:q.close()

    def test_acknowledgement_is_sent_only_after_real_commit(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('hi')
            obj=object.__new__(intake.QueueIntake)
            obj.pending=queue.Queue();entered=threading.Event();release=threading.Event();messages=[]
            obj.gcode=SimpleNamespace(respond_info=messages.append)
            obj.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0.))
            orig=intake.persist
            def paused(*args):
                entered.set();self.assertTrue(release.wait(5));return orig(*args)
            with patch.object(intake,'persist',side_effect=paused):
                threading.Thread(target=obj.worker,daemon=True).start()
                obj.pending.put((str(root),'blocks',{'blocks_src':'part.gcode'},'f'*32))
                self.assertTrue(entered.wait(5));self.assertEqual([],messages)
                release.set();obj.pending.join()
            self.assertEqual(1,len(messages));self.assertIn('saved',messages[0])
            q=DurableQueue(data)
            try:self.assertEqual('f'*32,q.queued()[0][0])
            finally:q.close()

    def test_printing_request_snapshots_without_save_variable_burst(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            r,obj=self.rig(root);r.p['gcode_macro _STATE']['mode']='printing'
            sv=r.p['save_variables']['variables'];sv['preview_file']='part.gcode'
            before=dict(sv)
            r.cmd('SET_LAYER_RANGE START=1 END=2')
            r.cmd('GEN_BLOCKS X=3 Y=4 Z=5')
            self.assertEqual(before,dict(sv))
            self.assertEqual(('range','blocks'), (obj.pending.get_nowait()[1],obj.pending.get_nowait()[1]))

    def test_barrier_follows_prior_request_and_preserves_later_request(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            obj=object.__new__(intake.QueueIntake);obj.pending=queue.Queue()
            messages=[];scripts=[]
            obj.gcode=SimpleNamespace(respond_info=messages.append,run_script=scripts.append)
            obj.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0.))
            obj.pending.put((str(root),'blocks',{'blocks_src':'part.gcode'},'1'*32))
            obj.pending.put((str(root),'barrier','STOP','2'*32))
            obj.pending.put((str(root),'blocks',{'blocks_src':'part.gcode'},'3'*32))
            threading.Thread(target=obj.worker,daemon=True).start();obj.pending.join()
            self.assertEqual(['_GEN_QUEUE_BARRIER_DONE MODE=STOP CUTOFF=1'],scripts)
            self.assertEqual(3,len(messages))
            q=DurableQueue(data)
            try:self.assertEqual(['3'*32],[r[0] for r in q.queued()])
            finally:q.close()

    def test_delayed_watcher_clear_preserves_jobs_after_barrier(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('G1 X1 E1')
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},'1'*32)
            q=DurableQueue(data);self.addCleanup(q.close)
            count,cutoff=intake.cancel_saved(str(root));self.assertEqual(1,count)
            intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},'2'*32)
            state={'queue':[('old','a',None,None,0,None,0,60),('new','b',None,None,0,None,0,60)],
                   'keys':{'a','b'},'job_ids':{},'registry':None,'durable_journal':q,
                   'durable_jobs':{'a':{'id':'1'*32,'state':'queued'},'b':{'id':'2'*32,'state':'queued'}}}
            self.assertEqual(1,pp._job_drop_pending_locked(state,cutoff))
            self.assertEqual(['b'],[item[1] for item in state['queue']])
            self.assertEqual(['2'*32],[item[0] for item in q.queued()])

    def test_real_parser_dispatches_barrier_completion(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.cmd('_GEN_QUEUE_BARRIER_DONE MODE=STOP')
            sv=r.p['save_variables']['variables']
            self.assertEqual('STOP',sv['genq_kill_mode'])
            self.assertEqual(1,sv['genq_kill_nonce'])

    def test_source_escape_and_symlink_database_are_rejected(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'part.gcode').write_text('hi')
            with self.assertRaises(ValueError):intake.persist(str(root),'blocks',{'blocks_src':'../outside'},'c'*32)
            target=Path(data)/'other';target.write_text('untouched')
            os.symlink(target,Path(data)/'.r2-generator-queue.sqlite3')
            with self.assertRaises(OSError):intake.persist(str(root),'blocks',{'blocks_src':'part.gcode'},'d'*32)
            self.assertEqual('untouched',target.read_text())

if __name__=='__main__': unittest.main(verbosity=2)
