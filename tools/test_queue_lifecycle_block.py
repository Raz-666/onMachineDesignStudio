#!/usr/bin/env python3
"""Real queue worker/callback fault tests in isolated memory and temp dirs.

No live watcher, Moonraker, printer, network or hardware is used.
"""
import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest

import r2_postproc as pp
from r2_job_service import JobRegistry

ROOT = Path(__file__).resolve().parents[1]
TREE = ast.parse((ROOT / 'tools/r2_postproc.py').read_text())
WATCH = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
FUNCTIONS = {n.name: n for n in ast.walk(WATCH) if isinstance(n, ast.FunctionDef)}


class StopWorker(BaseException):
    pass


class QueueLifecycle(unittest.TestCase):
    @staticmethod
    def completed_job(root, calls, label):
        def run():
            calls.append(label)
            output = Path(root) / (label + '.txt')
            output.write_text('completed output\n')
            return [str(output)]
        return run

    def make_queue(self, root):
        registry = JobRegistry()
        state = dict(queue=[], keys=set(), busy=False, lock=threading.Lock(),
                     thread=None, zombie=None, zombie_notice=0, kill=None,
                     job_ids={}, registry=registry)
        class EmptyJournal:
            def cancel_unclaimed(self, owned, cutoff=None): return 0
            def ids_through(self, cutoff): return set()
        state['durable_journal'] = EmptyJournal()
        messages = []
        def sleep(_): raise StopWorker()
        clock = [time.monotonic()]
        def monotonic():
            clock[0] += 9.0  # simulate the idle settling interval without waiting
            return clock[0]
        def send(script, **kwargs):
            messages.append(script)
            return True
        env = dict(vars(pp), _JOB_STATE=state, _JOB_YIELD={'on':False, 'n':0},
                   directory=str(root), _spin148={'win':False}, waiting_gen_pushed=[None], waiting_gen_last=[0.0],
                   _genq_push=lambda:None, _durable_warn=lambda:None, _get_job_registry=lambda directory=None:registry,
                   _moonraker_gcode=send, _printer_busy=lambda **kwargs:False,
                   _moonraker_status=lambda **kwargs:{'save_variables': {'variables': {'gen_busy': 1}}},
                   _mem_available_mb=lambda:200, _job_led=lambda *a,**k:None,
                   _job_led_done=lambda:None, _moonraker_filelist_notify=lambda _:None,
                   threading=threading, time=SimpleNamespace(monotonic=monotonic, sleep=sleep))
        nodes = [deepcopy(FUNCTIONS[n]) for n in ('_spawn_job', '_job_worker')]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])),
                     '<actual worker>', 'exec'), env)
        return state, registry, messages, env

    def test_real_worker_arms_one_held_refresh_without_losing_idle_dirty(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            env['_spawn_job']('result','result',self.completed_job(d,[],'result'))
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertTrue(state['dirty'])
            self.assertTrue(state['held_refresh_pending'])
            self.assertFalse(state['busy'])

    def test_range_waits_for_idle_before_worker_runs(self):
        # A command may be accepted while a print is active; accepting the
        # snapshot must not run the heavy generator until the busy probe clears.
        with tempfile.TemporaryDirectory() as d:
            state, reg, messages, env = self.make_queue(d)
            calls = []
            env['_printer_busy'] = lambda **kwargs: True
            self.assertTrue(env['_spawn_job']('Range', 'range',
                                             self.completed_job(d, calls, 'range')))
            jid = state['job_ids']['range']
            with self.assertRaises(StopWorker):
                env['_job_worker']()
            self.assertEqual([], calls)
            self.assertEqual('queued', reg.get(jid)['state'])
            self.assertFalse((Path(d) / 'range.txt').exists())
            env['_printer_busy'] = lambda **kwargs: False
            with self.assertRaises(StopWorker):
                env['_job_worker']()
            self.assertEqual(['range'], calls)
            self.assertEqual('succeeded', reg.get(jid)['state'])

    def test_wait_notice_does_not_depend_on_system_uptime(self):
        for reason in ('busy', 'memory'):
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as d:
                state,reg,messages,env=self.make_queue(d)
                now=[5.0]
                def sleep(seconds):
                    now[0]+=seconds
                    if now[0]>=25: raise StopWorker()
                env['time']=SimpleNamespace(monotonic=lambda:now[0],sleep=sleep)
                env['_printer_busy']=lambda **kwargs:reason=='busy'
                env['_mem_available_mb']=lambda:30 if reason=='memory' else 200
                sent=[]
                def send(script,**kwargs):
                    messages.append(script);sent.append((now[0],script));return True
                env['_moonraker_gcode']=send
                env['_spawn_job']('Range','range',self.completed_job(d,[],'range'))
                with self.assertRaises(StopWorker):env['_job_worker']()
                waits=[m for m in messages if '[queue] Range waits:' in m]
                self.assertEqual(1,len(waits),messages)
                self.assertEqual(20.0,next(t for t,m in sent if '[queue] Range waits:' in m))
                self.assertIn('busy or settling' if reason=='busy' else '30MB RAM free',waits[0])
                self.assertEqual('queued',reg.get(state['job_ids']['range'])['state'])
                self.assertFalse((Path(d)/'range.txt').exists())

    def test_clear_cancels_registry_and_allows_fresh_same_key(self):
        with tempfile.TemporaryDirectory() as d:
            state, reg, _, env = self.make_queue(d)
            self.assertTrue(env['_spawn_job']('first', 'a', lambda: []))
            first=state['job_ids']['a']
            self.assertTrue(env['_spawn_job']('second','b',lambda: []))
            second=state['job_ids']['b']
            with state['lock']:
                self.assertEqual(2,pp._job_drop_pending_locked(state))
            self.assertEqual('cancelled',reg.get(first)['state'])
            self.assertEqual('cancelled',reg.get(second)['state'])
            self.assertEqual({}, state['job_ids'])
            self.assertTrue(env['_spawn_job']('new','a',lambda: []))
            self.assertNotEqual(first,state['job_ids']['a'])
            self.assertEqual('queued',reg.get(state['job_ids']['a'])['state'])

    def test_cooperative_cancel_keeps_preexisting_outputs_and_releases_key(self):
        with tempfile.TemporaryDirectory() as d:
            original=Path(d)/'existing.gcode';original.write_bytes(b'original')
            state,reg,messages,env=self.make_queue(d)
            def cancel(): raise pp._JobCancelled('STOP')
            self.assertTrue(env['_spawn_job']('first','a',cancel,outs=[str(original)]))
            jid=state['job_ids']['a']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual(b'original',original.read_bytes())
            self.assertEqual('cancelled',reg.get(jid)['state'])
            self.assertFalse(state['keys']);self.assertFalse(state['job_ids'])
            self.assertIn('check for partial output',''.join(messages))
            self.assertNotIn('output deleted',''.join(messages))

    def test_pending_kill_transitions_registry_and_keeps_later_skip_job(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,_,env=self.make_queue(d)
            env['_spawn_job']('first','a',lambda: [])
            env['_spawn_job']('second','b',lambda: [])
            jid=state['job_ids']['a']; state['kill']='SKIP'
            def push():
                if not 'a' in state['keys']: raise StopWorker()
            env['_genq_push']=push
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('cancelled',reg.get(jid)['state'])
            self.assertEqual({'b'},state['keys'])
            self.assertEqual('queued',reg.get(state['job_ids']['b'])['state'])

    def test_actual_watcher_stop_clears_waiting_when_no_build_running(self):
        nodes=[n for n in ast.walk(WATCH) if isinstance(n,ast.Try) and n.body
               and isinstance(n.body[0],ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='_kn238' for t in n.body[0].targets)]
        self.assertEqual(1,len(nodes))
        code=compile(ast.fix_missing_locations(ast.Module(body=deepcopy(nodes),type_ignores=[])),
                     '<actual stop watcher>', 'exec')
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            env['_spawn_job']('first','a',lambda: [])
            jid=state['job_ids']['a']
            env.update(rv={'genq_kill_nonce':'2','genq_kill_mode':'STOP'},
                       last_genq_kill_nonce='1')
            exec(code,env)
            self.assertEqual([],state['queue'])
            self.assertEqual('cancelled',reg.get(jid)['state'])
            self.assertIn('STOP removed 1 waiting', ''.join(messages))
            self.assertNotIn('nothing is building',''.join(messages))

    def watcher_event(self, env, variable, previous, values):
        nodes=[n for n in ast.walk(WATCH) if isinstance(n,ast.Try) and n.body
               and isinstance(n.body[0],ast.Assign)
               and any(isinstance(t,ast.Name) and t.id==variable for t in n.body[0].targets)]
        self.assertEqual(1,len(nodes))
        env.update(rv=values, **{previous:'0'})
        exec(compile(ast.fix_missing_locations(ast.Module(body=deepcopy(nodes),type_ignores=[])),
                     '<actual queue watcher>', 'exec'),env)

    def run_worker_thread(self, env):
        errors=[]
        def work():
            try: env['_job_worker']()
            except StopWorker: pass
            except BaseException as exc: errors.append(exc)
        worker=threading.Thread(target=work,daemon=True);worker.start()
        return worker,errors

    def test_clear_or_stop_while_printer_probe_is_blocked_never_restarts_old_job(self):
        # The probe runs without the queue lock: force a clear, then enqueue
        # the SAME key before the worker resumes to test tuple identity / ABA.
        for action in ('CLEAR','STOP'):
            for busy in (False,True):
                with self.subTest(action=action,busy=busy), tempfile.TemporaryDirectory() as d:
                    state,reg,messages,env=self.make_queue(d)
                    entered=threading.Event();release=threading.Event();calls=[]
                    def probe(**kwargs):
                        if not entered.is_set():
                            entered.set()
                            if not release.wait(5): raise RuntimeError('test gate timed out')
                            return busy
                        return False
                    env['_printer_busy']=probe
                    env['_spawn_job']('old','a',self.completed_job(d,calls,'old'))
                    old_id=state['job_ids']['a']
                    worker,errors=self.run_worker_thread(env)
                    self.assertTrue(entered.wait(5))
                    if action=='CLEAR':
                        self.watcher_event(env,'_gc223','last_gclear_nonce',{'gen_clear_nonce':'1'})
                    else:
                        self.watcher_event(env,'_kn238','last_genq_kill_nonce',{'genq_kill_nonce':'1','genq_kill_mode':'STOP'})
                    self.assertEqual('cancelled',reg.get(old_id)['state'])
                    self.assertTrue(env['_spawn_job']('fresh','a',self.completed_job(d,calls,'fresh')))
                    fresh_id=state['job_ids']['a'];self.assertNotEqual(old_id,fresh_id)
                    release.set();worker.join(5)
                    self.assertFalse(worker.is_alive());self.assertEqual([],errors)
                    self.assertNotIn('old',calls)
                    if not busy:
                        self.assertEqual(['fresh'],calls)
                        self.assertEqual('succeeded',reg.get(fresh_id)['state'])
                    else:
                        self.assertEqual([],calls)
                        self.assertEqual('queued',reg.get(fresh_id)['state'])
                    self.assertFalse(any('gen_busy VALUE=0' in m for m in messages[:1]))

    def test_stop_after_dispatch_reservation_before_thread_start_drops_job(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,_,env=self.make_queue(d)
            entered=threading.Event();release=threading.Event();calls=[]
            def led(*args,**kwargs):
                entered.set()
                if not release.wait(5): raise RuntimeError('test gate timed out')
            env['_job_led']=led
            env['_spawn_job']('old','a',self.completed_job(d,calls,'old'))
            old_id=state['job_ids']['a']
            env['_spawn_job']('next','b',lambda:calls.append('next'))
            next_id=state['job_ids']['b']
            worker,errors=self.run_worker_thread(env)
            self.assertTrue(entered.wait(5));self.assertTrue(state['busy'])
            self.watcher_event(env,'_kn238','last_genq_kill_nonce',{'genq_kill_nonce':'1','genq_kill_mode':'STOP'})
            self.assertEqual('cancelled',reg.get(next_id)['state'])
            self.assertEqual('STOP',state['kill'])
            release.set();worker.join(5)
            self.assertFalse(worker.is_alive());self.assertEqual([],errors)
            self.assertEqual([],calls);self.assertEqual('cancelled',reg.get(old_id)['state'])
            self.assertFalse(state['busy']);self.assertIsNone(state['kill'])

    def test_clear_after_dispatch_does_not_drop_busy_or_cancel_running_job(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            entered=threading.Event();release=threading.Event();calls=[]
            def led(*args,**kwargs):
                entered.set()
                if not release.wait(5): raise RuntimeError('test gate timed out')
            env['_job_led']=led
            env['_spawn_job']('old','a',self.completed_job(d,calls,'old'))
            old_id=state['job_ids']['a']
            env['_spawn_job']('next','b',lambda:calls.append('next'))
            next_id=state['job_ids']['b']
            worker,errors=self.run_worker_thread(env)
            self.assertTrue(entered.wait(5));self.assertTrue(state['busy'])
            self.watcher_event(env,'_gc223','last_gclear_nonce',{'gen_clear_nonce':'1'})
            self.assertTrue(state['busy']);self.assertIsNone(state['kill'])
            self.assertEqual('cancelled',reg.get(next_id)['state'])
            self.assertFalse(any('gen_busy VALUE=0' in m for m in messages))
            release.set();worker.join(5)
            self.assertFalse(worker.is_alive());self.assertEqual([],errors)
            self.assertEqual(['old'],calls);self.assertEqual('succeeded',reg.get(old_id)['state'])

    def test_idle_clear_acknowledges_without_writing_busy(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            env['_spawn_job']('waiting','a',lambda: [])
            jid=state['job_ids']['a']
            self.watcher_event(env,'_gc223','last_gclear_nonce',{'gen_clear_nonce':'1'})
            self.assertEqual('cancelled',reg.get(jid)['state'])
            self.assertEqual([],state['queue']);self.assertFalse(state['busy'])
            self.assertTrue(any('clear requested' in m and '_SOUND_LIB NAME=r2_done' in m
                                for m in messages))
            self.assertFalse(any('SAVE_VARIABLE VARIABLE=gen_busy' in m for m in messages))

    def test_real_timeout_holds_queue_through_clear_then_releases_after_thread_exits(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            entered=threading.Event();release=threading.Event();calls=[]
            def slow():
                entered.set()
                if not release.wait(5): raise RuntimeError('test gate timed out')
                return self.completed_job(d,calls,'slow')()
            env['JOB_STUCK_S']=0.05
            env['_spawn_job']('slow','a',slow)
            old_id=state['job_ids']['a']
            env['_spawn_job']('waiting','b',self.completed_job(d,calls,'waiting'))
            waiting_id=state['job_ids']['b']
            try:
                # The production timeout dumps every thread; silence that
                # diagnostic only in this intentional fault-injection test.
                from unittest.mock import patch
                with patch('faulthandler.dump_traceback'), self.assertRaises(StopWorker):
                    env['_job_worker']()
                self.assertTrue(entered.is_set())
                self.assertTrue(state['thread'].is_alive())
                self.assertEqual(('slow','a'),state['zombie'])
                self.assertTrue(state['busy'])
                self.assertEqual('stuck',reg.get(old_id)['state'])
                self.assertEqual('queued',reg.get(waiting_id)['state'])
                self.assertEqual([],calls)
                self.assertFalse(any('gen_busy VALUE=0' in m for m in messages))
                self.watcher_event(env,'_gc223','last_gclear_nonce',{'gen_clear_nonce':'1'})
                self.assertEqual('cancelled',reg.get(waiting_id)['state'])
                self.assertTrue(state['busy']);self.assertTrue(state['thread'].is_alive())
                self.assertFalse(any('gen_busy VALUE=0' in m for m in messages))
                release.set();state['thread'].join(5)
                self.assertFalse(state['thread'].is_alive())
                env['_spawn_job']('new','c',self.completed_job(d,calls,'new'))
                new_id=state['job_ids']['c']
                with self.assertRaises(StopWorker): env['_job_worker']()
                self.assertEqual('failed',reg.get(old_id)['state'])
                self.assertEqual('succeeded',reg.get(new_id)['state'])
                self.assertEqual(['slow','new'],calls)
                self.assertFalse(state['busy']);self.assertIsNone(state['zombie'])
                self.assertIsNone(state['thread'])
                self.assertTrue(any('gen_busy VALUE=0' in m for m in messages))
            finally:
                release.set()
                thread=state.get('thread')
                if thread: thread.join(5)

    def test_zombie_exit_retires_record_and_does_not_cancel_next_job(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,_,env=self.make_queue(d)
            jid,_=reg.enqueue('old','a')
            reg.transition(jid,'running');reg.transition(jid,'stuck')
            class DeadThread:
                def is_alive(self): return False
            state.update(thread=DeadThread(),zombie=('old','a'),busy=True,
                         keys={'a'},job_ids={'a':jid},kill='SKIP')
            env['_spawn_job']('next','b',self.completed_job(d, [], 'next'))
            next_id=state['job_ids']['b']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('failed',reg.get(jid)['state'])
            self.assertEqual('succeeded',reg.get(next_id)['state'])
            self.assertEqual(set(),state['keys'])
            self.assertIsNone(state['kill'])

    def test_failed_durable_clear_never_dispatches_until_cancellation_saved(self):
        with tempfile.TemporaryDirectory() as d:
            from r2_durable_queue import DurableQueue
            state, reg, messages, env = self.make_queue(d)
            journal = DurableQueue(d)
            self.addCleanup(journal.close)
            jid = journal.enqueue('range', {'source': 'part.gcode'})
            calls = []
            state.update(durable_journal=journal, durable_ready=True, durable_jobs={})
            env['_spawn_job']('range', 'persist:' + jid, lambda: calls.append('ran'), replay_id=jid)
            original = journal.transition
            def fail(*args, **kwargs):
                raise OSError('disk unavailable')
            journal.transition = fail
            with state['lock']:
                self.assertEqual(0, pp._job_drop_pending_locked(state))
            self.assertEqual({'persist:' + jid}, state['cancel_pending'])
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual([], calls)
            self.assertEqual(1, len(state['queue']))
            journal.transition = original
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual([], calls)
            self.assertEqual([], journal.queued())
            self.assertEqual(set(), state['cancel_pending'])

    def test_internal_non_artifact_is_not_an_empty_generator_success(self):
        with tempfile.TemporaryDirectory() as d:
            state, reg, _, env = self.make_queue(d)
            env['_spawn_job']('index','index',lambda:pp._QUEUE_NON_ARTIFACT)
            jid=state['job_ids']['index']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('succeeded',reg.get(jid)['state'])
            self.assertEqual([],reg.get(jid)['outputs'])
            env['_spawn_job']('empty generator','empty',lambda:[])
            jid=state['job_ids']['empty']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('failed',reg.get(jid)['state'])

    def test_actual_copy_and_obj_callbacks_register_real_files(self):
        for name in ('_job169','_job286'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                state, reg, _, env = self.make_queue(d)
                root=Path(d); (root/'source.gcode').write_text('G90\nG1 X1\n')
                obj = root/'STL'/'source_object.obj.gcode'
                def make_obj(directory, rel):
                    obj.parent.mkdir(exist_ok=True)
                    obj.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n')
                    return str(obj.relative_to(root)),dict(boxes=1,layers=1,tris=1,obj_vertices=3)
                def make_copy(directory, rel, snap):
                    out=root/'optimized'/'copy.gcode';out.parent.mkdir(exist_ok=True)
                    out.write_text('G90\nG1 X1\n')
                    return str(out.relative_to(root)), [], 0
                node=deepcopy(FUNCTIONS[name])
                node.args.defaults=[ast.Constant(None) for _ in node.args.defaults]
                env.update(_optimize_copy=make_copy, _obj_export=make_obj,
                           _meta_finalize=lambda *a,**kw:'same', _opt_snap_from_file=lambda p:None)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                             '<real job callback>', 'exec'),env)
                cb=(lambda:env[name]('source.gcode',0)) if name=='_job169' else (lambda:env[name]('source.gcode'))
                env['_spawn_job'](name,'key',cb);jid=state['job_ids']['key']
                with self.assertRaises(StopWorker): env['_job_worker']()
                result=reg.get(jid)
                self.assertEqual('succeeded',result['state'], result)
                self.assertEqual(1,len(result['outputs']))
                self.assertTrue(Path(result['outputs'][0]).is_file())
                self.assertTrue(result['validation'][0]['ok'])
                if name=='_job286': self.assertEqual('obj',result['validation'][0]['kind'])

    def test_durable_range_publishes_exact_fresh_file_after_worker_checks(self):
        for valid in (True, False):
            with self.subTest(valid=valid), tempfile.TemporaryDirectory() as d:
                state,reg,messages,env=self.make_queue(d)
                root=Path(d); (root/'source.gcode').write_text('G90\nG1 X1\n')
                out=root/'Range'/'new.gcode';out.parent.mkdir()
                def make_range(*args, **kwargs):
                    staged=Path(kwargs['out_dir'])/out.name
                    staged.write_text('G90\nG1 X1\n' if valid else '')
                    return str(staged), {}
                env.update(_preview_key=lambda *a:(1,2,3), _gensub=lambda *a:str(out.parent),
                           make_range=make_range)
                node=deepcopy(FUNCTIONS['_durable_job'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                             '<actual durable callback>', 'exec'),env)
                payload=dict(source='source.gcode',revision=[1,2,3],args={},start=0,end=1)
                env['_spawn_job']('Range','key',env['_durable_job']('range',payload))
                jid=state['job_ids']['key']
                with self.assertRaises(StopWorker): env['_job_worker']()
                self.assertEqual('succeeded' if valid else 'failed',reg.get(jid)['state'])
                self.assertEqual(valid, any('_SELECT_FILE FILE="Range/new.gcode"' in m for m in messages))

    def test_multipart_durable_job_registers_all_four_sd_entries(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'source.gcode').write_text('G90\nG1 X1\n')
            out=root/'Molds';out.mkdir()
            state,reg,messages,env=self.make_queue(root)
            def make_mold(*args, **kwargs):
                if kwargs.get('plan_only'): return None, {'plate_count': 1}
                target=Path(kwargs['out_dir'])
                names=['Part%d.gcode' % i for i in range(4)]
                for name in names:(target/name).write_text('G90\nG1 X1\n')
                return str(target/names[0]), {'files': names}
            env.update(_preview_key=lambda *a:(1,2,3), _gensub=lambda *a:str(out), make_mold=make_mold,
                       _finalize_before_ready=lambda *a,**k:None)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),
                         '<actual multi callback>','exec'),env)
            payload={'source':'source.gcode','revision':[1,2,3],'args':{}}
            env['_spawn_job']('Mold','key',env['_durable_job']('mold',payload))
            jid=state['job_ids']['key']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(jid)['state'])
            for i in range(4):
                self.assertIn('_SELECT_FILE FILE="Molds/source-Mold%d.gcode"' % (i+1), ''.join(messages))

    def test_error_reason_reaches_user_without_gcode_injection(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            def fail(): raise ValueError('Source changed; reselect "part"\nM112')
            env['_spawn_job']('Texture','key',fail)
            with self.assertRaises(StopWorker): env['_job_worker']()
            report=next(m for m in messages if '[queue] Texture failed:' in m)
            self.assertIn('Source changed',report)
            self.assertNotIn('\nM112', report)
            self.assertNotIn(';',report)
            self.assertLessEqual(len(pp._queue_error_message('x'*500)),160)

    def test_success_report_waits_for_validation_and_postprocessing(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,messages,env=self.make_queue(d)
            order=[]
            def finish():
                out=Path(d)/'result.gcode'; out.write_text('G90\nG1 X1\n')
                pp._job_report('RESPOND MSG="CALLBACK READY"')
                order.append('callback-return')
                return [str(out)]
            def stats(path):
                self.assertNotIn('CALLBACK READY',''.join(messages))
                order.append('postprocess');return (0,0)
            env['_move_rate_stats']=stats
            env['_spawn_job']('job','key',finish);jid=state['job_ids']['key']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('succeeded',reg.get(jid)['state'])
            self.assertEqual(['callback-return','postprocess'],order)
            self.assertIn('CALLBACK READY',''.join(messages))

    def test_invalid_partial_or_failed_jobs_do_not_announce_success(self):
        for scenario in ('invalid', 'partial', 'exception', 'postprocess-corrupt'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as d:
                state,reg,messages,env=self.make_queue(d)
                def finish():
                    out=Path(d)/'result.gcode'
                    out.write_text('G90\nG1 X1\n')
                    pp._job_report('RESPOND MSG="CALLBACK READY"')
                    if scenario=='exception': raise RuntimeError('late failure')
                    if scenario=='invalid': out.write_text('')
                    if scenario=='partial': return [str(out),str(Path(d)/'missing.gcode')]
                    return [str(out)]
                if scenario=='postprocess-corrupt':
                    env['_move_rate_stats']=lambda path:(2,2)
                    def corrupt(path,*args):
                        Path(path).write_text('EXCLUDE_OBJECT_START NAME=x\n')
                        return True
                    env['_patch_info_kv']=corrupt
                env['_spawn_job']('job','key',finish);jid=state['job_ids']['key']
                with self.assertRaises(StopWorker): env['_job_worker']()
                self.assertEqual('failed',reg.get(jid)['state'])
                self.assertNotIn('CALLBACK READY',''.join(messages))
                self.assertEqual(set(),state['keys'])

    def test_validator_exception_marks_job_failed_and_releases_queue(self):
        from unittest.mock import patch
        import r2_job_service
        with tempfile.TemporaryDirectory() as d:
            state,reg,_,env=self.make_queue(d)
            env['_spawn_job']('job','key',self.completed_job(d,[], 'job'))
            jid=state['job_ids']['key']
            with patch.object(r2_job_service,'validate_job_output',side_effect=RuntimeError('bad validator')):
                with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('failed',reg.get(jid)['state'])
            self.assertIn('bad validator',reg.get(jid)['error'])
            self.assertEqual(set(),state['keys'])

    def test_obj_validator_rejects_malformed_structure(self):
        from r2_job_service import validate_job_output
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'part.gcode'
            source.write_text('G90\nM83\nG0 X0 Y0 Z0.2\n;TYPE:External perimeter\nG1 X20 Y0 E0.8315\n')
            rel,_=pp._obj_export(d,source.name)
            path=Path(d)/rel
            self.assertTrue(validate_job_output(path, root_dir=d)['ok'])
            for bad in ('# nothing\n','v nan 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n',
                        'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 5\n'):
                path.write_text(bad)
                self.assertFalse(validate_job_output(path,root_dir=d)['ok'])

    def test_actual_wrapper_propagates_generator_failure_and_cancel(self):
        targets={
            '_litho_job89':'make_lithophane','_stl_job267':'make_stencil',
            '_mold_job270':'make_mold','_mold_blank_job273':'make_mold_blank',
            '_colorpic_job120':'make_colorpic','_bricks_job121':'make_bricks',
            '_kit_job125':'make_brick_kit','_fig_job126':'make_figures',
            '_job169':'_optimize_copy',
            '_job286':'_obj_export',
        }
        for name, producer in targets.items():
            for exc in (pp._JobCancelled('SKIP'), RuntimeError('bad input')):
                with self.subTest(name=name, exc=type(exc).__name__):
                    fn=deepcopy(FUNCTIONS[name])
                    fn.args.defaults=[ast.Constant(None) for _ in fn.args.defaults]
                    def fail(*args, **kwargs): raise exc
                    notices=[]
                    env={producer:fail, '_JobCancelled':pp._JobCancelled,
                         '_moonraker_gcode':notices.append, 'directory':'/tmp',
                         'VAR_PATH':'/tmp/unused'}
                    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),
                                 '<actual callback>', 'exec'),env)
                    kwargs={arg.arg:({} if arg.arg=='params' else True if arg.arg=='istxt' else '')
                            for arg in fn.args.args}
                    with self.assertRaises(type(exc)): env[name](**kwargs)
                    if isinstance(exc,pp._JobCancelled): self.assertEqual([],notices)


if __name__ == '__main__': unittest.main(verbosity=2)
