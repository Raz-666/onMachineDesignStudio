#!/usr/bin/env python3
"""Hermetic audio regression checks: no speaker/player required."""
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import wave
from r2_audio_synth import synthesize, RATE

ROOT = Path(__file__).resolve().parent.parent


class VoiceTests(unittest.TestCase):
    def test_pcm_envelope_and_silence(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'a.wav'
            synthesize([1500, 100, 0, 50], p)
            with wave.open(str(p)) as w:
                self.assertEqual((w.getsampwidth(), w.getnchannels(), w.getframerate()), (2, 1, RATE))
                data = w.readframes(w.getnframes())
            samples = struct.unpack('<' + 'h' * (len(data)//2), data)
            self.assertEqual(samples[0], 0)
            self.assertEqual(samples[-1], 0)
            self.assertGreater(max(samples), 5000)
            self.assertLess(max(abs(v) for v in samples), 20000)
            self.assertTrue(all(v == 0 for v in samples[2205:]))

    def test_bounds(self):
        for args in ([100], [-1, 10], [9000, 10], [100, 5001], [100, 5000, 100, 5000]):
            with self.assertRaises(ValueError):
                synthesize(args, '/unused')

    def test_kiauh_argv_and_quoted_argument(self):
        with tempfile.TemporaryDirectory() as d:
            player = Path(d) / 'aplay'
            player.write_text('#!/bin/sh\nexit "${TEST_PLAYER_RC:-0}"\n')
            player.chmod(0o755)
            env = dict(os.environ, PATH=d + ':' + os.environ['PATH'])
            for args in (['1500 100'], ['1500', '100'], ['klinke', '1500', '100']):
                env['R2_AUDIO_KLINKE_DEVICE'] = 'fake-device'
                result = subprocess.run(['bash', str(ROOT/'tools/r2_audio_play.sh'), *args], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
                self.assertIn('played 2 values', result.stdout)
            env['TEST_PLAYER_RC'] = '1'
            result = subprocess.run(['bash', str(ROOT/'tools/r2_audio_play.sh'), 'klinke', '1500', '100'], env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)

    def test_audio_does_not_require_writable_installed_source_tree(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            package = root / 'package'
            package.mkdir()
            for name in ('r2_audio_play.sh', 'r2_audio_synth.py', 'r2_voice_library.py'):
                shutil.copy(ROOT / 'tools' / name, package / name)
            # Old implementation required this path to be a writable directory.
            (package / '.audio_cache').write_text('not a directory')
            player = root / 'aplay'
            player.write_text('#!/bin/sh\nexit 0\n')
            player.chmod(0o755)
            scratch = root / 'scratch'
            scratch.mkdir()
            env = dict(os.environ, PATH=d + ':' + os.environ['PATH'], TMPDIR=str(scratch),
                       R2_AUDIO_HDMI_DEVICE='test-hdmi')
            result = subprocess.run(['bash', str(package / 'r2_audio_play.sh'),
                                     'hdmi', 'voice', 'r2_done'], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(list(scratch.iterdir()), [])

    def test_html_diagnostic_fails_without_changes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'module.py';p.write_text('\n'*8+'<!DOCTYPE html>')
            result = subprocess.run(['python3', str(ROOT/'tools/diag_shell_command.py'), d, '--module', str(p)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('saved HTML', result.stdout)
            self.assertEqual(p.read_text(), '\n'*8+'<!DOCTYPE html>')

    def test_phrase_host_grouping_and_beeper_retention(self):
        from test_calibration_and_pause_guards import load_macro, render_gcode
        body = load_macro('macros/02_sounds.cfg', 'gcode_macro _SOUND_LIB')
        printer = {'save_variables': {'variables': {'audio_source': 'klinke'}},
                   'configfile': {'settings': {'gcode_shell_command r2_audio_play': {}}},
                   'gcode_macro _STATE': {'mode': 'idle'}}
        params = {'TUNE': '1000:50,0:30,1500:100'}
        result = render_gcode(body, printer, params)
        self.assertEqual(result, ['RUN_SHELL_COMMAND CMD=R2_AUDIO_PLAY PARAMS="klinke 1000 50 0 30 1500 100"'])
        printer['save_variables']['variables']['audio_source'] = 'beep'
        result = render_gcode(body, printer, params)
        self.assertEqual(sum(line.startswith('M300') for line in result), 2)
        self.assertTrue(any(line.startswith('G4 P30') for line in result))

    def test_status_keys_lowercase(self):
        for path, key in [('macros/02_sounds.cfg', 'r2_audio_play'), ('macros/13_system.cfg', 'r2_persist')]:
            self.assertIn("'gcode_shell_command " + key + "' in printer.configfile.settings", (ROOT/path).read_text())


if __name__ == '__main__':
    unittest.main()
