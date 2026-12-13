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
    def make_queue(self, root):
        registry = JobRegistry()
        state = dict(queue=[], keys=set(), busy=False, lock=threading.Lock(),
                     thread=None, zombie=None, zombie_notice=0, kill=None,
                     job_ids={}, registry=registry)
        messages = []
        def sleep(_): raise StopWorker()
        env = dict(vars(pp), _JOB_STATE=state, _JOB_YIELD={'on':False, 'n':0},
                   directory=str(root), _spin148={'win':False},
                   _genq_push=lambda:None, _get_job_registry=lambda:registry,
                   _moonraker_gcode=messages.append, _printer_busy=lambda:False,
                   _mem_available_mb=lambda:200, _job_led=lambda *a,**k:None,
                   _job_led_done=lambda:None, _moonraker_filelist_notify=lambda _:None,
                   threading=threading, time=SimpleNamespace(monotonic=time.monotonic, sleep=sleep))
        nodes = [deepcopy(FUNCTIONS[n]) for n in ('_spawn_job', '_job_worker')]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])),
                     '<actual worker>', 'exec'), env)
        return state, registry, messages, env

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

    def test_zombie_exit_retires_record_and_does_not_cancel_next_job(self):
        with tempfile.TemporaryDirectory() as d:
            state,reg,_,env=self.make_queue(d)
            jid,_=reg.enqueue('old','a')
            reg.transition(jid,'running');reg.transition(jid,'stuck')
            class DeadThread:
                def is_alive(self): return False
            state.update(thread=DeadThread(),zombie=('old','a'),busy=True,
                         keys={'a'},job_ids={'a':jid},kill='SKIP')
            env['_spawn_job']('next','b',lambda: [])
            next_id=state['job_ids']['b']
            with self.assertRaises(StopWorker): env['_job_worker']()
            self.assertEqual('failed',reg.get(jid)['state'])
            self.assertEqual('succeeded',reg.get(next_id)['state'])
            self.assertEqual(set(),state['keys'])
            self.assertIsNone(state['kill'])

    def test_actual_wrapper_propagates_generator_failure_and_cancel(self):
        targets={
            '_litho_job89':'make_lithophane','_stl_job267':'make_stencil',
            '_mold_job270':'make_mold','_mold_blank_job273':'make_mold_blank',
            '_colorpic_job120':'make_colorpic','_bricks_job121':'make_bricks',
            '_kit_job125':'make_brick_kit','_fig_job126':'make_figures',
            '_plot_job134':'text_convert','_job169':'_optimize_copy',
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
