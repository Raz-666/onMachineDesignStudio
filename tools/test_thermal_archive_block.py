#!/usr/bin/env python3
"""Thermal priority and revision recovery via real parser; no physical devices."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from r2_job_service import OriginalArchive
from test_release43_flow_sd import Rig, ENV

ROOT = Path(__file__).resolve().parents[1]


class ThermalPriority(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.r = Rig(self.tmp.name)
        self.r.register('NOTIFY', lambda command: None, extended=True)
        self.r.register('_SYNC_OV_FEAT', lambda command: None, extended=True)
        self.s = self.r.p['gcode_macro _STATE']
        self.s['mode'] = 'printing'; self.s['layer'] = 1
        self.r.stats.state = 'printing'; self.r.stats.filename = 'normal.gcode'
        self.r.p['configfile']['settings']['extruder']['max_temp'] = 260
        self.r.p['configfile']['settings']['heater_bed'] = {'max_temp': 120}
        self.r.p['extruder']['target'] = 200
        self.r.p['heater_bed']['target'] = 60
        for name, heater in [('M99104','extruder'), ('M99109','extruder'),
                             ('M99140','heater_bed'), ('M99190','heater_bed')]:
            def native(command, n=name, h=heater):
                d = command.get_command_parameters()
                self.r.events.append((n, dict(d)))
                if 'S' in d:
                    self.r.p[h]['target'] = float(d['S'])
            self.r.register(name, native)

    def test_live_beats_file_and_profile_in_both_modes_and_zero_wins(self):
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=220\nSET_LIVE_BED_TEMP T=70')
        self.assertEqual(220, self.s['live_hotend_temp'])
        self.assertEqual(70, self.s['live_bed_temp'])
        for sliced in (False, True):
            self.s['ignore_overrides'] = sliced
            self.s['layer'] = 3
            for hot in ('M104 S195', 'M109 S198'):
                self.r.cmd(hot); self.assertEqual(220, self.r.p['extruder']['target'])
            for bed in ('M140 S50', 'M190 S55'):
                self.r.cmd(bed); self.assertEqual(70, self.r.p['heater_bed']['target'])
        self.r.cmd('M104 S0\nM140 S0')
        self.assertEqual(0, self.r.p['extruder']['target'])
        self.assertEqual(0, self.r.p['heater_bed']['target'])
        self.assertEqual(-1, self.s['live_hotend_temp']); self.assertEqual(-1, self.s['live_bed_temp'])

    def test_blocking_zero_commands_clear_pins_and_stale_mode_is_not_enough(self):
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=220\nSET_LIVE_BED_TEMP T=70')
        self.r.cmd('M109 S0\nM190 S0')
        self.assertEqual((-1,-1), (self.s['live_hotend_temp'], self.s['live_bed_temp']))
        self.assertEqual((0,0), (self.r.p['extruder']['target'], self.r.p['heater_bed']['target']))
        self.s.update(live_hotend_temp=220, live_bed_temp=70)
        self.r.stats.state = 'error'
        self.r.cmd('M104 S180\nM140 S45')
        self.assertEqual((180,45), (self.r.p['extruder']['target'], self.r.p['heater_bed']['target']))

    def test_layer_transition_respects_live_and_cannot_reheat_off_heater(self):
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=220\nSET_LIVE_BED_TEMP T=70')
        # Simulate an external target change while active: layer 2 selects LIVE.
        self.r.p['extruder']['target'] = 205; self.r.p['heater_bed']['target'] = 65
        self.r.cmd('LAYER_MARK')
        self.assertEqual(220, self.r.p['extruder']['target'])
        self.assertEqual(70, self.r.p['heater_bed']['target'])
        # A safety shutdown must not be undone by automatic layer logic.
        self.s['layer'] = 1
        self.r.p['extruder']['target'] = 0; self.r.p['heater_bed']['target'] = 0
        self.r.cmd('LAYER_MARK')
        self.assertEqual(0, self.r.p['extruder']['target'])
        self.assertEqual(0, self.r.p['heater_bed']['target'])

    def test_release_does_not_heat_and_bed_off_never_saves_zero(self):
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=220\nSET_LIVE_BED_TEMP T=70')
        before = dict(self.r.p['save_variables']['variables'])
        self.r.cmd('RELEASE_LIVE_TEMP FIELD=ALL')
        self.assertEqual((220,70), (self.r.p['extruder']['target'],self.r.p['heater_bed']['target']))
        self.assertEqual(before, self.r.p['save_variables']['variables'])
        self.r.cmd('SET_LIVE_BED_TEMP T=0')
        self.assertEqual(0, self.r.p['heater_bed']['target'])
        self.assertEqual(before, self.r.p['save_variables']['variables'])
        self.assertEqual(-1, self.s['live_bed_temp'])

    def test_pins_are_job_scoped_and_reset_does_not_reheat(self):
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=220\nSET_LIVE_BED_TEMP T=70')
        self.r.p['extruder']['target'] = 0; self.r.p['heater_bed']['target'] = 0
        self.r.cmd('_LIVE_RESET')
        self.assertEqual((-1,-1), (self.s['live_hotend_temp'], self.s['live_bed_temp']))
        self.assertEqual((0,0), (self.r.p['extruder']['target'], self.r.p['heater_bed']['target']))

    def test_invalid_and_sealed_sd_are_inert(self):
        before = dict(self.r.p['save_variables']['variables'])
        for command in ('SET_LIVE_HOTEND_TEMP T=nan', 'SET_LIVE_HOTEND_TEMP T=261',
                        'SET_LIVE_BED_TEMP T=inf', 'SET_LIVE_BED_TEMP T=121'):
            self.r.cmd(command)
        self.r.stats.filename = 'Temp/Temp-V01.gcode'
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=220\nSET_LIVE_BED_TEMP T=70\nRELEASE_LIVE_TEMP FIELD=ALL')
        self.assertEqual((-1,-1), (self.s['live_hotend_temp'], self.s['live_bed_temp']))
        self.assertEqual((200,60), (self.r.p['extruder']['target'], self.r.p['heater_bed']['target']))
        self.assertEqual(before, self.r.p['save_variables']['variables'])

    def test_native_failure_does_not_arm_or_save(self):
        before = dict(self.r.p['save_variables']['variables'])
        def fail(command): raise self.r.g.error('injected failure')
        self.r.register('SET_HEATER_TEMPERATURE', fail, extended=True)
        with self.assertRaises(Exception): self.r.cmd('SET_LIVE_HOTEND_TEMP T=220')
        self.assertEqual(-1, self.s['live_hotend_temp'])
        self.assertEqual(before, self.r.p['save_variables']['variables'])

    def test_unchanged_slider_does_not_arm(self):
        self.r.cmd('SET_LIVE_HOTEND_TEMP T=200\nSET_LIVE_BED_TEMP T=60')
        self.assertEqual((-1,-1), (self.s['live_hotend_temp'], self.s['live_bed_temp']))

    def test_z_tracking_and_sequential_template_respect_off_and_live(self):
        # Render the actual delayed macro against explicit, inert status snapshots.
        self.r.sync()
        p = deepcopy(self.r.p)
        p['print_stats']['state'] = 'printing'
        st = p['gcode_macro _STATE']
        st.update(mode='printing', layer=2, layer_marks=True, layer_z_max=3.0,
                  live_hotend_temp=220, live_bed_temp=70)
        p['gcode_move']['gcode_position']['z'] = 0.2
        p['extruder']['target'] = 0; p['heater_bed']['target'] = 0
        body = self.r.cfg.get('delayed_gcode _STATE_WATCHER', 'gcode')
        body = '\n'.join(line.split('#',1)[0].split(';',1)[0] for line in body.splitlines())
        output = ENV.from_string(body).render(printer=p, params={})
        self.assertNotIn('SET_HEATER_TEMPERATURE HEATER=extruder', output)
        self.assertNotIn('SET_HEATER_TEMPERATURE HEATER=heater_bed', output)
        p['extruder']['target'] = 200; p['heater_bed']['target'] = 60
        output = ENV.from_string(body).render(printer=p, params={})
        self.assertIn('HEATER=extruder TARGET=220', output)
        self.assertIn('HEATER=heater_bed TARGET=70', output)


class ArchiveRevisions(unittest.TestCase):
    def test_revisions_survive_reused_name_and_restore_by_hash(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source = root / 'one.gcode'; source.write_bytes(b'first')
            a = OriginalArchive(root); first = a.preserve(source, record_revision=True)
            source.write_bytes(b'second')
            second = a.preserve(source, record_revision=True)
            a.preserve(source, record_revision=True)
            self.assertNotEqual(first['sha256'], second['sha256'])
            self.assertEqual(1, len(a.list_entries()['one.gcode']['revisions']))
            a.restore('one.gcode', 'first-copy.gcode', no_replace=True)
            a.restore('one.gcode', 'second-copy.gcode', sha256=second['sha256'], no_replace=True)
            self.assertEqual(b'first', (root / 'first-copy.gcode').read_bytes())
            self.assertEqual(b'second', (root / 'second-copy.gcode').read_bytes())
            with self.assertRaises(FileExistsError):
                a.restore('one.gcode', 'second-copy.gcode', no_replace=True)
            self.assertEqual(b'second', (root / 'second-copy.gcode').read_bytes())
            self.assertTrue(a.verify()['ok'])
            (a.blobs_dir / second['blob']).write_bytes(b'corrupt')
            self.assertFalse(a.verify()['ok'])
            with self.assertRaises(ValueError):
                a.restore('one.gcode', 'never-created.gcode', sha256=second['sha256'], no_replace=True)
            self.assertFalse((root / 'never-created.gcode').exists())

    def test_manifest_rejects_bad_duplicate_and_missing_revisions(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); source = root / 'one.gcode'; source.write_bytes(b'first')
            a = OriginalArchive(root); a.preserve(source, record_revision=True)
            source.write_bytes(b'second'); second = a.preserve(source, record_revision=True)
            manifest = json.loads(a.manifest_path.read_text())
            broken = deepcopy(manifest); broken['entries']['one.gcode']['revisions'].append(second)
            a.manifest_path.write_text(json.dumps(broken))
            with self.assertRaises(ValueError): a.list_entries()
            a.manifest_path.write_text(json.dumps(manifest))
            (a.blobs_dir / second['blob']).unlink()
            with self.assertRaises(FileNotFoundError): a.preserve(source, record_revision=True)
            self.assertEqual(b'second', source.read_bytes())

    def test_cli_requires_confirmation_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); (root / 'a.gcode').write_text('original')
            a = OriginalArchive(root); a.preserve('a.gcode', record_revision=True)
            script = str(ROOT / 'tools/r2_archive.py')
            base = [sys.executable, script, '--root', td, 'restore', '--file', 'a.gcode', '--to', 'copy.gcode']
            self.assertNotEqual(0, subprocess.run(base, capture_output=True).returncode)
            self.assertFalse((root / 'copy.gcode').exists())
            cmd = base + ['--confirm-printer-and-writers-stopped']
            self.assertEqual(0, subprocess.run(cmd, capture_output=True).returncode)
            (root / 'copy.gcode').write_text('keep')
            self.assertNotEqual(0, subprocess.run(cmd, capture_output=True).returncode)
            self.assertEqual('keep', (root / 'copy.gcode').read_text())


if __name__ == '__main__':
    unittest.main()
