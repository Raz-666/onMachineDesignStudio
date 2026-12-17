#!/usr/bin/env python3
"""Offline preview lifecycle tests: actual watcher callback and Klipper parser.

No Moonraker, devices or native reactor are started. These tests do not claim
physical printer validation or protect against uncooperative external writers.
"""
import ast
from copy import deepcopy
from functools import lru_cache
import os
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
from test_release43_flow_sd import Rig


@lru_cache(maxsize=1)
def callback_code():
    tree = ast.parse((Path(__file__).parent / 'r2_postproc.py').read_text())
    watch = next(x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name == 'watch')
    push = next(x for x in watch.body if isinstance(x, ast.FunctionDef) and x.name == 'push_preview')
    return compile(ast.fix_missing_locations(ast.Module(body=[push], type_ignores=[])), '<watch push_preview>', 'exec')


def status(root, name='a.gcode', nonce=1, epoch=1, label='select'):
    select = label == 'select'
    return {'webhooks': {'state': 'ready'},
            'save_variables': {'variables': {'preview_nonce': nonce, 'preview_file': name}},
            'print_stats': {'state': 'paused' if select else 'standby', 'filename': name},
            'gcode_macro _STATE': {'mode': 'waiting' if select else 'idle',
                                   'dialog_guard': False, 'dialog_epoch': epoch},
            'virtual_sdcard': {'is_active': False, 'file_path': str(root / name) if select else None}}


