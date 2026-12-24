#!/usr/bin/env python3
"""Run the actual watcher watchdog block offline; never starts Klipper."""
import ast
from copy import deepcopy
import io
import importlib.util
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest import mock

import r2_postproc as pp

TREE = ast.parse(Path(pp.__file__).read_text())
WATCH = next(n for n in TREE.body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
NODES = [n for n in ast.walk(WATCH) if isinstance(n, ast.Try) and n.lineno > 0
         and any(isinstance(t,ast.Name) and t.id=='_si170'
                 for a in ast.walk(n) if isinstance(a,ast.Assign) for t in a.targets)]
NODE = min(NODES, key=lambda n:n.end_lineno-n.lineno)
CODE = compile(ast.fix_missing_locations(ast.Module(body=[deepcopy(NODE)],type_ignores=[])),
               '<actual watchdog>', 'exec')

class WatchdogSafety(unittest.TestCase):
    def test_long_repeated_shutdown_never_restarts_from_evidence_watchdog(self):
        now=[1000.0];state=['shutdown'];calls=[]
        def moon(path,**kwargs):
            calls.append((path,kwargs))
            if path=='/server/info': return {'klippy_state':state[0]}
            if path=='/printer/objects/query':return {'status':{'heater_bed':{},'extruder':{}}}
            raise AssertionError('unexpected action: '+path)
        fake_time=SimpleNamespace(monotonic=lambda:now[0],strftime=lambda *a:'simulated')
        sd={'active':False,'t0':0.,'restarted':False,'last_sample':0.,'events':0,
            'last_auto':-1e9,'noted_ok':False,'last_poll':0.,'state':''}
        with tempfile.TemporaryDirectory() as d:
            log=Path(d,'watchdog.log');env={'time':fake_time,'_sd170':sd,
                                           '_wdlog170':str(log),'_moonraker_json':moon}
            for t,st in [(1000.,'shutdown'),(1302.,'shutdown'),(1310.,'ready'),
                         (1320.,'shutdown'),(1700.,'shutdown')]:
                now[0]=t;state[0]=st
                with mock.patch('sys.stdout',new_callable=io.StringIO) as output:
                    exec(CODE,env)
                self.assertNotIn('[watchdog]',output.getvalue().replace('[watchdog] MCU shutdown detected - evidence window open',''))
            self.assertTrue(log.exists());self.assertIn('no restart',log.read_text())
            self.assertFalse(any('restart' in path for path,_ in calls))

    def test_pinned_klipper_listing_crashes_on_a_dangling_gcode_link(self):
        reference=Path(__file__).resolve().parents[1]/'analyse/klipper-referenz/virtual_sdcard.py'
        spec=importlib.util.spec_from_file_location('pinned_virtual_sd',reference)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'valid.gcode').write_text('; untouched\n')
            (root/'stale.gcode').symlink_to('gone/old.gcode')
            sd=module.VirtualSD.__new__(module.VirtualSD);sd.sdcard_dirname=d
            with self.assertRaises(FileNotFoundError):sd.get_file_list(check_subdirs=True)
            self.assertTrue((root/'stale.gcode').is_symlink())
            self.assertEqual('; untouched\n',(root/'valid.gcode').read_text())

    def test_klipper_listing_also_fails_if_live_alias_is_removed_mid_scan(self):
        reference=Path(__file__).resolve().parents[1]/'analyse/klipper-referenz/virtual_sdcard.py'
        spec=importlib.util.spec_from_file_location('pinned_virtual_sd_race',reference)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'Frames').mkdir()
            source=root/'Frames'/'V01_Frame.gcode'; source.write_text('; valid source\n')
            alias=root/'Frames_V01_Frame.gcode'; alias.symlink_to('Frames/V01_Frame.gcode')
            sd=module.VirtualSD.__new__(module.VirtualSD); sd.sdcard_dirname=d
            real_getsize=module.os.path.getsize; removed=[]
            def remove_during_listing(path):
                if path == str(alias) and not removed:
                    alias.unlink(); removed.append(True)
                return real_getsize(path)
            with mock.patch.object(module.os.path,'getsize',side_effect=remove_during_listing):
                with self.assertRaises(FileNotFoundError): sd.get_file_list(check_subdirs=True)
            self.assertEqual(removed,[True])
            self.assertEqual(source.read_text(),'; valid source\n')

    def test_recovery_off_blocks_independent_escalation(self):
        state=dict(active=False,t0=0.,msg='',safe=False,l1=0,l2=False,l3=False,
                   archived=False,gave_up=False,noticed='',history=[])
        calls=[]
        time_stub=SimpleNamespace(monotonic=lambda:1000.,time=lambda:1000.)
        with mock.patch.object(pp,'_RECOVERY',state), mock.patch.object(pp,'time',time_stub), \
             mock.patch.object(pp,'_klippy_shutdown_probe',return_value=('shutdown','Timer too close')), \
             mock.patch.object(pp,'_recovery_archive'),mock.patch.object(pp,'_recovery_mode_on',return_value=False), \
             mock.patch.object(pp,'_moonraker_gcode',side_effect=lambda *a:calls.append(a)), \
             mock.patch.object(pp,'_moonraker_post',side_effect=lambda *a:calls.append(a)):
            pp._recovery_tick('/unused')
            self.assertTrue(state['gave_up']);self.assertEqual([],calls)

if __name__=='__main__':unittest.main(verbosity=2)
