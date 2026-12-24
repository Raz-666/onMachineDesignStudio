#!/usr/bin/env python3
"""Offline release .31 edge cases; no printer or installed config is touched."""
import ast
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
from test_calibration_and_pause_guards import load_macro, render_gcode

ROOT = Path(__file__).resolve().parents[1]


def nested_function(name, namespace):
    """Compile a real watcher callback in isolation, with observable I/O doubles."""
    tree = ast.parse((ROOT / 'tools/r2_postproc.py').read_text())
    node = next(n for n in ast.walk(tree)
                if isinstance(n, ast.FunctionDef) and n.name == name)
    # Its production defaults capture the current job. Tests pass explicit args.
    node.args.defaults = []
    module = ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[]))
    exec(compile(module, '<actual watcher callback>', 'exec'), namespace)
    return namespace[name]


class Release31Regressions(unittest.TestCase):
    def test_preview_zero_is_not_default_queue(self):
        for value in (0, 0.0, '0', '0.0'):
            self.assertEqual(0, pp._gen_out({'gen_out': value}))
            self.assertEqual('', pp._sel_line({'gen_out': value}, 'a.gcode'))
        for value in (None, '', 'bad', 1):
            self.assertEqual(1, pp._gen_out({'gen_out': value}))
        self.assertEqual(1, pp._gen_out({}))

    def test_collision_suffix_sources_and_never_overwrite(self):
        self.assertEqual('VasekleinT', pp._rng_src_tag('V05b_Vase_klein_TX'))
        self.assertEqual('VasekleinT', pp._rng_src_tag('00_V05b_Vase_klein_TX'))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for suffix in ('', 'b', 'c'):
                (root / ('V05%s_Name.gcode' % suffix)).touch()
            self.assertEqual('V05d_Name.gcode', pp._dedupe_gen_fname(tmp, 'V05b_Name.gcode'))
            for suffix in 'defghijklmnopqrstuvwxyz':
                (root / ('V05%s_Name.gcode' % suffix)).touch()
            self.assertEqual('V06_Name.gcode', pp._dedupe_gen_fname(tmp, 'V05c_Name.gcode'))
            for version in range(6, 1005):
                (root / ('V%02d_Name.gcode' % version)).touch()
            with self.assertRaises(FileExistsError):
                pp._dedupe_gen_fname(tmp, 'V05_Name.gcode')

    def printer(self, layer=3, **state):
        defaults = dict(mode='printing', layer=layer, ignore_overrides=False,
                        fova_flr=True, f_fan_live_on=False, f_fan_live=0,
                        f_fan_hold=0, f_fan_scale=1.0, file_fan=128, start_pending='')
        defaults.update(state)
        return {'gcode_macro _STATE': defaults,
                'print_stats': {'state': 'printing'},
                'save_variables': {'variables': {'first_layer_rules': True}},
                'fan': {'speed': 0.5}}

    def test_hard_zero_is_active_and_scale_cannot_glitch_it(self):
        body = load_macro('macros/10_live_tuning.cfg', 'gcode_macro SET_FAN_HARD')
        self.assertIn('SET_FAN_LIVE PERCENT=0.0 ON=1', render_gcode(body, self.printer(), {'PERCENT': 0}))
        self.assertIn('SET_FAN_LIVE ON=0', render_gcode(body, self.printer(), {'ON': 0}))
        body = load_macro('macros/06_temp_controls.cfg', 'gcode_macro M106')
        printer = self.printer(f_fan_live_on=True, f_fan_live=0)
        self.assertIn('M99106 S0', render_gcode(body, printer, {'S': 200}))
        body = load_macro('macros/10_live_tuning.cfg', 'gcode_macro SET_FAN_SCALE')
        lines = render_gcode(body, printer, {'PERCENT': 150})
        self.assertFalse(any(line.startswith('M99106 ') for line in lines))
        self.assertIn('VARIABLE=f_fan_scale VALUE=1.5', '\n'.join(lines))

    def test_hard_overrides_file_m106_zero_without_changing_scale_or_end(self):
        body = load_macro('macros/06_temp_controls.cfg', 'gcode_macro M106')
        for layer in (1, 3):
            for live, percent, expected in ((True, 80, 204), (True, 0, 0), (False, 80, 0)):
                with self.subTest(layer=layer, live=live, percent=percent):
                    printer = self.printer(layer=layer, f_fan_live_on=live, f_fan_live=percent)
                    lines = render_gcode(body, printer, {'S': 0})
                    self.assertIn('SET_GCODE_VARIABLE MACRO=_STATE VARIABLE=file_fan VALUE=0', lines)
                    self.assertEqual(['M99106 S%d' % expected], [x for x in lines if x.startswith('M99106 ')])
        # Print end's delayed fan-off uses the native command, not M106.
        end = load_macro('macros/08_print_start_stop.cfg', 'gcode_macro PRINT_END')
        timer = load_macro('macros/08_print_start_stop.cfg', 'delayed_gcode _END_FAN_OFF')
        self.assertIn('_END_FAN_OFF', end)
        self.assertIn('M99106 S0', timer)
        for cfg in (ROOT / 'macros').glob('*.cfg'):
            self.assertNotIn('[gcode_macro M107]', cfg.read_text())

    def test_scale_uses_file_value_and_never_invents_255_baseline(self):
        body = load_macro('macros/10_live_tuning.cfg', 'gcode_macro SET_FAN_SCALE')
        paused = self.printer(mode='paused', file_fan=128)
        paused['print_stats']['state'] = 'paused'
        self.assertFalse(any(x.startswith('M99106 ') for x in render_gcode(body, paused, {'PERCENT': 50})))
        self.assertIn('M99106 S0', render_gcode(body, self.printer(file_fan=0), {'PERCENT': 50}))
        self.assertIn('M99106 S142', render_gcode(body, self.printer(file_fan=178), {'PERCENT': 80}))
        for printer in (self.printer(layer=1, file_fan=0),
                        self.printer(f_fan_live_on=True, f_fan_live=0),
                        self.printer(f_fan_live_on=True, f_fan_live=80)):
            self.assertFalse(any(x.startswith('M99106 ') for x in render_gcode(body, printer, {'PERCENT': 50})))

    def test_file_fan_tracks_curves_and_hard_off_respects_first_layer(self):
        body = load_macro('macros/06_temp_controls.cfg', 'gcode_macro M106')
        for value in (0, 100, 255):
            lines = render_gcode(body, self.printer(), {'S': value})
            self.assertIn('SET_GCODE_VARIABLE MACRO=_STATE VARIABLE=file_fan VALUE=%d' % value, lines)
        body = load_macro('macros/10_live_tuning.cfg', 'gcode_macro SET_FAN_LIVE')
        self.assertIn('M99106 S0', render_gcode(body, self.printer(layer=1), {'ON': 0}))
        self.assertIn('M99106 S128', render_gcode(body, self.printer(layer=2), {'ON': 0}))

    def test_stencil_all_plates_finalized_before_ready(self):
        import os
        events = []
        namespace = dict(directory='/jobs', os=os, POSTPROC_BUILD='test',
                         make_stencil=lambda p, **kw: ('/jobs/a.gcode', dict(
                             mode='SPRAY', files=['a.gcode', 'b.gcode'], width=30, height=20,
                             thickness=1, steps=2, bridges=1, hole_d=4)),
                         _finalize_before_ready=lambda paths, **kw: events.extend(('meta', p) for p in paths),
                         _job_report=lambda script: events.append(('ready', script)),
                         _moonraker_gcode=lambda script: events.append(('error', script)),
                         _JobCancelled=pp._JobCancelled, _sel_note=pp._sel_note,
                         _sel_line=pp._sel_line)
        callback = nested_function('_stl_job267', namespace)
        self.assertEqual(['/jobs/a.gcode', '/jobs/b.gcode'], callback('image.png', {'out_dir':'/jobs'}, 'image.png', {'gen_out': 1}))
        self.assertEqual(['meta', 'meta', 'ready'], [e[0] for e in events])
        self.assertIn('Stencil ready', events[-1][1])
        self.assertIn('_SELECT_FILE', events[-1][1])
        events.clear()
        namespace['_finalize_before_ready'] = lambda *a, **kw: (_ for _ in ()).throw(OSError('disk full'))
        with self.assertRaises(OSError):
            callback('image.png', {'out_dir':'/jobs'}, 'image.png', {'gen_out': 1})
        self.assertEqual(['error'], [event[0] for event in events])
        self.assertIn('Stencil error', events[0][1])
        self.assertNotIn('Stencil ready', events[0][1])
        self.assertNotIn('_SELECT_FILE', events[0][1])

    def test_toolchain_metadata_precedes_ready_and_selection(self):
        import os
        events = []
        namespace = dict(directory='/jobs', os=os, rel='src.gcode',
                         rvq={'gen_out': 1}, preset_path=None, tools=['scale'],
                         _plan259={'steps': ['scale']},
                         _finalize_before_ready=lambda paths, **kw: events.append(('meta', paths, kw)),
                         _job_report=lambda script: events.append(('ready', script)),
                         _sel_line=pp._sel_line)
        callback = nested_function('_tc_output259', namespace)
        callback('queue', '/jobs/final.gcode')
        self.assertEqual(['meta', 'ready'], [e[0] for e in events])
        self.assertEqual(('/jobs/final.gcode', '/jobs/src.gcode'), (events[0][1][0], events[0][2]['src']))
        self.assertIn('Chain ready', events[-1][1])
        self.assertIn('_SELECT_FILE', events[-1][1])
        events.clear()
        namespace['_finalize_before_ready'] = lambda *a, **kw: (_ for _ in ()).throw(OSError('disk full'))
        with self.assertRaises(OSError):
            callback('queue', '/jobs/final.gcode')
        self.assertEqual([], events)

    def test_metadata_error_blocks_ready(self):
        for status in ('error', 'skip', 'foreign'):
            with patch.object(pp, '_meta_finalize', return_value=status):
                with self.assertRaises(RuntimeError):
                    pp._finalize_before_ready(['missing.gcode'])
        for status in ('meta', 'same', 'own'):
            with patch.object(pp, '_meta_finalize', return_value=status):
                pp._finalize_before_ready(['valid.gcode'])

    def test_range_metadata_is_immediately_idempotent_and_print_end_last(self):
        import gcode_meta
        with tempfile.TemporaryDirectory() as tmp:
            source = pp.make_labels(['SRC'], out_dir=tmp)[0]
            gcode_meta.finalize(source)
            output, _ = pp.make_range(source, 2, 4)
            before = Path(output).read_bytes()
            self.assertTrue(before.splitlines()[-1].startswith(b'PRINT_END'))
            self.assertEqual('same', gcode_meta.finalize(output, src=source))
            self.assertEqual(before, Path(output).read_bytes())

    def test_model_exports_are_data_not_print_jobs(self):
        body = load_macro('macros/13_system.cfg', 'gcode_macro SDNAV_GO')
        printer = self.printer()
        for extension in ('.stl.gcode', '.obj.gcode', '.OBJ.GCODE'):
            printer['gcode_macro _SDM'] = {'sd_view': ['F:model' + extension], 'sd_path': 'STL'}
            lines = render_gcode(body, printer, {'INDEX': 0})
            self.assertTrue(any('download it in Mainsail' in line for line in lines))
            self.assertFalse(any(line.startswith('SDCARD_PRINT_FILE ') for line in lines))
        printer['gcode_macro _SDM']['sd_view'] = ['F:print.gcode']
        self.assertIn('SDCARD_PRINT_FILE FILENAME="STL/print.gcode"', render_gcode(body, printer))

    def test_retired_fan_rows_have_boolean_enable_values(self):
        import configparser
        cfg = configparser.RawConfigParser(inline_comment_prefixes=(), strict=False)
        cfg.read(ROOT / 'menus/lcd_menues.cfg')
        for key in ('fclamp', 'fmin', 'fmax', 'fbr', 'fhold'):
            value = cfg.get('menu __main __live __temp __' + key, 'enable')
            self.assertEqual('{False}', value)

    def test_index_sanitizer_preserves_decimal_motion_values(self):
        from r266_manual_index import saeubere
        self.assertEqual('Z offset -0.04mm (full step)', saeubere('Z offset -0.04mm (full step)'))
        self.assertEqual('Z offset +0.12mm (3 steps)', saeubere('Z offset +0.12mm (3 steps)'))
        self.assertEqual('old here', saeubere('old (.135) here'))
        self.assertEqual('old text', saeubere('old .142d text'))
        manual = (ROOT / 'MANUAL.md').read_text()
        self.assertIn('Z offset -0.04 mm', manual)
        self.assertIn('Z offset -0.12 mm', manual)
        self.assertIn('Z offset +0.12 mm', manual)
        self.assertNotIn('start dialog: cancel (nothing is hot yet)', manual)

    def test_pdf_index_has_every_macro(self):
        from r266_manual_index import zellen_aus_handbuch
        text = (ROOT / 'MANUAL.md').read_text().split('## 25. Complete macro index', 1)[1].split('## 26.', 1)[0]
        rows = zellen_aus_handbuch(text)
        # Compare the complete live set, not a release-specific magic count.
        # .37 adds SET_CONSOLE_VERBOSE; equal counts alone could hide a missing
        # macro paired with a stale extra entry.
        from r265_manual_check import makros
        self.assertEqual(set(makros()), set(rows))
        self.assertIn('SET_CONSOLE_VERBOSE', rows)
        self.assertNotIn('STL_EXPORT', rows)
        self.assertIn('SET_FAN_HARD', rows)
        # Also inspect the shipped PDF's index, not just its Markdown source.
        from pypdf import PdfReader
        pdf = '\n'.join(page.extract_text() or '' for page in PdfReader(ROOT / 'docs' / 'handbuecher' / 'MANUAL.pdf').pages)
        index = pdf.split('25 · Complete macro index', 1)[1].split('26 ·', 1)[0]
        compact = ''.join(index.split())  # PDF line wraps may split macro names
        self.assertEqual([], sorted(name for name in makros() if name not in compact))


if __name__ == '__main__':
    unittest.main(verbosity=2)