class PreviewLifecycle(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'a.gcode').write_text('G1 X1\n')
        (self.root / 'b.gcode').write_text('G1 X2\n')
        self.st = status(self.root)
        self.motion = False
        self.events = []
        self.pending = []
        self.status_patch = patch.object(pp, '_moonraker_status', side_effect=lambda **kw: deepcopy(self.st))
        self.status_patch.start(); self.addCleanup(self.status_patch.stop)
        self.original_last = pp._preview_last.copy()
        self.addCleanup(lambda: pp._preview_last.update(self.original_last))
        pp._preview_last.update(key=None, ok=False, epoch=None, t=0.0)
        self.script = lambda p, count=None: (['_PREVIEW_SET NAME="a.gcode"'], 1)
        ns = dict(PENDING_PREVIEW=self.pending, _printer_moving=lambda: self.motion,
                  _preview_request_current=pp._preview_request_current,
                  _preview_dup_skip=pp._preview_dup_skip, _preview_script=lambda p, count=None: self.script(p, count),
                  _layer_index_cache={}, _preview_last=pp._preview_last, _spawn_job=lambda *args, **kwargs: True,
                  _preview_guard_line=pp._preview_guard_line,
                  _moonraker_gcode=lambda s, **kw: self.events.append((s, kw)) or True,
                  _preview_remember=pp._preview_remember, _preview_key=pp._preview_key)
        exec(callback_code(), ns)
        self.push = ns['push_preview']

    def request(self, name='a.gcode', nonce=1, label='select'):
        return pp._preview_request(str(self.root), str(self.root / name), label, nonce, name)

    def test_motion_defers_then_only_current_selection_is_sent(self):
        first = self.request(); self.assertIsNotNone(first)
        self.motion = True; self.push(first)
        self.assertEqual([first], self.pending); self.assertEqual([], self.events)
        self.st = status(self.root, 'b.gcode', nonce=2, epoch=2)
        second = self.request('b.gcode', 2); self.push(second)
        self.assertEqual([second], self.pending)
        self.motion = False
        self.push(first); self.assertEqual([], self.events)
        self.push(second)
        self.assertEqual(1, len(self.events))
        script, opts = self.events[0]
        self.assertEqual({'retries': 1}, opts)
        self.assertTrue(script.startswith('_PREVIEW_CONTEXT_GUARD KIND=SELECT NONCE=2 EPOCH=2 FILE="b.gcode"\n'))
        self.assertIn('FILE_PROFILE_AUTO FILE="b.gcode"', script)

    def test_cancel_same_path_new_attempt_and_aba_reject_old_request(self):
        request = self.request()
        for changed in (status(self.root, 'a.gcode', 1, 1, 'upload'),
                        status(self.root, 'a.gcode', 2, 2),
                        status(self.root, 'b.gcode', 2, 2),
                        status(self.root, 'a.gcode', 3, 3)):
            self.st = changed
            self.assertFalse(pp._preview_request_current(request))
            self.push(request)
        self.assertEqual([], self.events)

    def test_revision_alias_and_equal_basename_cannot_collide(self):
        (self.root / 'one').mkdir(); (self.root / 'two').mkdir()
        a = self.root / 'one' / 'part.gcode'; b = self.root / 'two' / 'part.gcode'
        a.write_text('G1 X1\n'); b.write_text('G1 X1\n')
        self.assertNotEqual(pp._preview_key('part.gcode', str(a)), pp._preview_key('part.gcode', str(b)))
        alias = self.root / 'alias.gcode'; alias.symlink_to(a)
        self.st = status(self.root, 'alias.gcode')
        request = self.request('alias.gcode')
        self.assertTrue(pp._preview_request_current(request))
        alias.unlink(); alias.symlink_to(b)
        self.assertFalse(pp._preview_request_current(request))
        self.st = status(self.root)
        request = self.request()
        replacement = self.root / 'new'; replacement.write_text('G1 X1\n')
        os.replace(replacement, self.root / 'a.gcode')
        self.assertFalse(pp._preview_request_current(request))

    def test_rechecks_after_scan_and_drops_if_selection_changes(self):
        request = self.request()
        def slow(path, count=None):
            self.st = status(self.root, 'b.gcode', 2, 2)
            return (['_PREVIEW_SET NAME="a.gcode"'], 1)
        self.script = slow
        self.push(request)
        self.assertEqual([], self.events)

    def test_upload_never_supplants_deferred_selection_or_newer_nonce(self):
        selection = self.request(); self.motion = True; self.push(selection)
        self.st = status(self.root, 'a.gcode', 1, 1, 'upload')
        upload = self.request('b.gcode', 1, 'upload'); self.push(upload)
        self.assertEqual([selection], self.pending)
        self.motion = False; self.st = status(self.root, 'a.gcode', 2, 2, 'upload')
        self.push(upload); self.assertEqual([], self.events)

    def test_failed_unknown_or_unready_status_refuses_and_paths_cannot_escape(self):
        request = self.request()
        for st in ({}, {'webhooks': {'state': 'ready'}},
                   dict(status(self.root), webhooks={'state': 'shutdown'})):
            self.st = st; self.assertFalse(pp._preview_request_current(request))
        with tempfile.TemporaryDirectory() as outside:
            target = Path(outside) / 'bad.gcode'; target.write_text('G1 X1\n')
            (self.root / 'outside.gcode').symlink_to(target)
            self.assertIsNone(self.request('outside.gcode'))
            self.assertIsNone(pp._preview_request(str(self.root), str(target), 'select', 1, '../bad.gcode'))

    def test_dedupe_requires_same_generation_and_revision(self):
        self.st['gcode_macro _PREVIEW'] = {'name': 'a.gcode', 'total_layers': 1}
        self.st['gcode_macro _STATE']['total_layers'] = 1
        path = str(self.root / 'a.gcode')
        pp._preview_remember('a.gcode', path, True, epoch=1)
        self.assertTrue(pp._preview_dup_skip('a.gcode', path, epoch=1))
        self.assertFalse(pp._preview_dup_skip('a.gcode', path, epoch=2))

    def test_sparse_preview_replaces_card_and_cannot_reuse_old_preset_values(self):
        r = Rig(self.root)
        applied = []
        for name in ('_SOUND_LIB', 'NOTIFY'):
            r.register(name, lambda c: None, extended=True)
        r.register('SET_OVERRIDE_VALUE', lambda c: applied.append(dict(c.get_command_parameters())), extended=True)
        r.cmd('_PREVIEW_SET NAME="old.gcode" TYPE=MARKED MATERIAL=PLA PA=0.04 FLOW_RATIO=0.9 '
              'BED=60 HOTEND=210 FAN=50 TOTAL_LAYERS=100 PLOT=1 TYPES=WALLOUTER RETRACT=fw')
        pv = r.p['gcode_macro _PREVIEW']
        self.assertEqual((0.04, 0.9, 60.0, 100, 1),
                         (pv['pa'], pv['flow_ratio'], pv['bed'], pv['total_layers'], pv['plot']))
        r.cmd('_PREVIEW_SET NAME="new.gcode" TYPE=LEGACY')
        self.assertEqual('new.gcode', pv['name'])
        self.assertEqual('LEGACY', pv['type'])
        self.assertEqual('?', pv['material'])
        self.assertEqual('', pv['types'])
        self.assertEqual('', pv['retract_style'])
        for key in ('pa', 'flow_ratio', 'bed', 'hotend', 'fan', 'total_layers', 'plot'):
            self.assertEqual(0, pv[key], key)
        r.cmd('FILE_AS_PRESET')
        self.assertEqual([], applied)
        r.cmd('_PREVIEW_SET NAME="bad.gcode" PA=nan FLOW_RATIO=inf MOVERATE=nan RETRACT_MAX=inf')
        for key in ('pa', 'flow_ratio', 'moverate', 'retract_max'):
            self.assertEqual(0.0, pv[key], key)

    def test_each_fresh_dialog_has_a_new_generation(self):
        r = Rig(self.root)
        s = r.p['gcode_macro _STATE']
        r.p['save_variables']['variables']['start_confirm'] = True
        for name in ('BASE_SDCARD_PRINT_FILE', '_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE',
                     '_UNIVERSAL_START_INTERCEPT', '_PREHEAT_SELECTED'):
            r.register(name, lambda c: None, extended=True)
        r.register('M25', lambda c: None)
        pv = r.p['gcode_macro _PREVIEW']
        for epoch in (1, 2, 3):
            s.update(mode='idle', dialog_guard=False)
            pv.update(name='old.gcode', type='PLOT', moverate=7000, plot=1, pa=0.12)
            r.cmd('SDCARD_PRINT_FILE FILENAME="a.gcode"')
            self.assertEqual(epoch, s['dialog_epoch'])
            self.assertEqual(('', '?', 0, 0), (pv['name'], pv['type'], pv['moverate'], pv['plot']))
            # Hidden old values cannot be used as a preset before a new card.
            applied = []
            r.register('SET_OVERRIDE_VALUE', lambda c: applied.append(c), extended=True)
            r.register('NOTIFY', lambda c: None, extended=True)
            r.cmd('FILE_AS_PRESET')
            self.assertEqual([], applied)

    def test_foreign_file_preview_sets_start_volumetric_flag_and_clears_old_identity(self):
        r = Rig(self.root)
        s = r.p['gcode_macro _STATE']
        s.update(file_slicer='Old', file_firmware='Old', file_volumetric=True)
        r.cmd('_FILE_INFO_RESET')
        self.assertEqual(('?', '?', False), (s['file_slicer'], s['file_firmware'], s['file_volumetric']))
        foreign = {'_RAW': '', 'TYPE': 'LEGACY', 'SLICER': 'Orca_Slicer', 'FW': 'Marlin',
                   'VOLUMETRIC': '1', 'HOTEND': '0', 'BED': '0', 'FAN': '0'}
        with patch.object(pp, '_peek_file_info', return_value=foreign), \
             patch.object(pp, '_peek_objects', return_value=[]):
            lines, _ = pp._preview_script(str(self.root / 'a.gcode'))
        r.cmd('\n'.join(lines))
        self.assertEqual(('Orca Slicer', 'Marlin', True),
                         (s['file_slicer'], s['file_firmware'], s['file_volumetric']))
        foreign = {'_RAW': '', 'TYPE': 'LEGACY', 'HOTEND': '0', 'BED': '0', 'FAN': '0'}
        with patch.object(pp, '_peek_file_info', return_value=foreign), \
             patch.object(pp, '_peek_objects', return_value=[]):
            lines, _ = pp._preview_script(str(self.root / 'b.gcode'))
        r.cmd('\n'.join(lines))
        self.assertEqual(('?', '?', False), (s['file_slicer'], s['file_firmware'], s['file_volumetric']))

    def test_transient_unavailable_status_retries_without_sending_stale_data(self):
        request=self.request()
        self.st={}
        self.push(request)
        self.assertEqual([],self.events);self.assertEqual(1,len(self.pending))
        pending=self.pending.pop();self.assertEqual(1,pending['_admission_retries'])
        self.st=status(self.root)
        self.push(pending)
        self.assertEqual(1,len(self.events))
        self.assertTrue(self.events[0][0].startswith('_PREVIEW_CONTEXT_GUARD'))

    def test_retry_bounded_and_never_overwrites_newer_pending(self):
        old=self.request();self.st={}
        for n in range(5):
            self.push(old);self.assertEqual(1,len(self.pending));old=self.pending.pop()
        self.push(old);self.assertEqual([],self.pending);self.assertEqual([],self.events)
        newer=dict(old,name='b.gcode');self.pending.append(newer)
        self.push(dict(old,_admission_retries=0))
        self.assertEqual([newer],self.pending)

    def test_restart_recovers_only_confirmed_held_selection(self):
        values={'preview_nonce':1,'preview_file':'a.gcode'}
        found=pp._preview_held_after_restart(str(self.root),values)
        self.assertEqual('a.gcode',found['name'])
        self.st=status(self.root,'b.gcode',nonce=2,epoch=2)
        self.assertIsNone(pp._preview_held_after_restart(str(self.root),values))
        self.st=status(self.root,'a.gcode',1,1,'upload')
        self.assertIsNone(pp._preview_held_after_restart(str(self.root),values))

    def test_motion_probe_treats_incomplete_status_as_moving(self):
        class Reply:
            def __init__(self, st): self.st = st
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self): return json.dumps({'result': {'status': self.st}}).encode()
        good = {'idle_timeout': {'state': 'Ready'}, 'toolhead': {'print_time': 1.0},
                'gcode_macro _STATE': {'mode': 'idle'}, 'manual_probe': {'is_active': False}}
        cases = [{}, {'idle_timeout': {'state': 'Ready'}},
                 dict(good, toolhead={}), dict(good, toolhead={'print_time': None}),
                 dict(good, toolhead={'print_time': float('nan')}),
                 dict(good, idle_timeout={'state': 'unknown'}),
                 dict(good, **{'gcode_macro _STATE': {}})]
        for st in cases:
            with self.subTest(status=st), patch('urllib.request.urlopen', return_value=Reply(st)):
                self.assertTrue(pp._printer_moving())
        with patch('urllib.request.urlopen', return_value=Reply(good)), \
             patch.object(pp, '_motion_active246d', return_value=False):
            self.assertFalse(pp._printer_moving())

    def test_klipper_guard_aborts_stale_script_before_effects(self):
        r = Rig(self.root)
        r.sd.current_file = (self.root / 'a.gcode').open('r')
        self.addCleanup(lambda: r.sd.current_file and r.sd.current_file.close())
        r.stats.filename = 'a.gcode'; r.stats.state = 'paused'
        s = r.p['gcode_macro _STATE']; s.update(mode='waiting', dialog_guard=False, dialog_epoch=7)
        r.p['save_variables']['variables'].update(preview_nonce=10, preview_file='a.gcode')
        guard = '_PREVIEW_CONTEXT_GUARD KIND=SELECT NONCE=10 EPOCH=7 FILE="a.gcode"'
        tail = '\nSET_GCODE_VARIABLE MACRO=_STATE VARIABLE=mode VALUE=\'"finished"\''
        r.cmd(guard + tail); self.assertEqual('finished', s['mode'])
        for key, value in (('nonce', 11), ('epoch', 8), ('mode', 'recovery'), ('file', 'b.gcode')):
            with self.subTest(key=key):
                s.update(mode='waiting', dialog_guard=False, dialog_epoch=7)
                r.p['save_variables']['variables'].update(preview_nonce=10, preview_file='a.gcode')
                if key == 'nonce': r.p['save_variables']['variables']['preview_nonce'] = value
                elif key == 'epoch': s['dialog_epoch'] = value
                elif key == 'mode': s['mode'] = value
                else: r.p['save_variables']['variables']['preview_file'] = value
                before = s['mode']
                with self.assertRaises(r.g.error): r.cmd(guard + tail)
                self.assertEqual(before, s['mode'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
