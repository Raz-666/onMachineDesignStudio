"""Offline held-reader, explicit selection, Scale and Range regressions.

The pinned Klipper parser and virtual SD are real; motion, heaters and timers
are doubles. These tests are not a certification of physical printer safety.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import r2_postproc as pp
from test_release43_flow_sd import Rig


class HeldWorkflow(unittest.TestCase):
    def test_file_location_import_with_isolated_path_and_label_publication(self):
        # The R68 subprocess uses spec_from_file_location: unlike a script
        # invocation it has no automatic tools/ entry in sys.path. Exercise
        # the real sibling publisher from an unrelated cwd without PYTHONPATH.
        engine = Path(pp.__file__).resolve()
        code = r"""
import importlib.util, pathlib, sys
engine = pathlib.Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('embedded_r2p', engine)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.parse_params(' X- Y5.5 Z0.2 E-3 ; Felge-V-035 Ender-3 ') == {'Y': 5.5, 'Z': 0.2, 'E': -3.0}
assert pathlib.Path(sys.modules['r2_output_group'].__file__).resolve() == engine.with_name('r2_output_group.py')
out, info = module.make_labels(['Import'], color2=False, brim=False, out_dir='.')
assert pathlib.Path(out).is_file() and pathlib.Path(out).name == info['file']
assert not list(pathlib.Path('.').glob('.r2labels-build-*'))
"""
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ)
            env.pop('PYTHONPATH', None)
            result = subprocess.run([sys.executable, '-I', '-c', code, str(engine)],
                                    cwd=d, env=env, text=True, capture_output=True,
                                    timeout=60)
            self.assertEqual(0, result.returncode, result.stderr + result.stdout)

    def rig(self, d):
        r = Rig(d)
        r.p['gcode_macro _STATE']['mode'] = 'waiting'
        r.p['save_variables']['variables'].update(start_confirm=True, start_decision='', gen_busy=0)
        old = Path(d, 'old.gcode'); old.write_text('G1 X10\n')
        new = Path(d, 'Scale', 'new.gcode'); new.parent.mkdir(); new.write_text('G90\nM83\nG1 X0 Y0\n')
        r.sd.current_file = old.open()
        self.addCleanup(lambda: r.sd.current_file and r.sd.current_file.close())
        r.stats.state = 'paused'; r.stats.filename = 'old.gcode'
        for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE', '_UNIVERSAL_START_INTERCEPT', '_PREHEAT_SELECTED'):
            r.register(name, lambda c: None, extended=True)
        def pause(_):
            r.sd.work_timer = None
            r.stats.note_pause()
        r.register('M25', pause)
        r.register('NOTIFY', lambda c: None, extended=True)
        r.requests=[]
        r.register('_GEN_QUEUE_INTAKE', lambda c: r.requests.append((c.get('KIND'), c.get('SOURCE'))), extended=True)
        return r

    def test_generated_ready_list_uses_real_parser_and_does_not_change_reader(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            for name in ('Collage/photo-Collage1.gcode', 'Scale/my part.gcode',
                         'Stencil/third.gcode', 'Scale/my part.gcode'):
                r.cmd(pp._sel_line({'gen_out': 1}, name).strip())
            self.assertEqual(['Scale/my part.gcode', 'Stencil/third.gcode',
                              'Collage/photo-Collage1.gcode'],
                             r.p['gcode_macro _STATE']['gen_ready_files'])
            self.assertEqual(['Scale/my part.gcode', 'Stencil/third.gcode',
                              'Collage/photo-Collage1.gcode'],
                             r.p['gcode_macro _SDM']['gen_files'])
            self.assertEqual('old.gcode', Path(r.sd.current_file.name).name)
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertEqual([], r.moves)

    def test_fresh_result_does_not_touch_sd_index_after_decision_or_motion(self):
        for scenario in ('position', 'decision', 'active', 'printing', 'unsafe'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as d:
                r=self.rig(d); r.p['gcode_macro _SDM']['gen_files']=['old.gcode']
                if scenario == 'position': r.sd.file_position = 1
                if scenario == 'decision': r.p['save_variables']['variables']['start_decision'] = 'as_sliced'
                if scenario == 'active': r.sd.work_timer = object()
                if scenario == 'printing': r.p['gcode_macro _STATE']['mode'] = 'printing'
                name='../bad.gcode' if scenario == 'unsafe' else 'Scale/new.gcode'
                r.cmd('_SELECT_FILE FILE="%s"' % name)
                self.assertEqual(['old.gcode'], r.p['gcode_macro _SDM']['gen_files'])
                self.assertEqual('old.gcode', Path(r.sd.current_file.name).name)
                self.assertEqual([], r.moves)

    def test_switch_is_explicit_and_stays_held_even_with_confirmation_disabled(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            r.p['save_variables']['variables']['start_confirm'] = False
            r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/new.gcode"')
            self.assertEqual('new.gcode', Path(r.sd.current_file.name).name)
            self.assertEqual(0, r.sd.file_position)
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertIsNone(r.sd.work_timer)
            self.assertEqual([], r.moves)

    def test_held_switch_accepts_standard_gcode_extensions(self):
        for extension in ('.g', '.gco'):
            with self.subTest(extension=extension), tempfile.TemporaryDirectory() as d:
                r=self.rig(d); (Path(d)/'Scale'/('short'+extension)).write_text('G1 X1\n')
                r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/short%s"'%extension)
                self.assertEqual('short'+extension,Path(r.sd.current_file.name).name)
                self.assertEqual(0,r.sd.file_position)
                self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                self.assertEqual([],r.moves)

    def test_refuses_advanced_active_decided_or_busy_reader(self):
        for scenario in ('position', 'decision', 'active', 'busy'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as d:
                r = self.rig(d)
                if scenario == 'position': r.sd.file_position = 1
                if scenario == 'decision': r.p['save_variables']['variables']['start_decision'] = 'as_sliced'
                if scenario == 'active': r.sd.work_timer = object()
                if scenario == 'busy': r.p['save_variables']['variables']['gen_busy'] = 1
                r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/new.gcode"')
                self.assertEqual('old.gcode', Path(r.sd.current_file.name).name)
                self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])

    def test_unsafe_names_do_not_release_reader(self):
        for name in ('../other.gcode', '/Scale/new.gcode', 'Flow/Flow-V01.gcode',
                     'Scale/new;M112.gcode', 'Scale/new#bad.gcode'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                r = self.rig(d)
                r.cmd('SDCARD_PRINT_FILE FILENAME="%s"' % name)
                self.assertEqual('old.gcode', Path(r.sd.current_file.name).name)
                self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])

    def test_reset_failure_does_not_open_new_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            def fail(_): raise r.g.error('injected reset error')
            r.register('SDCARD_RESET_FILE', fail, extended=True)
            with self.assertRaises(r.g.error): r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/new.gcode"')
            self.assertEqual('old.gcode', Path(r.sd.current_file.name).name)
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])

    def test_switch_missing_file_does_not_start_or_clear_error_guard(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            with self.assertRaises(r.g.error):
                r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/missing.gcode"')
            self.assertIsNone(r.sd.current_file)
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertIn('_START_LOAD_CHECK', r.timers)
            self.assertEqual([], r.moves)

    def test_generated_index_bounded_and_ignores_symlinks_and_unsafe_names(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); folder = root / 'Scale'; folder.mkdir()
            (folder / 'new.gcode').write_text('G1 X1\n')
            (folder / 'bad#name.gcode').write_text('G1 X1\n')
            (folder / 'alias.gcode').symlink_to(folder / 'new.gcode')
            self.assertEqual(['Scale/new.gcode'], pp._waiting_generated_files(d))
            with self.assertRaises(ValueError): pp._waiting_generated_files(d, scan_cap=1)

    def test_generated_index_rechecks_held_state(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            files = pp._waiting_generated_files(d)
            self.assertEqual(['Scale/new.gcode'], files)
            r.cmd('_GEN_INDEX_SET FILES="Scale/new.gcode"')
            self.assertEqual(files, r.p['gcode_macro _SDM']['gen_files'])
            r.p['save_variables']['variables']['gen_busy'] = 1
            with self.assertRaises(r.g.error): r.cmd('_GEN_INDEX_SET FILES="Scale/new.gcode"')
            r.p['save_variables']['variables']['gen_busy'] = 0
            r.sd.file_position = 1
            with self.assertRaises(r.g.error): r.cmd('_GEN_INDEX_SET FILES="Scale/new.gcode"')
            self.assertEqual(files, r.p['gcode_macro _SDM']['gen_files'])
            with patch.object(pp, '_printer_busy', return_value=False), patch.object(pp, '_moonraker_gcode', return_value=True) as send:
                self.assertEqual(files, pp._push_waiting_generated(d))
                self.assertIn('_GEN_INDEX_SET', send.call_args.args[0])
            with patch.object(pp, '_printer_busy', return_value=True), patch.object(pp, '_moonraker_gcode') as send:
                self.assertIsNone(pp._push_waiting_generated(d)); send.assert_not_called()

    def test_held_refresh_is_one_shot_per_output_batch(self):
        state={'lock':threading.Lock(), 'busy':False, 'dirty':True, 'held_refresh_pending':True}
        with patch.object(pp, '_push_waiting_generated', return_value=['Scale/new.gcode']) as scan:
            value=None
            for _ in range(50):
                value=pp._refresh_held_generated_once(state, '/unused', value)
            self.assertEqual(['Scale/new.gcode'],value)
            self.assertEqual(1,scan.call_count)
            self.assertTrue(state['dirty'])  # full idle refresh is independent
            state['held_refresh_pending']=True
            pp._refresh_held_generated_once(state,'/unused',value)
            self.assertEqual(2,scan.call_count)

    def test_held_refresh_defers_low_ram_and_worker_but_failure_does_not_poll(self):
        state={'lock':threading.Lock(), 'busy':True, 'dirty':True, 'held_refresh_pending':True}
        with patch.object(pp,'_push_waiting_generated',side_effect=OSError('failure')) as scan:
            pp._refresh_held_generated_once(state,'/unused')
            state['busy']=False
            pp._refresh_held_generated_once(state,'/unused',low_ram=True)
            self.assertTrue(state['held_refresh_pending']);scan.assert_not_called()
            for _ in range(20): pp._refresh_held_generated_once(state,'/unused')
            self.assertEqual(1,scan.call_count)
            self.assertTrue(state['dirty'])

    def test_cancel_does_not_claim_idle_if_reset_does_not_close_reader(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            r.p['extruder']['target'] = 190; r.p['heater_bed']['target'] = 60
            r.register('CANCEL_PRINT_BASE', lambda c: None, extended=True)
            r.register('SDCARD_RESET_FILE', lambda c: None, extended=True)
            r.cmd('CANCEL_PRINT')
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertIsNotNone(r.sd.current_file)
            self.assertEqual((0, 0), (r.p['extruder']['target'], r.p['heater_bed']['target']))
            self.assertEqual([], r.moves)

    def test_cancel_really_closes_held_reader_before_idle(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            r.register('_PRINT_CLEANUP', lambda c: None, extended=True)
            r.register('_RESTORE_IDLE_TIMEOUT', lambda c: None, extended=True)
            r.cmd('CANCEL_PRINT')
            self.assertIsNone(r.sd.current_file)
            self.assertEqual('idle', r.p['gcode_macro _STATE']['mode'])

    def test_force_end_heaters_first_on_reader_error(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d); r.p['extruder']['target'] = 190; r.p['heater_bed']['target'] = 60
            r.register('M107', lambda c: None)
            def fail(_): raise r.g.error('injected reset error')
            r.register('SDCARD_RESET_FILE', fail, extended=True)
            with self.assertRaises(r.g.error): r.cmd('FORCE_END_PRINT CONFIRM=1')
            self.assertEqual((0, 0), (r.p['extruder']['target'], r.p['heater_bed']['target']))
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertIsNotNone(r.sd.current_file)

    def test_force_end_releases_reader_before_idle(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d); r.register('M107', lambda c: None)
            r.register('_PRINT_CLEANUP', lambda c: None, extended=True)
            r.register('_RESTORE_IDLE_TIMEOUT', lambda c: None, extended=True)
            r.cmd('FORCE_END_PRINT CONFIRM=1')
            self.assertIsNone(r.sd.current_file)
            self.assertEqual('idle', r.p['gcode_macro _STATE']['mode'])
            self.assertEqual([], r.moves)

    def test_confirmed_force_end_requests_flow_abort_after_heaters_off(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d); r.p['gcode_macro _FLOW_SD']['active'] = True
            r.p['extruder']['target'] = 190; r.p['heater_bed']['target'] = 60
            r.register('M107', lambda c: None); calls = []
            r.register('_FLOW_SD_ABORT', lambda c: calls.append((r.p['extruder']['target'], r.p['heater_bed']['target'])), extended=True)
            r.cmd('FORCE_END_PRINT CONFIRM=1')
            self.assertEqual([(0, 0)], calls)
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])

    def test_scale_macro_validates_explicit_and_preview_paths(self):
        for filename, explicit in [('Scale/new.gcode', True), ('../new.gcode', True),
                                   ('Scale/new.gcode', False), ('../new.gcode', False), ('Scale/new#bad.gcode', False)]:
            with self.subTest(filename=filename, explicit=explicit), tempfile.TemporaryDirectory() as d:
                r = self.rig(d); r.register('_PACE', lambda c: None, extended=True)
                r.p['save_variables']['variables']['preview_file'] = filename
                r.cmd('SCALE_APPLY X=120 Y=100' + (' FILE="%s"' % filename if explicit else ''))
                sv = r.p['save_variables']['variables']
                if filename == 'Scale/new.gcode':
                    self.assertEqual(filename, sv.get('scale_file')); self.assertEqual([('scale', filename)],r.requests)
                else:
                    self.assertNotEqual(filename, sv.get('scale_file')); self.assertEqual([],r.requests)

    def test_modifier_paths_allow_subfolders_and_remain_after_cancel(self):
        commands = [('MOLD_CREATE', 'mold_file', 'mold_nonce'),
                    ('TWIST_APPLY DEG=30', 'twist_file', 'twist_nonce'),
                    ('MIRROR_APPLY AXIS=X', 'mirror_file', 'mirror_nonce'),
                    ('CAKE_APPLY Z=5', 'cake_file', 'cake_nonce'),
                    ('TOOLCHAIN_APPLY', 'toolchain_file', 'toolchain_nonce')]
        for command, path_key, nonce_key in commands:
            for cancelled in (False, True):
                for explicit in (False, True):
                    with self.subTest(command=command, cancelled=cancelled, explicit=explicit), tempfile.TemporaryDirectory() as d:
                        r=self.rig(d); r.register('_PACE', lambda c: None, extended=True)
                        r.p['save_variables']['variables'].update(preview_file='Scale/new.gcode', toolchain_chain='scale:x=110')
                        if cancelled:
                            r.register('_PRINT_CLEANUP', lambda c: None, extended=True)
                            r.register('_RESTORE_IDLE_TIMEOUT', lambda c: None, extended=True)
                            r.cmd('CANCEL_PRINT')
                            self.assertEqual('Scale/new.gcode',r.p['save_variables']['variables']['preview_file'])
                        r.cmd(command + (' FILE="Scale/new.gcode"' if explicit else ''))
                        sv=r.p['save_variables']['variables']
                        self.assertEqual('Scale/new.gcode',sv.get(path_key))
                        if path_key in ('twist_file','mirror_file','cake_file','mold_file','toolchain_file'):
                            self.assertEqual([(path_key.split('_')[0], 'Scale/new.gcode')],r.requests)
                        else:
                            self.assertEqual(1,sv.get(nonce_key))

    def test_modifier_rejects_unsafe_implicit_or_explicit_source_without_enqueue(self):
        commands = [('MOLD_CREATE','mold_nonce'), ('TWIST_APPLY DEG=30','twist_nonce'), ('MIRROR_APPLY AXIS=X','mirror_nonce'),
                    ('CAKE_APPLY Z=5','cake_nonce'), ('TOOLCHAIN_APPLY','toolchain_nonce')]
        for command, nonce in commands:
            for bad in ('../outside.gcode','/absolute.gcode','Scale/bad#name.gcode'):
                for explicit in (False,True):
                    with self.subTest(command=command,bad=bad,explicit=explicit), tempfile.TemporaryDirectory() as d:
                        r=self.rig(d); r.register('_PACE',lambda c:None,extended=True)
                        r.p['save_variables']['variables'].update(preview_file=bad,toolchain_chain='scale:x=110')
                        r.cmd(command + (' FILE="%s"' % bad if explicit else ''))
                        self.assertFalse(r.p['save_variables']['variables'].get(nonce))
                        self.assertEqual([],r.requests)

    def test_mold_request_is_allowed_only_for_safely_held_dialog(self):
        for scenario in ('held','advanced','active','decided','printing'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as d:
                r=self.rig(d); r.register('_PACE',lambda c:None,extended=True)
                r.p['save_variables']['variables']['preview_file']='Scale/new.gcode'
                if scenario=='advanced': r.sd.file_position=1
                if scenario=='active': r.sd.work_timer=object()
                if scenario=='decided': r.p['save_variables']['variables']['start_decision']='as_sliced'
                if scenario=='printing': r.p['gcode_macro _STATE']['mode']='printing'
                r.cmd('MOLD_CREATE')
                self.assertEqual(scenario=='held',bool(r.requests))

    def test_real_scale_twice_on_generated_output(self):
        with tempfile.TemporaryDirectory() as d:
            source, _ = pp.make_shape(height=3, walls=1, base=3, out_dir=d)
            first, _ = pp.apply_scale(source, sx=1.1, sy=1.0, out_dir=d)
            second, _ = pp.apply_scale(first, sx=1.1, sy=1.0, out_dir=d)
            self.assertTrue(Path(second).is_file()); self.assertNotEqual(source, second)

    def test_feature_e_state_respects_xyz_reset(self):
        state = pp._FeatureExtrusionState()
        self.assertEqual(4, state.feed('G1 X0 E4'))
        self.assertIsNone(state.feed('G92 X5 Y3'))
        self.assertEqual(-1, state.feed('G1 X8 E3'))
        self.assertIsNone(state.feed('G92 X0 E10'))
        self.assertEqual(1, state.feed('G1 Y4 E11'))

    def test_generator_header_follows_emitted_types_and_feed(self):
        with tempfile.TemporaryDirectory() as d:
            source, _ = pp.make_shape(height=3, walls=1, base=3, out_dir=d)
            info = next(line for line in Path(source).read_text().splitlines() if line.startswith('_FILE_INFO'))
            self.assertIn('FS_SURFACE_BOTTOM=30', info)
            self.assertIn('TYPES=WALL-OUTER,SURFACE-BOTTOM,INFILL-SOLID', info)

    def test_generator_inventory_full_circle_and_unmarked_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, 'circle.gcode')
            path.write_text('_FILE_INFO TYPES=BRIDGE,WALL-OUTER FS_BRIDGE=42\nG90\nM83\nG1 X10 Y10 F6000\nM204 S1500\nAPPLY_TYPE TYPE=WALL-OUTER\nG2 I5 J0 E1 F1800\n')
            pp._reconcile_generated_feature_header(str(path))
            header = path.read_text().splitlines()[0]
            self.assertIn('TYPES=WALL-OUTER', header); self.assertIn('FS_WALL_OUTER=30', header)
            self.assertNotIn('BRIDGE', header)
            path.write_text('_FILE_INFO TYPES=C1 FS_C1=40\nG1 X1 Y1 E1\n')
            before = path.read_bytes(); pp._reconcile_generated_feature_header(str(path))
            self.assertEqual(before, path.read_bytes())

    def test_absolute_retract_does_not_invent_bridge_feature(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, 'source.gcode')
            src.write_text('; R2-POSTPROC v5\n_FILE_INFO MATERIAL=PLA TOTAL_LAYERS=2 TYPES=BRIDGE,WALL-OUTER FS_BRIDGE=50 FS_WALL_OUTER=50\n'
                           'PRINT_START\nG90\nM82\nG92 E0\nG1 X0 Y0 Z0.2 F6000\nLAYER_MARK\n'
                           ';TYPE:Bridge\nAPPLY_TYPE TYPE=BRIDGE\nG1 X1 Y0 E-0.5 F1200\n'
                           ';TYPE:Outer wall\nAPPLY_TYPE TYPE=WALL-OUTER\nG1 X10 Y0 E1 F1800\n'
                           'G1 Z0.4 F6000\nLAYER_MARK\nG1 X10 Y10 E2 F2400\nPRINT_END\n')
            out, _ = pp.make_range(str(src), 1, 2, out_dir=d); text = Path(out).read_text()
            header = next(line for line in text.splitlines() if line.startswith('_FILE_INFO'))
            self.assertIn('TYPES=WALL-OUTER', header); self.assertNotIn('FS_BRIDGE=', header)
            self.assertIn('G1 X10 Y0 E1 F1800', text); self.assertIn('G1 X10 Y10 E2 F2400', text)

    def test_range_full_circle_arcs_are_print_features(self):
        with tempfile.TemporaryDirectory() as d:
            source = Path(d, 'arc.gcode')
            source.write_text('; R2-POSTPROC v5\n_FILE_INFO TOTAL_LAYERS=2 MATERIAL=PLA\n'
                              'PRINT_START\nG90\nM83\nG1 X20 Y20 Z0.2 F6000\n'
                              'LAYER_MARK\n;TYPE:Internal infill\nAPPLY_TYPE TYPE=INFILL-SPARSE\n'
                              'G1 X21 Y20 E1 F1800\n;TYPE:Outer wall\nAPPLY_TYPE TYPE=WALL-OUTER\n'
                              'G2 I5 J0 E1 F1800\nG1 Z0.4 F6000\n'
                              'LAYER_MARK\nG3 I5 J0 E1 F1800\nPRINT_END\n')
            out, _ = pp.make_range(str(source), 1, 2, out_dir=d)
            text = Path(out).read_text()
            header = next(line for line in text.splitlines() if line.startswith('_FILE_INFO'))
            self.assertIn('WALL-OUTER', header)
            self.assertIn('G2 I5 J0 E1 F1800', text)
            self.assertIn('G3 I5 J0 E1 F1800', text)

    def test_range_replaced_floor_rebases_e_and_replays_last_feature(self):
        for mode in ('M82', 'M83'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                source = Path(d, 'floor.gcode')
                lines = ['; R2-POSTPROC v5', '_FILE_INFO MATERIAL=PLA TOTAL_LAYERS=3', 'PRINT_START',
                         'G90', mode, 'G92 E0', 'G1 X0 Y0 Z0.2 F6000', 'LAYER_MARK',
                         ';TYPE:Outer wall', 'APPLY_TYPE TYPE=WALL-OUTER']
                e = 0
                for layer in range(1, 4):
                    if layer > 1: lines += ['LAYER_MARK', 'G1 Z%.1f F1200' % (layer * .2)]
                    for x, y in ((0, 0), (20, 0), (20, 20), (0, 20), (0, 0)):
                        e += 1; lines += ['G1 X%d Y%d E%d F1800' % (x, y, e if mode == 'M82' else 1)]
                    if layer == 1: lines += [';TYPE:Internal infill', 'APPLY_TYPE TYPE=INFILL-SPARSE']
                source.write_text('\n'.join(lines + ['PRINT_END']) + '\n')
                out, _ = pp.make_range(str(source), 1, 3, floor=1, inside=1, out_dir=d)
                text = Path(out).read_text()
                header = next(line for line in text.splitlines() if line.startswith('_FILE_INFO'))
                self.assertIn('INFILL-SPARSE', header); self.assertNotIn('WALL-OUTER', header)
                body = text.split('R2-RANGE: feature at retained body', 1)[1]
                self.assertIn('APPLY_TYPE TYPE=INFILL-SPARSE   ; R2-RANGE: feature at retained body', text)
                self.assertEqual('G1 X0 Y0 E1 F1800', next(line for line in body.splitlines() if line.startswith('G1 X')))

    def test_range_floor_m82_real_window_starts_after_replaced_layer(self):
        # R81 mr09: the discarded source layer is replaced by a floor.
        # The next retained layer must start with its actual 1 mm E delta,
        # not the old 9 mm burst, and the end must not spill into layer 10.
        import r81_golden_check as fixture
        with tempfile.TemporaryDirectory() as d:
            source = Path(d, 'vase_m82_exc.gcode')
            fixture.vase(str(source), e_rel=False, exclude=True)
            out, count = pp.make_range(str(source), 3, 9, floor=1, brim=1, out_dir=d)
            text = Path(out).read_text()
            body = text.split('R2-RANGE: feature at retained body', 1)[1]
            moves = [line for line in body.splitlines() if line.startswith('G1 X')]
            self.assertEqual(7, count)
            self.assertEqual('G1 X70 Y30 E1 F1800', moves[0])
            self.assertEqual('G1 X50 Y50 E48 F1200', moves[-1])
            self.assertEqual(30, len(moves))
            self.assertIn('G0 X30 Y30 Z0.4 F6000', body)
            self.assertIn('G0 X30 Y30 Z1.4 F6000', body)
            self.assertNotIn('G1 X50 Y50 E56 F1200', body)

if __name__ == '__main__':
    unittest.main(verbosity=2)
