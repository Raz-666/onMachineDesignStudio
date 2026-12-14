#!/usr/bin/env python3
"""Offline path/alias checks for the actual watcher file-fix callback.

No watcher or real printer is started. Fakes replace status, transport and
rewrite operations. Concurrent non-cooperating filesystem changes are outside
these checks; path validation is not a filesystem sandbox.
"""
import ast
from functools import lru_cache
import os
from pathlib import Path
import tempfile
import threading
import unittest

import r2_postproc as pp


@lru_cache(maxsize=1)
def file_fix_code():
    tree = ast.parse((Path(__file__).parent / 'r2_postproc.py').read_text())
    watch = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
    names = ('_take_aux', '_release_aux', '_file_fix_inline', 'file_fix')
    funcs = [next(n for n in watch.body if isinstance(n, ast.FunctionDef) and n.name == name) for name in names]
    module = ast.fix_missing_locations(ast.Module(body=funcs, type_ignores=[]))
    return compile(module, '<actual file_fix>', 'exec')


def isolated_file_fix(namespace):
    exec(file_fix_code(), namespace)
    return namespace['file_fix']


def idle_status():
    return {'webhooks': {'state': 'ready'}, 'print_stats': {'state': 'standby'},
            'gcode_macro _STATE': {'mode': 'idle'},
            'gcode_macro _FLOW_SD': {'active': False, 'abort_pending': False, 'cleanup_pending': False},
            'virtual_sdcard': {'is_active': False, 'file_path': None, 'file_position': 0, 'file_size': 0},
            'pause_resume': {'is_paused': False}, 'save_variables': {'variables': {'gen_busy': 0}}}


