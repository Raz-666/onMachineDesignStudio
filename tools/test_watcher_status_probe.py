#!/usr/bin/env python3
"""Watcher gates against a Moonraker-shaped object query; no printer needed."""
import json
import unittest
from copy import deepcopy
from urllib.parse import urlsplit, parse_qs
from urllib.error import HTTPError
from unittest.mock import patch
import r2_postproc as pp

BASE = {'print_stats': {'state': 'standby'},
        'idle_timeout': {'state': 'Ready'},
        'toolhead': {'print_time': 12.0},
        'gcode_macro _STATE': {'mode': 'idle'},
        'manual_probe': {'is_active': False}}

class Reply:
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return json.dumps({'result': {'status': self.payload}}).encode()

class StatusProbeTest(unittest.TestCase):
    def setUp(self):
        self.st = deepcopy(BASE)
        self.calls = []
        self.old_motion = dict(pp._MOTION246D)
        self.old_seen = pp._MOTION_SEEN255[0]
        pp._MOTION246D.clear(); pp._MOTION_SEEN255[0] = 0
        self.addCleanup(self.restore)
    def restore(self):
        pp._MOTION246D.clear(); pp._MOTION246D.update(self.old_motion)
        pp._MOTION_SEEN255[0] = self.old_seen
    def moonraker(self, url, timeout):
        query = parse_qs(urlsplit(url).query, keep_blank_values=True)
        self.calls.append(query)
        # Respond just as object-field selection does: unknown object keys are
        # rejected rather than quietly returning the full test fixture.
        result = {}
        for obj, requested in query.items():
            if obj not in self.st: raise ValueError('unknown object: ' + obj)
            result[obj] = {k: self.st[obj][k] for k in requested[0].split(',')
                           if k in self.st[obj]}
        return Reply(result)
    def test_separate_object_keys_and_field_selection_all_three_gates(self):
        with patch('urllib.request.urlopen', side_effect=self.moonraker):
            self.assertFalse(pp._printer_busy())
            self.assertFalse(pp._printer_moving())
            self.assertTrue(pp._printer_idle_strict())
        expected = {'print_stats': ['state'], 'idle_timeout': ['state'],
                    'toolhead': ['print_time'], 'gcode_macro _STATE': ['mode'],
                    'manual_probe': ['is_active']}
        self.assertEqual(expected, self.calls[0])
        self.assertEqual({k:v for k,v in expected.items() if k != 'print_stats'}, self.calls[1])
        self.assertEqual(expected, self.calls[2])
    def test_homing_and_printing_suspend_work_and_push(self):
        for mode in ('homing', 'starting', 'waiting', 'filament', 'recovery'):
            with self.subTest(mode=mode), patch('urllib.request.urlopen', side_effect=self.moonraker):
                self.st['gcode_macro _STATE']['mode'] = mode
                self.assertTrue(pp._printer_busy()); self.assertFalse(pp._printer_idle_strict())
                if mode in ('homing', 'starting', 'recovery'): self.assertTrue(pp._printer_moving())
        self.st = deepcopy(BASE); self.st['print_stats']['state'] = 'printing'
        with patch('urllib.request.urlopen', side_effect=self.moonraker):
            self.assertTrue(pp._printer_busy()); self.assertFalse(pp._printer_idle_strict())
    def test_interactive_probe_blocks_all_gates_and_unknown_is_not_idle(self):
        for value in (True, None, 'false'):
            self.st['manual_probe']['is_active'] = value
            with self.subTest(value=value), patch('urllib.request.urlopen', side_effect=self.moonraker):
                self.assertTrue(pp._printer_busy())
                self.assertTrue(pp._printer_moving())
                self.assertFalse(pp._printer_idle_strict())
        self.st['manual_probe']['is_active'] = False
        pp._MOTION_SEEN255[0] = 0
        with patch('urllib.request.urlopen', side_effect=self.moonraker):
            self.assertFalse(pp._printer_busy())

    def test_missing_bad_and_unknown_states_never_grant_idle(self):
        for obj, key, val in [('toolhead','print_time',None), ('toolhead','print_time',float('nan')),
                              ('idle_timeout','state','unknown'), ('print_stats','state','?'),
                              ('gcode_macro _STATE','mode',''), ('gcode_macro _STATE','mode','new_mode')]:
            self.st=deepcopy(BASE); self.st[obj][key]=val
            with self.subTest(obj=obj,val=val), patch('urllib.request.urlopen', side_effect=self.moonraker):
                self.assertTrue(pp._printer_busy()); self.assertFalse(pp._printer_idle_strict())
        self.st=deepcopy(BASE); del self.st['toolhead']['print_time']
        with patch('urllib.request.urlopen', side_effect=self.moonraker):
            self.assertTrue(pp._printer_busy()); self.assertTrue(pp._printer_moving())
            self.assertFalse(pp._printer_idle_strict())
    def test_timeout_live_is_busy_and_offline_once_is_explicit(self):
        with patch('urllib.request.urlopen', side_effect=TimeoutError):
            self.assertTrue(pp._printer_busy()); self.assertFalse(pp._printer_busy(allow_offline=True))
            self.assertTrue(pp._printer_moving()); self.assertFalse(pp._printer_idle_strict())
        with patch('urllib.request.urlopen', return_value=Reply({})):
            self.assertTrue(pp._printer_busy(allow_offline=True))
        with patch('urllib.request.urlopen', side_effect=HTTPError('http://x', 500, 'error', {}, None)):
            self.assertTrue(pp._printer_busy(allow_offline=True))
    def test_running_job_waits_then_resumes_after_a_status_outage(self):
        old_yield, old_kill = dict(pp._JOB_YIELD), pp._JOB_STATE.get('kill')
        self.addCleanup(lambda: (pp._JOB_YIELD.clear(), pp._JOB_YIELD.update(old_yield),
                                 pp._JOB_STATE.update(kill=old_kill)))
        pp._JOB_YIELD.update(on=True, n=0, busy_aware=True)
        pp._JOB_STATE['kill'] = None
        outcomes = [TimeoutError(), TimeoutError(), TimeoutError(), TimeoutError(), deepcopy(BASE)]
        with patch.object(pp, '_watcher_status_probe', side_effect=outcomes) as probe, \
             patch.object(pp.time, 'sleep') as sleep:
            pp._job_tick(every=1, pause=0.02)
        self.assertEqual(5, probe.call_count)
        self.assertEqual([2.0, 0.02], [c.args[0] for c in sleep.call_args_list])

    def test_real_motion_holds_then_idle_recovers(self):
        self.st['idle_timeout']['state']='Printing'
        with patch('urllib.request.urlopen', side_effect=self.moonraker), patch.object(pp.time, 'time', return_value=100):
            self.assertTrue(pp._printer_busy())
            self.st['toolhead']['print_time'] += 1
            self.assertTrue(pp._printer_busy()); self.assertFalse(pp._printer_idle_strict())
        self.st['idle_timeout']['state']='Ready'
        with patch('urllib.request.urlopen', side_effect=self.moonraker), patch.object(pp.time, 'time', return_value=103):
            self.assertFalse(pp._printer_busy()); self.assertTrue(pp._printer_idle_strict())

