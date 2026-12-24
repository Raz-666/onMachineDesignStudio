#!/usr/bin/env python3
"""Migration contracts for the canonical engine and its legacy entry point."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class UnifiedPostprocessor(unittest.TestCase):
    def test_legacy_module_executes_canonical_code_and_preserves_private_patches(self):
        stable = load('unified_stable_test', 'r2_postproc.py')
        legacy = load('unified_legacy_test', 'r2_postproc_next.py')
        self.assertEqual(Path(stable.process.__code__.co_filename), TOOLS / 'r2_postproc.py')
        self.assertEqual(Path(legacy.process.__code__.co_filename), TOOLS / 'r2_postproc.py')
        self.assertEqual(stable.POSTPROC_RELEASE, legacy.POSTPROC_RELEASE)
        self.assertIsNot(stable._JOB_STATE, legacy._JOB_STATE)
        with patch.object(legacy, '_moonraker_status', return_value={'test': 1}):
            self.assertEqual({'test': 1}, legacy._moonraker_status())
            self.assertIsNot(legacy._moonraker_status, stable._moonraker_status)
            self.assertIs(legacy._preview_dup_skip.__globals__['_moonraker_status'],
                          legacy._moonraker_status)

    def test_old_flags_settings_and_environment_never_redirect_watch(self):
        for filename in ('r2_postproc.py', 'r2_postproc_next.py'):
            engine = load('unified_watch_' + filename, filename)
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root / 'gcodes').mkdir()
                (root / 'variables.cfg').write_text("[Variables]\npp_engine = 'next'\n")
                for opt in ('--engine=next', '--engine=stable', '--engine=experimental'):
                    with patch.object(engine, 'watch') as watch, \
                         patch.dict(os.environ, {'R2_PP_ENGINE_ACTIVE': 'next'}), \
                         patch.object(sys, 'argv', [filename, '--watch', str(root / 'gcodes'), '--once', opt]), \
                         contextlib.redirect_stdout(io.StringIO()) as output:
                        engine.main()
                    watch.assert_called_once_with(str(root / 'gcodes'), once=True)
                    self.assertIn('legacy engine option ignored', output.getvalue())

    def test_both_cli_paths_process_same_dry_run_without_modifying_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'sample.gcode'
            raw = b';FLAVOR:Marlin\n;LAYER:0\nG90\nG1 X1 Y1 E1\n'
            path.write_bytes(raw)
            outputs = []
            for filename in ('r2_postproc.py', 'r2_postproc_next.py'):
                run = subprocess.run([sys.executable, str(TOOLS / filename), str(path), '--dry-run'],
                                     capture_output=True, text=True, timeout=30)
                self.assertEqual(0, run.returncode, run.stderr)
                self.assertEqual(raw, path.read_bytes())
                outputs.append((run.stdout, run.stderr))
            self.assertEqual(outputs[0], outputs[1])

    def test_legacy_entry_fails_closed_if_canonical_file_missing(self):
        with tempfile.TemporaryDirectory() as d:
            entry = Path(d) / 'r2_postproc_next.py'
            entry.write_bytes((TOOLS / entry.name).read_bytes())
            run = subprocess.run([sys.executable, str(entry), '--file-check', d],
                                 capture_output=True, text=True, timeout=10)
            self.assertNotEqual(0, run.returncode)
            self.assertIn('r2_postproc.py', run.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
