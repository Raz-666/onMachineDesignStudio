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

    def test_named_voice_phrases_are_longer_without_delaying_alert_start(self):
        from r2_voice_library import PHRASES, phrase_tokens
        for name in ('r2_heating','r2_hot','r2_leveling','r2_leveled','r2_pid',
                     'r2_printing','r2_pause','r2_resume','r2_filament','r2_alarm',
                     'r2_error','r2_notice','r2_gen'):
            for i, phrase in enumerate(PHRASES[name]):
                with self.subTest(name=name,variant=i):
                    self.assertGreaterEqual(sum(d for _,d in phrase), 1000)
                    self.assertLess(sum(d for _,d in phrase), 5000)
                    self.assertGreater(phrase[0][0],0)
                    self.assertEqual([v for p in phrase for v in p],phrase_tokens(name,i))
        self.assertLess(sum(d for _,d in PHRASES['r2_click'][0]),100)
        self.assertLess(sum(d for _,d in PHRASES['r2_confirm'][0]),250)

    def test_named_cli_uses_character_synthesis_and_valid_pcm(self):
        from r2_voice_library import phrase_tokens
        with tempfile.TemporaryDirectory() as d:
            actual=Path(d)/'actual.wav';expected=Path(d)/'expected.wav';old=Path(d)/'old.wav'
            # r2_heating has a single variant, so output is deterministic.
            result=subprocess.run(['python3',str(ROOT/'tools/r2_audio_synth.py'),str(actual),
                                   'voice','r2_heating'],capture_output=True,text=True)
            self.assertEqual(0,result.returncode,result.stderr)
            tokens=phrase_tokens('r2_heating',0)
            synthesize(tokens,expected,character=True);synthesize(tokens,old)
            self.assertEqual(expected.read_bytes(),actual.read_bytes())
            self.assertNotEqual(old.read_bytes(),actual.read_bytes())
            with wave.open(str(actual)) as w:
                self.assertEqual((1,2,RATE),(w.getnchannels(),w.getsampwidth(),w.getframerate()))
                frames=w.readframes(w.getnframes())
            samples=struct.unpack('<'+'h'*(len(frames)//2),frames)
            self.assertGreater(max(samples),5000)
            self.assertLess(max(abs(s) for s in samples),20000)
            self.assertEqual(0,samples[0]);self.assertEqual(0,samples[-1])

    def test_cached_wavs_match_reproducible_synth_and_fallback(self):
        from unittest.mock import patch
        from r2_voice_library import PHRASES, phrase_tokens
        from r2_audio_synth import render_named
        from r2_audio_build import build
        import hashlib, json
        expected_names={('%s-%d%s.wav' % (name,index,'-theme' if theme else ''))
                        for name,choices in PHRASES.items() for index in range(len(choices))
                        for theme in ((False,True) if name=='r2_start' else (False,))}
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/'cache';out=Path(d)/'out.wav';expected=Path(d)/'expected.wav'
            self.assertEqual(len(expected_names),len(build(cache)))
            manifest=json.loads((cache/'manifest.json').read_text())
            self.assertEqual(expected_names,set(manifest['files']))
            self.assertEqual(('r2-robot-audio/1',22050,1,16),
                             (manifest['schema'],manifest['rate'],manifest['channels'],manifest['bits']))
            with patch('r2_audio_synth.cache_directory',return_value=cache):
                for name, choices in PHRASES.items():
                    for index in range(len(choices)):
                        for theme in ((False,True) if name=='r2_start' else (False,)):
                            with self.subTest(name=name,index=index,theme=theme):
                                asset=cache/('%s-%d%s.wav' % (name,index,'-theme' if theme else ''))
                                synthesize(phrase_tokens(name,index,theme),expected,character=True)
                                self.assertEqual(expected.read_bytes(),asset.read_bytes())
                                self.assertEqual(manifest['files'][asset.name],hashlib.sha256(asset.read_bytes()).hexdigest())
                                render_named(name,out,variant=index,theme=theme)
                                self.assertEqual(expected.read_bytes(),out.read_bytes())
                asset=cache/'r2_heating-0.wav';asset.write_bytes(b'damaged')
                render_named('r2_heating',out,variant=0)
                synthesize(phrase_tokens('r2_heating',0),expected,character=True)
                self.assertEqual(expected.read_bytes(),out.read_bytes())
                with self.assertRaisesRegex(ValueError,'exists and differs'):build(cache)
                self.assertEqual(b'damaged',asset.read_bytes())
                with self.assertRaises(ValueError):render_named('../outside',out)

    def test_cache_missing_invalid_and_unsafe_entries_fall_back(self):
        from unittest.mock import patch
        from r2_audio_synth import render_named
        from r2_voice_library import phrase_tokens
        import hashlib, json
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); cache=root/'cache';cache.mkdir()
            out=root/'out.wav';expected=root/'expected.wav'
            synthesize(phrase_tokens('r2_heating',0),expected,character=True)
            wav=cache/'r2_heating-0.wav';manifest=cache/'manifest.json'
            valid=expected.read_bytes()
            with patch('r2_audio_synth.cache_directory',return_value=cache):
                # An interrupted build, malformed/oversized receipt, oversized
                # WAV, symlinks and nonregular files must all take the same
                # deterministic cold path without blocking or reading unbounded data.
                cases=('missing','partial','bad_json','large_manifest','large_wav','symlink','fifo')
                for case in cases:
                    with self.subTest(case=case):
                        wav.unlink(missing_ok=True);manifest.unlink(missing_ok=True)
                        if case != 'missing':
                            wav.write_bytes(valid)
                            manifest.write_text(json.dumps({'schema':'r2-robot-audio/1',
                                'files':{wav.name:hashlib.sha256(valid).hexdigest()}}))
                        if case == 'partial': manifest.unlink()
                        elif case == 'bad_json': manifest.write_bytes(b'{')
                        elif case == 'large_manifest': manifest.write_bytes(b' '*65537)
                        elif case == 'large_wav': wav.write_bytes(b'X'*(RATE*16+45))
                        elif case == 'symlink':
                            wav.unlink();wav.symlink_to(expected)
                        elif case == 'fifo':
                            wav.unlink();os.mkfifo(wav)
                        render_named('r2_heating',out,variant=0)
                        self.assertEqual(valid,out.read_bytes())

    def test_interrupted_cache_build_never_publishes_partial_manifest(self):
        from unittest.mock import patch
        import r2_audio_build as builder
        from r2_voice_library import PHRASES
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/'cache'; real_link=os.link; calls=[]
            def fail_second(source,dest,**kwargs):
                calls.append(dest)
                if len(calls)==2: raise OSError('simulated interruption')
                return real_link(source,dest,**kwargs)
            with patch.object(builder,'PHRASES',{'r2_click':PHRASES['r2_click'],
                                                 'r2_confirm':PHRASES['r2_confirm']}):
                with patch.object(builder.os,'link',side_effect=fail_second):
                    with self.assertRaisesRegex(OSError,'interruption'):builder.build(cache)
                self.assertFalse((cache/'manifest.json').exists())
                self.assertFalse(any(p.name.startswith('.r2-audio-') for p in cache.iterdir()))
                count=sum(len(PHRASES[name]) for name in ('r2_click','r2_confirm'))
                self.assertEqual(count,len(builder.build(cache)))
                self.assertTrue((cache/'manifest.json').is_file())
                self.assertEqual(count,len(builder.build(cache)))

    def test_concurrent_cache_builds_publish_identical_complete_files(self):
        from concurrent.futures import ThreadPoolExecutor
        from unittest.mock import patch
        import json
        import r2_audio_build as builder
        from r2_voice_library import PHRASES
        with tempfile.TemporaryDirectory() as d:
            cache=Path(d)/'cache'
            with patch.object(builder,'PHRASES',{'r2_click':PHRASES['r2_click']}):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    outputs=list(pool.map(lambda _:builder.build(cache),range(2)))
            self.assertEqual(outputs[0],outputs[1])
            receipt=json.loads((cache/'manifest.json').read_text())
            self.assertEqual({p.name for p in outputs[0]},set(receipt['files']))
            self.assertTrue(all(p.is_file() for p in outputs[0]))
            self.assertFalse(any(p.name.startswith('.r2-audio-') for p in cache.iterdir()))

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