class WatcherClassification(unittest.TestCase):
    def test_one_shot_and_generator_not_duplicate_daemons(self):
        cases=((b'python3\x00/x/r2_postproc.py\x00--watch\x00/g\x00',True),
               (b'python3\x00/x/r2_postproc.py\x00--watch\x00/g\x00--once\x00',False),
               (b'python3 /x/r2_postproc.py --shape SQUARE',False),
               (b'python3 /x/r2_postproc_old.py -w /g',True),
               (b'bash -c python3 /x/r2_postproc.py --watch /g',False))
        for command,expected in cases:
            with self.subTest(command=command):self.assertEqual(expected,pp._cmdline_is_watcher(command))

    def test_actual_proc_scanner_excludes_live_one_shot_and_cli(self):
        import selectors,subprocess,sys,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            script=Path(d)/'r2_postproc_old.py'
            script.write_text('import time\nprint("ready",flush=True)\ntime.sleep(120)\n')
            children=[]
            try:
                for args in (('--watch',d),('--watch',d,'--once'),('--shape','SQUARE')):
                    child=subprocess.Popen([sys.executable,str(script),*args],stdout=subprocess.PIPE,text=True)
                    children.append(child)
                    with selectors.DefaultSelector() as sel:
                        sel.register(child.stdout,selectors.EVENT_READ)
                        self.assertTrue(sel.select(timeout=15),'child did not become ready')
                        self.assertEqual('ready',child.stdout.readline().strip())
                found=pp._find_other_watchers()
                self.assertIn(children[0].pid,found)
                self.assertNotIn(children[1].pid,found)
                self.assertNotIn(children[2].pid,found)
                self.assertTrue(all(c.poll() is None for c in children))
            finally:
                for child in children:
                    child.terminate();child.wait(timeout=10)
                    if child.stdout:child.stdout.close()


if __name__ == '__main__': unittest.main(verbosity=2)