class FileFixPaths(unittest.TestCase):
    def callback(self, root, status=None, moving=False):
        events, sends, done = [], [], []
        def rewrite(path, cap):
            # Model an atomic fixer: replacing an alias directly would destroy
            # that alias; replacing its resolved target preserves it.
            target = Path(path)
            tmp = target.with_name(target.name + '.tmp')
            tmp.write_bytes(b'fixed')
            os.replace(tmp, target)
            events.append(str(target))
            return (1, 14.)
        ns = dict(os=os, directory=str(root), rv={}, FIX_DONE=done,
                  _JOB_STATE={'lock': threading.Lock(), 'busy': False, 'aux_busy': False},
                  _file_fix_target=pp._file_fix_target, _file_fix_idle_snapshot=pp._file_fix_idle_snapshot,
                  _file_fix_source_allowed=pp._file_fix_source_allowed,
                  _moonraker_status=lambda **kw: idle_status() if status is None else status,
                  _printer_moving=lambda: moving,
                  _moonraker_gcode=lambda text: sends.append(text) or True,
                  _flowcap_fix_file=rewrite, _patch_info_kv=lambda *a: None,
                  _preview_script=lambda p: ([], 0))
        return isolated_file_fix(ns), events, sends, done

    def test_root_alias_fixes_actual_target_not_the_link(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); (root / 'sub').mkdir()
            target = root / 'sub' / 'part.gcode'; target.write_bytes(b'original')
            alias = root / 'part.gcode'; alias.symlink_to('sub/part.gcode')
            fix, events, sends, done = self.callback(root)
            fix('flowcap', 'part.gcode')
            self.assertEqual([str(target)], events)
            self.assertEqual(b'fixed', target.read_bytes())
            self.assertTrue(alias.is_symlink())
            self.assertEqual(b'fixed', alias.read_bytes())
            self.assertEqual(['part.gcode'], done)
            from r2_job_service import OriginalArchive
            archive = OriginalArchive(root)
            archive.restore('sub/part.gcode', 'restored.gcode')
            self.assertEqual(b'original', (root / 'restored.gcode').read_bytes())

    def test_reupload_same_name_has_separate_restore_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source = root / 'part.gcode'; source.write_bytes(b'first')
            fix, events, sends, done = self.callback(root)
            fix('flowcap', 'part.gcode')
            source.write_bytes(b'second')
            fix('flowcap', 'part.gcode')
            from r2_job_service import OriginalArchive
            archive = OriginalArchive(root)
            info = archive.list_entries()['part.gcode']
            self.assertEqual(1, len(info['revisions']))
            archive.restore('part.gcode', 'old.gcode', no_replace=True)
            archive.restore('part.gcode', 'new.gcode', sha256=info['revisions'][0]['sha256'], no_replace=True)
            self.assertEqual(b'first', (root / 'old.gcode').read_bytes())
            self.assertEqual(b'second', (root / 'new.gcode').read_bytes())

    def test_archive_failure_stops_fix(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source = root / 'part.gcode'; source.write_bytes(b'original')
            from r2_job_service import OriginalArchive
            archive = OriginalArchive(root); entry = archive.preserve(source)
            (archive.blobs_dir / entry['blob']).unlink()
            fix, events, sends, done = self.callback(root)
            fix('flowcap', 'part.gcode')
            self.assertEqual(b'original', source.read_bytes())
            self.assertEqual([], events); self.assertEqual([], done)
            self.assertTrue(any('File fix ERROR' in msg for msg in sends))

    def test_unknown_busy_loaded_calibrating_or_moving_never_rewrites(self):
        cases = [{}, {'print_stats': {'state': 'standby'}}]
        mutations = [
            ('webhooks', 'state', 'shutdown'),
            *[('gcode_macro _STATE', 'mode', mode) for mode in ('waiting', 'homing', 'starting', 'printing', 'paused', 'finished')],
            *[('print_stats', 'state', state) for state in ('printing', 'paused', 'error')],
            ('virtual_sdcard', 'file_path', '/loaded.gcode'), ('virtual_sdcard', 'is_active', True),
            ('virtual_sdcard', 'file_position', 1), ('virtual_sdcard', 'file_size', 2),
            ('pause_resume', 'is_paused', True),
            *[('gcode_macro _FLOW_SD', key, True) for key in ('active', 'abort_pending', 'cleanup_pending')],
        ]
        for section, field, value in mutations:
            status = idle_status(); status[section][field] = value; cases.append(status)
        for section in idle_status():
            status = idle_status(); del status[section]; cases.append(status)
        status = idle_status(); del status['virtual_sdcard']['file_path']; cases.append(status)
        status = idle_status(); status['virtual_sdcard']['is_active'] = 0; cases.append(status)
        for value in (1, True, '0', None):
            status = idle_status(); status['save_variables']['variables']['gen_busy'] = value; cases.append(status)
        status = idle_status(); del status['save_variables']['variables']['gen_busy']; cases.append(status)
        for status in cases:
            with self.subTest(status=status), tempfile.TemporaryDirectory() as td:
                root = Path(td); file = root / 'part.gcode'; file.write_bytes(b'original')
                fix, events, sends, done = self.callback(root, status=status)
                fix('flowcap', 'part.gcode')
                self.assertEqual([], events); self.assertEqual([], done)
                self.assertEqual(b'original', file.read_bytes())
                self.assertTrue(any('idle state not confirmed' in s for s in sends))
                self.assertFalse(any('gen_busy VALUE=1' in s for s in sends))
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); file = root / 'part.gcode'; file.write_bytes(b'original')
            fix, events, _, done = self.callback(root, moving=True)
            fix('flowcap', 'part.gcode')
            self.assertEqual([], events); self.assertEqual([], done)
            self.assertEqual(b'original', file.read_bytes())

    def test_known_sealed_calibration_and_data_exports_are_not_rewritten(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); fix, events, sends, done = self.callback(root)
            samples = [(tool.lower() + '.gcode', ('; R2 %s SD schema=1\nG1 X1\n' % tool).encode())
                       for tool in ('FLOW', 'SMOOTH', 'PA', 'RETRACT', 'TEMP', 'IRON')]
            samples += [('model.stl.gcode', b'\xff\x00binary'), ('model.obj.gcode', b'v 0 0 0\n')]
            for filename, data in samples:
                with self.subTest(filename=filename):
                    file = root / filename; file.write_bytes(data)
                    fix('flowcap', filename)
                    self.assertEqual(data, file.read_bytes())
                    self.assertEqual([], events); self.assertEqual([], done)
                    self.assertIn('calibration file or unreadable source', sends[-1])

    def test_source_read_failure_denies(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); file = root / 'part.gcode'; file.write_bytes(b'original')
            fix, events, sends, done = self.callback(root)
            from unittest.mock import patch
            with patch('builtins.open', side_effect=OSError('injected read failure')):
                fix('flowcap', 'part.gcode')
            self.assertEqual(b'original', file.read_bytes())
            self.assertEqual([], events); self.assertEqual([], done)
            self.assertIn('unreadable source', sends[-1])

    def test_unacknowledged_or_failed_busy_flag_does_not_rewrite_or_clear(self):
        for failure in ('false', 'exception'):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                root = Path(td); file = root / 'part.gcode'; file.write_bytes(b'original')
                fix, events, _, done = self.callback(root)
                sends = []
                def send(text):
                    sends.append(text)
                    if failure == 'exception':
                        raise OSError('injected lost reply')
                    return False
                fix.__globals__['_moonraker_gcode'] = send
                fix('flowcap', 'part.gcode')
                self.assertEqual([], events); self.assertEqual([], done)
                self.assertEqual(b'original', file.read_bytes())
                self.assertEqual(1, len(sends))
                self.assertIn('gen_busy VALUE=1', sends[0])
                self.assertNotIn('gen_busy VALUE=0', sends[0])

    def test_status_or_motion_exception_fails_closed(self):
        for failing in ('_moonraker_status', '_printer_moving'):
            with self.subTest(failing=failing), tempfile.TemporaryDirectory() as td:
                root = Path(td); file = root / 'part.gcode'; file.write_bytes(b'original')
                fix, events, sends, done = self.callback(root)
                def fail(*args, **kwargs):
                    raise OSError('injected status failure')
                fix.__globals__[failing] = fail
                fix('flowcap', 'part.gcode')
                self.assertEqual([], events); self.assertEqual([], done)
                self.assertEqual(b'original', file.read_bytes())
                self.assertTrue(any('idle state not confirmed' in s for s in sends))

    def test_nested_and_leading_slash_remain_usable(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); (root / 'sub').mkdir()
            target = root / 'sub' / 'part.gcode'; target.write_bytes(b'original')
            fix, events, _, _ = self.callback(root)
            fix('flowcap', '/sub/part.gcode')
            self.assertEqual([str(target)], events)
            self.assertEqual(b'fixed', target.read_bytes())

    def test_traversal_external_symlinks_and_command_text_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td); root = base / 'root'; root.mkdir()
            outside = base / 'outside.gcode'; outside.write_bytes(b'outside')
            (root / 'escape.gcode').symlink_to(outside)
            (root / 'outside-dir').symlink_to(base, target_is_directory=True)
            fix, events, sends, done = self.callback(root)
            for name in ('../outside.gcode', 'sub/../../outside.gcode',
                         'escape.gcode', 'outside-dir/outside.gcode',
                         'bad.gcode\nM24', 'bad"name.gcode', 'bad;name.gcode',
                         'bad\\name.gcode', '/'):
                with self.subTest(name=name):
                    fix('flowcap', name)
                    self.assertEqual([], events)
                    self.assertEqual([], done)
                    self.assertIn('invalid path', sends[-1])
            self.assertEqual(b'outside', outside.read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
