#!/usr/bin/env python3
"""Offline generator-selection/start separation with the pinned G-code parser.

Uses the shipped macro bodies and Klipper G-code dispatch, while all hardware,
SD start and timer side effects are replaced by recording doubles. This is not
an installed-firmware or physical-printer safety certification.
"""
import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
from test_release43_flow_sd import Rig


class GeneratedSelection(unittest.TestCase):
    def rig(self, directory, mode, confirm):
        r = Rig(directory)
        r.p['gcode_macro _STATE']['mode'] = mode
        r.p['save_variables']['variables']['start_confirm'] = confirm
        r.calls = []
        # Leave _SELECT_FILE and SDCARD_PRINT_FILE as the actual templates and
        # use real pinned G-code dispatch. No real SD reader, heater or motion.
        for name in ('BASE_SDCARD_PRINT_FILE', 'CANCEL_PRINT_BASE',
                     '_DIALOG_PEEK', '_PREHEAT_SELECTED', '_OPT_PROMPT_RESOLVE',
                     '_UNIVERSAL_START_INTERCEPT'):
            r.register(name, lambda c, n=name: r.calls.append((n, dict(c.get_command_parameters()))), extended=True)
        r.register('M25', lambda c: r.calls.append(('M25', {})))
        return r

    def test_generated_output_never_starts_when_confirmation_is_off(self):
        for mode in ('idle', 'finished', 'waiting', 'printing', 'paused'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                r = self.rig(d, mode, False)
                before_state = deepcopy(r.p['gcode_macro _STATE'])
                before_targets = r.p['heater_bed']['target'], r.p['extruder']['target']
                r.cmd(pp._sel_line({'gen_out': 1}, 'Range/job.gcode').strip())
                self.assertEqual([], r.calls)
                actual = dict(r.p['gcode_macro _STATE'])
                self.assertEqual(['Range/job.gcode'], actual.pop('gen_ready_files'))
                before_state.pop('gen_ready_files', None)
                self.assertEqual(before_state, actual)
                self.assertEqual(before_targets, (r.p['heater_bed']['target'], r.p['extruder']['target']))
                self.assertEqual([], r.moves)
                self.assertIsNone(r.sd.current_file)
                self.assertFalse(any(n == 'SAVE_VARIABLE' for n, _ in r.events))
                self.assertTrue(any(n == 'RESPOND' and 'file' in p['MSG'].lower() for n, p in r.events))


    def test_confirmation_enabled_completion_requires_explicit_selection(self):
        for mode in ('idle', 'finished', 'waiting', 'printing', 'paused'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                r = self.rig(d, mode, True)
                before = deepcopy(r.p['gcode_macro _STATE'])
                targets = r.p['heater_bed']['target'], r.p['extruder']['target']
                r.cmd(pp._sel_line({'gen_out': 1}, 'Range/job.gcode').strip())
                self.assertEqual([], r.calls)
                actual = dict(r.p['gcode_macro _STATE'])
                self.assertEqual(['Range/job.gcode'], actual.pop('gen_ready_files'))
                before.pop('gen_ready_files', None)
                self.assertEqual(before, actual)
                self.assertEqual(targets, (r.p['heater_bed']['target'], r.p['extruder']['target']))
                self.assertIsNone(r.sd.current_file)
                self.assertEqual([], r.moves)


    def test_generated_completion_keeps_other_held_reader_and_targets(self):
        for confirm in (False, True):
            with self.subTest(confirm=confirm), tempfile.TemporaryDirectory() as d:
                r = Rig(d)
                r.p['gcode_macro _STATE']['mode'] = 'waiting'
                r.p['save_variables']['variables'].update(start_confirm=confirm, start_decision='')
                r.p['extruder']['target'], r.p['heater_bed']['target'] = 180, 60
                path = Path(d, 'old.gcode'); path.write_text('G1 X1\n')
                held = path.open('r'); r.sd.current_file = held
                r.stats.state = 'paused'; r.stats.filename = 'old.gcode'
                try:
                    r.cmd('_SELECT_FILE FILE="new.gcode"')
                    self.assertIs(held, r.sd.current_file)
                    self.assertEqual(0, r.sd.file_position)
                    self.assertIsNone(r.sd.work_timer)
                    self.assertEqual('old.gcode', r.stats.filename)
                    self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
                    self.assertEqual('', r.p['save_variables']['variables']['start_decision'])
                    self.assertEqual((180, 60), (r.p['extruder']['target'], r.p['heater_bed']['target']))
                    self.assertEqual([], r.moves)
                    self.assertIn('new.gcode', r.p['gcode_macro _STATE']['gen_ready_files'])
                    self.assertFalse(any(n in ('CANCEL_PRINT_BASE','SDCARD_RESET_FILE','BASE_SDCARD_PRINT_FILE','M24') for n,_ in r.events))
                finally:
                    held.close(); r.sd.current_file = None


    def test_completion_never_calls_fallible_native_cancel_or_load(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, 'waiting', True)
            def fail(_): raise r.g.error('unexpected native action')
            r.register('CANCEL_PRINT_BASE', fail, extended=True)
            r.register('BASE_SDCARD_PRINT_FILE', fail, extended=True)
            r.cmd('_SELECT_FILE FILE="new.gcode"')
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertEqual([], r.calls)
            self.assertEqual([], r.moves)


    def test_cancel_finish_does_not_clear_state_with_held_or_active_reader(self):
        for active, held, stats in ((False, True, 'paused'), (True, True, 'printing'),
                                    (False, False, 'paused')):
            with self.subTest(active=active,held=held,stats=stats), tempfile.TemporaryDirectory() as d:
                r = Rig(d); r.p['gcode_macro _STATE']['mode'] = 'waiting'
                r.stats.state=stats
                if held:
                    path=Path(d)/'held.gcode'; path.write_text('G1 X1\n')
                    r.sd.current_file=path.open()
                if active: r.sd.work_timer=object()
                try:
                    r.cmd('_CANCEL_WAITING_FINISH')
                    self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                    self.assertEqual([],r.moves)
                    self.assertFalse(any(n == 'SAVE_VARIABLE' for n,_ in r.events))
                    if held: self.assertIsNotNone(r.sd.current_file)
                finally:
                    if r.sd.current_file: r.sd.current_file.close()


    def test_file_fix_queues_without_cancelling_or_changing_dialog(self):
        from test_queue_intake import IntakeTests
        for mode, guard in (('waiting', False), ('homing', True), ('recovery', True), ('idle', True)):
            with self.subTest(mode=mode, guard=guard), tempfile.TemporaryDirectory() as d:
                r, intake = IntakeTests().rig(d)
                r.register('_PACE', lambda c: None, extended=True)
                r.register('_SOUND_LIB', lambda c: None, extended=True)
                r.p['gcode_macro _STATE']['mode'] = mode
                r.p['gcode_macro _STATE']['dialog_guard'] = guard
                before = deepcopy(r.p['save_variables']['variables'])
                r.cmd('FIX_FILE WHAT=RETRACT FILE="old.gcode"')
                req = intake.pending.get_nowait()
                self.assertEqual(('filefix', 'old.gcode', 'RETRACT'), (req[1], req[2]['filefix_src'], req[2]['filefix_what']))
                self.assertEqual(before, r.p['save_variables']['variables'])
                self.assertFalse(any(n == 'CANCEL_PRINT_BASE' for n, _ in r.events))
                self.assertEqual(mode, r.p['gcode_macro _STATE']['mode'])
                self.assertEqual(guard, r.p['gcode_macro _STATE']['dialog_guard'])

    def test_user_explicit_start_with_confirmation_off_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, 'idle', False)
            r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
            self.assertEqual(['BASE_SDCARD_PRINT_FILE'], [n for n, _ in r.calls])

    def test_preview_only_produces_no_selection_tail(self):
        self.assertEqual('', pp._sel_line({'gen_out': 0}, 'Range/job.gcode'))

    def test_missing_file_load_check_turns_off_existing_targets_without_start(self):
        # The delayed cleanup only runs while Klipper remains available; it is
        # not a power-loss/firmware-shutdown heater safety guarantee.
        for filename, targets in (('missing.gcode', (0, 0)), ('missing.gcode', (205, 55)),
                                  ('dangling.gcode', (0, 0)), ('dangling.gcode', (205, 55))):
            with self.subTest(filename=filename, targets=targets), tempfile.TemporaryDirectory() as d:
                if filename.startswith('dangling'):
                    (Path(d) / filename).symlink_to('missing-target.gcode')
                r = Rig(d)
                r.p['gcode_macro _STATE']['mode'] = 'idle'
                r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
                r.p['extruder']['target'], r.p['heater_bed']['target'] = targets
                for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE'):
                    r.register(name, lambda c: None, extended=True)
                error = FileNotFoundError if filename.startswith('dangling') else r.g.error
                with patch('logging.exception'), self.assertRaises(error):
                    r.cmd('SDCARD_PRINT_FILE FILENAME="%s"' % filename)
                self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
                self.assertEqual(targets, (r.p['extruder']['target'], r.p['heater_bed']['target']))
                self.assertFalse(any(n == 'SET_HEATER_TEMPERATURE' for n, _ in r.events))
                self.assertNotIn('_START_CONFIRM_WAITER', r.timers)
                self.assertEqual(3, r.timers['_START_LOAD_CHECK'])
                self.assertIsNone(r.sd.current_file)
                r.render('_START_LOAD_CHECK', kind='delayed_gcode')
                self.assertEqual((0, 0), (r.p['extruder']['target'], r.p['heater_bed']['target']))
                self.assertEqual('idle', r.p['gcode_macro _STATE']['mode'])
                self.assertIsNone(r.sd.current_file)
                self.assertEqual([], r.moves)

    def test_preheat_is_after_successful_load_and_hold(self):
        with tempfile.TemporaryDirectory() as d:
            r = Rig(d)
            r.p['gcode_macro _STATE']['mode'] = 'idle'
            r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
            for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE'):
                r.register(name, lambda c: None, extended=True)
            r.register('_UNIVERSAL_START_INTERCEPT', lambda c: r.events.append(('INTERCEPT', {})), extended=True)
            r.register('BASE_SDCARD_PRINT_FILE', lambda c: r.events.append(('BASE', {})), extended=True)
            r.register('M25', lambda c: r.events.append(('M25', {})))
            r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
            names = [name for name, _ in r.events]
            self.assertLess(names.index('BASE'), names.index('M25'))
            self.assertLess(names.index('M25'), names.index('INTERCEPT'))
            self.assertLess(names.index('INTERCEPT'), names.index('SET_HEATER_TEMPERATURE'))
            self.assertEqual((182, 60), (r.p['extruder']['target'], r.p['heater_bed']['target']))

    def test_failed_hold_does_not_issue_new_preheat(self):
        with tempfile.TemporaryDirectory() as d:
            r = Rig(d)
            r.p['gcode_macro _STATE']['mode'] = 'idle'
            r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
            for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE'):
                r.register(name, lambda c: None, extended=True)
            r.register('BASE_SDCARD_PRINT_FILE', lambda c: None, extended=True)
            def fail(_):
                raise r.g.error('injected hold failure')
            r.register('M25', fail)
            with self.assertRaises(r.g.error):
                r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
            self.assertEqual((0, 0), (r.p['extruder']['target'], r.p['heater_bed']['target']))
            self.assertFalse(any(n == 'SET_HEATER_TEMPERATURE' for n, _ in r.events))
            self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
            self.assertNotIn('_START_CONFIRM_WAITER', r.timers)

    def test_mutation_preheating_before_load_reintroduces_targets_on_failure(self):
        with tempfile.TemporaryDirectory() as d:
            r = Rig(d)
            r.p['gcode_macro _STATE']['mode'] = 'idle'
            r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
            for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE'):
                r.register(name, lambda c: None, extended=True)
            section = 'gcode_macro SDCARD_PRINT_FILE'
            body = r.cfg.get(section, 'gcode')
            old = 'BASE_SDCARD_PRINT_FILE FILENAME="{fn}"\nM25'
            self.assertIn(old, body)
            r.cfg.set(section, 'gcode', body.replace(old,
                '_PREHEAT_SELECTED\nBASE_SDCARD_PRINT_FILE FILENAME="{fn}"\nM25', 1))
            with patch('logging.exception'), self.assertRaises(r.g.error):
                r.cmd('SDCARD_PRINT_FILE FILENAME="missing.gcode"')
            self.assertEqual((182, 60), (r.p['extruder']['target'], r.p['heater_bed']['target']))

    def test_homing_failure_does_not_introduce_new_preheat(self):
        # Doubled load/hold/motion and a manually injected native-G28 error;
        # neither native scheduling nor actual printer behavior is established.
        for targets in ((0, 0), (205, 55)):
            with self.subTest(targets=targets), tempfile.TemporaryDirectory() as d:
                r = Rig(d)
                r.p['gcode_macro _STATE']['mode'] = 'idle'
                r.p['toolhead']['homed_axes'] = ''
                r.p['extruder']['target'], r.p['heater_bed']['target'] = targets
                r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
                for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE'):
                    r.register(name, lambda c: None, extended=True)
                r.register('BASE_SDCARD_PRINT_FILE', lambda c: None, extended=True)
                r.register('M25', lambda c: None)
                def fail(_):
                    raise r.g.error('injected G28 failure')
                r.register('M99110', fail)
                with self.assertRaises(r.g.error):
                    r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
                self.assertEqual('homing', r.p['gcode_macro _STATE']['mode'])
                self.assertEqual(targets, (r.p['extruder']['target'], r.p['heater_bed']['target']))
                self.assertFalse(any(n == 'SET_HEATER_TEMPERATURE' for n, _ in r.events))
                self.assertEqual(900, r.timers['_HOMING_GUARD_OFF'])
                self.assertNotIn('_START_CONFIRM_WAITER', r.timers)

    def test_mutation_preheating_before_homing_reintroduces_targets(self):
        with tempfile.TemporaryDirectory() as d:
            r = Rig(d)
            r.p['gcode_macro _STATE']['mode'] = 'idle'
            r.p['toolhead']['homed_axes'] = ''
            r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
            for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE'):
                r.register(name, lambda c: None, extended=True)
            r.register('BASE_SDCARD_PRINT_FILE', lambda c: None, extended=True)
            r.register('M25', lambda c: None)
            def fail(_):
                raise r.g.error('injected G28 failure')
            r.register('M99110', fail)
            section = 'gcode_macro SDCARD_PRINT_FILE'
            body = r.cfg.get(section, 'gcode')
            order = '_UNIVERSAL_START_INTERCEPT\n_PREHEAT_SELECTED'
            self.assertIn(order, body)
            r.cfg.set(section, 'gcode', body.replace(order, '_PREHEAT_SELECTED\n_UNIVERSAL_START_INTERCEPT', 1))
            with self.assertRaises(r.g.error):
                r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
            self.assertEqual((182, 60), (r.p['extruder']['target'], r.p['heater_bed']['target']))

    def test_real_intercept_success_keeps_waiter_before_preheat(self):
        for path in ('SDCARD_PRINT_FILE', 'M24'):
            for homed in ('', 'xyz'):
                with self.subTest(path=path, homed=homed), tempfile.TemporaryDirectory() as d:
                    r = Rig(d)
                    r.stats.filename = 'chosen.gcode'
                    r.p['gcode_macro _STATE']['mode'] = 'idle'
                    r.p['toolhead']['homed_axes'] = homed
                    r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
                    for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE', 'NOTIFY'):
                        r.register(name, lambda c: None, extended=True)
                    if path == 'SDCARD_PRINT_FILE':
                        r.register('BASE_SDCARD_PRINT_FILE', lambda c: None, extended=True)
                        r.register('M25', lambda c: None)
                    r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"' if path == 'SDCARD_PRINT_FILE' else 'M24')
                    self.assertEqual('waiting', r.p['gcode_macro _STATE']['mode'])
                    self.assertEqual(2, r.timers['_START_CONFIRM_WAITER'])
                    self.assertEqual((182, 60), (r.p['extruder']['target'], r.p['heater_bed']['target']))
                    waiter = next(i for i, (n, v) in enumerate(r.events)
                                  if n == 'UPDATE_DELAYED_GCODE' and v['ID'] == '_START_CONFIRM_WAITER')
                    heat = next(i for i, (n, _) in enumerate(r.events) if n == 'SET_HEATER_TEMPERATURE')
                    self.assertLess(waiter, heat)
                    if not homed:
                        homing = next(i for i, (n, _) in enumerate(r.events) if n == 'M99110')
                        self.assertLess(homing, heat)

    def test_pinned_loader_and_m25_hold_before_homing_and_heat(self):
        # The pinned reader and M25 run unmodified. This scheduler double
        # explicitly runs the reader at its first pause yield, not a native
        # Klipper reactor or a physical motion/temperature test.
        for fail_homing in (False, True):
            with self.subTest(fail_homing=fail_homing), tempfile.TemporaryDirectory() as d:
                Path(d, 'chosen.gcode').write_text('G1 X123\n')
                r = Rig(d)
                r.p['gcode_macro _STATE']['mode'] = 'idle'
                r.p['toolhead']['homed_axes'] = ''
                r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
                for name in ('_DIALOG_PEEK', '_OPT_PROMPT_RESOLVE', 'NOTIFY'):
                    r.register(name, lambda c: None, extended=True)
                yields = []
                def pause_at_hold(_):
                    self.assertTrue(r.sd.must_pause_work)
                    self.assertIsNotNone(r.sd.work_timer)
                    yields.append(True)
                    r.sd.work_handler(0)
                r.reactor.pause = pause_at_hold
                if fail_homing:
                    def fail(_):
                        raise r.g.error('injected G28 failure')
                    r.register('M99110', fail)
                try:
                    if fail_homing:
                        with self.assertRaises(r.g.error):
                            r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
                    else:
                        r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
                    self.assertEqual([True], yields)
                    self.assertIsNotNone(r.sd.current_file)
                    self.assertEqual(0, r.sd.file_position)
                    self.assertEqual('paused', r.stats.state)
                    self.assertEqual([], r.moves)
                    self.assertEqual((0, 0) if fail_homing else (182, 60),
                                     (r.p['extruder']['target'], r.p['heater_bed']['target']))
                    self.assertEqual('homing' if fail_homing else 'waiting', r.p['gcode_macro _STATE']['mode'])
                    self.assertEqual(not fail_homing, '_START_CONFIRM_WAITER' in r.timers)
                finally:
                    if r.sd.current_file:
                        r.sd.current_file.close()

    def test_homing_failure_cancel_twice_stops_heat_and_resets_held_reader(self):
        # Native SD/pause with manually driven pause yield, not real hardware.
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'chosen.gcode').write_text('G1 X123\n')
            r=Rig(d); r.p['gcode_macro _STATE']['mode']='idle'
            r.p['toolhead']['homed_axes']=''
            r.p['save_variables']['variables'].update(start_confirm=True,preheat_on=True)
            r.p['extruder']['target']=205; r.p['heater_bed']['target']=55
            for name in ('_DIALOG_PEEK','_OPT_PROMPT_RESOLVE','NOTIFY','_RESTORE_IDLE_TIMEOUT',
                         '_PRINT_CLEANUP','_FEAT_TUNING_RESTORE','SET_FILAMENT_SENSOR'):
                r.register(name,lambda c:None,extended=True)
            r.register('G4',lambda c:None)
            r.reactor.pause=lambda _:r.sd.work_handler(0)
            def fail(_): raise r.g.error('injected G28 failure')
            r.register('M99110',fail)
            try:
                with self.assertRaises(r.g.error):r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
                self.assertEqual('homing',r.p['gcode_macro _STATE']['mode'])
                self.assertEqual('paused',r.stats.state)
                self.assertIsNotNone(r.sd.current_file)
                self.assertEqual((205,55),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                r.cmd('CANCEL_PRINT')
                self.assertIsNotNone(r.sd.current_file)  # first press arms only
                r.cmd('CANCEL_PRINT')
                self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                self.assertIsNone(r.sd.current_file)
                self.assertEqual('idle',r.p['gcode_macro _STATE']['mode'])
                self.assertEqual([],r.moves)
            finally:
                if r.sd.current_file:r.sd.current_file.close()


    def test_held_switch_rechecks_reader_decision_and_position_before_reset(self):
        for scenario in ('active','position','decision','busy'):
            with self.subTest(scenario=scenario), tempfile.TemporaryDirectory() as d:
                from test_held_workflow import HeldWorkflow
                helper=HeldWorkflow();r=helper.rig(d)
                try:
                    held=r.sd.current_file
                    if scenario=='active':r.sd.work_timer=object()
                    if scenario=='position':r.sd.file_position=1
                    if scenario=='decision':r.p['save_variables']['variables']['start_decision']='as_sliced'
                    if scenario=='busy':r.p['save_variables']['variables']['gen_busy']=1
                    r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/new.gcode"')
                    self.assertIs(held,r.sd.current_file)
                    self.assertEqual([],r.moves)
                finally:
                    if r.sd.current_file:r.sd.current_file.close();r.sd.current_file=None


    def test_waiting_cancel_closes_held_reader_on_direct_and_waiter_paths(self):
        for waiter in (False,True):
            with self.subTest(waiter=waiter), tempfile.TemporaryDirectory() as d:
                Path(d,'chosen.gcode').write_text('G1 X123\n')
                r=Rig(d);r.p['gcode_macro _STATE']['mode']='idle'
                r.p['toolhead']['homed_axes']='xyz'
                r.p['save_variables']['variables'].update(start_confirm=True,preheat_on=True)
                for name in ('_DIALOG_PEEK','_OPT_PROMPT_RESOLVE','NOTIFY','_RESTORE_IDLE_TIMEOUT','_PRINT_CLEANUP'):
                    r.register(name,lambda c:None,extended=True)
                r.reactor.pause=lambda _:r.sd.work_handler(0)
                try:
                    r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
                    self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                    self.assertIsNotNone(r.sd.current_file)
                    if waiter:
                        r.cmd('CANCEL_PENDING_PRINT')
                        r.render('_START_CONFIRM_WAITER',kind='delayed_gcode')
                    else:r.cmd('CANCEL_PRINT')
                    self.assertIsNone(r.sd.current_file)
                    self.assertEqual('idle',r.p['gcode_macro _STATE']['mode'])
                    self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                    self.assertEqual([],r.moves)
                finally:
                    if r.sd.current_file:r.sd.current_file.close()


    def test_waiting_cancel_clears_only_after_fresh_empty_reader_check(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'held.gcode';path.write_text('G1 X1\n')
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='waiting'
            r.sd.current_file=path.open();r.stats.state='paused'
            for name in ('_RESTORE_IDLE_TIMEOUT','_PRINT_CLEANUP'):
                r.register(name,lambda c:None,extended=True)
            r.register('CANCEL_PRINT_BASE',lambda c:None,extended=True)
            r.register('SDCARD_RESET_FILE',lambda c:None,extended=True)
            try:
                r.cmd('CANCEL_PRINT')
                self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                self.assertIsNotNone(r.sd.current_file)
                self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                self.assertEqual([],r.moves)
            finally:
                if r.sd.current_file:r.sd.current_file.close()


    def test_waiting_cancel_base_failure_keeps_waiting_and_turns_off_heaters(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='waiting'
            r.p['extruder']['target'],r.p['heater_bed']['target']=205,55
            def fail(_):raise r.g.error('native cancel failed')
            r.register('CANCEL_PRINT_BASE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('CANCEL_PRINT')
            self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
            self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
            self.assertEqual([],r.moves)
            self.assertFalse(any(n == 'SDCARD_RESET_FILE' for n,_ in r.events))


    def test_m24_homing_failure_also_preserves_existing_targets(self):
        for targets in ((0, 0), (205, 55)):
            with self.subTest(targets=targets), tempfile.TemporaryDirectory() as d:
                r = Rig(d)
                r.stats.filename = 'already-selected.gcode'
                r.p['gcode_macro _STATE']['mode'] = 'idle'
                r.p['toolhead']['homed_axes'] = ''
                r.p['extruder']['target'], r.p['heater_bed']['target'] = targets
                r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
                r.register('_OPT_PROMPT_RESOLVE', lambda c: None, extended=True)
                def fail(_):
                    raise r.g.error('injected G28 failure')
                r.register('M99110', fail)
                with self.assertRaises(r.g.error):
                    r.cmd('M24')
                self.assertEqual(targets, (r.p['extruder']['target'], r.p['heater_bed']['target']))
                self.assertFalse(any(n == 'SET_HEATER_TEMPERATURE' for n, _ in r.events))
                self.assertEqual('homing', r.p['gcode_macro _STATE']['mode'])
                self.assertNotIn('_START_CONFIRM_WAITER', r.timers)

    def test_m24_preheats_only_after_intercept_returns(self):
        with tempfile.TemporaryDirectory() as d:
            r = Rig(d)
            r.stats.filename = 'already-selected.gcode'
            r.p['gcode_macro _STATE']['mode'] = 'idle'
            r.p['save_variables']['variables'].update(start_confirm=True, preheat_on=True)
            r.register('_OPT_PROMPT_RESOLVE', lambda c: None, extended=True)
            r.register('_UNIVERSAL_START_INTERCEPT', lambda c: r.events.append(('INTERCEPT', {})), extended=True)
            r.cmd('M24')
            names = [n for n, _ in r.events]
            self.assertLess(names.index('INTERCEPT'), names.index('SET_HEATER_TEMPERATURE'))
            self.assertEqual((182, 60), (r.p['extruder']['target'], r.p['heater_bed']['target']))

    def test_fix_completion_never_sends_a_selection_or_start(self):
        # Run the actual watch-loop completion block with a fake Moonraker;
        # never start the watcher or contact a printer.
        tree = ast.parse((Path(__file__).resolve().parent / 'r2_postproc.py').read_text())
        watch = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
        blocks = [node for node in ast.walk(watch) if isinstance(node, ast.Try)
                  and any(isinstance(n, ast.Name) and n.id == 'reselect_wait' for n in ast.walk(node))
                  and any(isinstance(n, ast.Constant) and n.value == 'fix_reselect' for n in ast.walk(node))]
        self.assertEqual(1, len(blocks))
        block = ast.fix_missing_locations(ast.Module(body=[blocks[0]], type_ignores=[]))
        code = compile(block, '<real fix-completion block>', 'exec')
        for confirm in (False, True):
            for mode in ('idle', 'waiting', 'printing'):
                with self.subTest(confirm=confirm, mode=mode), tempfile.TemporaryDirectory() as d:
                    sends = []
                    r = self.rig(d, mode, confirm)
                    r.register('_SOUND_LIB', lambda c: None, extended=True)
                    ns = dict(rv={'fix_reselect': 'folder/a.gcode', 'start_confirm': confirm},
                              FIX_DONE=['folder/a.gcode'], reselect_wait={},
                              _moonraker_gcode=lambda script: sends.append(script) or True)
                    exec(code, ns)
                    self.assertEqual(1, len(sends))
                    self.assertIn('SAVE_VARIABLE VARIABLE=fix_reselect', sends[0])
                    self.assertIn('select the file explicitly', sends[0])
                    for forbidden in ('SDCARD_PRINT_FILE', '_SELECT_FILE', 'M23', 'M24', 'M9924'):
                        self.assertNotIn(forbidden, sends[0])
                    r.cmd(sends[0])
                    self.assertEqual([], r.calls)
                    self.assertIsNone(r.sd.current_file)
                    self.assertEqual('', r.p['save_variables']['variables']['fix_reselect'])

    def test_missing_file_cancel_turns_off_heat_even_on_native_failure(self):
        for inject in (False,True):
            with self.subTest(base_failure=inject), tempfile.TemporaryDirectory() as d:
                r=Rig(d);r.p['gcode_macro _STATE']['mode']='idle'
                r.p['save_variables']['variables'].update(start_confirm=True,preheat_on=True)
                r.p['extruder']['target'],r.p['heater_bed']['target']=205,55
                for name in ('_DIALOG_PEEK','_OPT_PROMPT_RESOLVE','_RESTORE_IDLE_TIMEOUT','_PRINT_CLEANUP','NOTIFY'):
                    r.register(name,lambda c:None,extended=True)
                with patch('logging.exception'),self.assertRaises(r.g.error):
                    r.cmd('SDCARD_PRINT_FILE FILENAME="missing.gcode"')
                if inject:
                    def fail(_):raise r.g.error('injected BASE cancel error')
                    r.register('CANCEL_PRINT_BASE',fail,extended=True)
                    with self.assertRaises(r.g.error):r.cmd('CANCEL_PRINT')
                    self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                else:
                    r.cmd('CANCEL_PRINT')
                    self.assertEqual('idle',r.p['gcode_macro _STATE']['mode'])
                self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
                self.assertIsNone(r.sd.current_file)
                self.assertEqual([],r.moves)


    def test_failed_explicit_switch_does_not_open_new_reader(self):
        from test_held_workflow import HeldWorkflow
        with tempfile.TemporaryDirectory() as d:
            helper=HeldWorkflow();r=helper.rig(d);held=r.sd.current_file
            def fail(_):raise r.g.error('injected reset error')
            r.register('SDCARD_RESET_FILE',fail,extended=True)
            try:
                with self.assertRaises(r.g.error):r.cmd('SDCARD_PRINT_FILE FILENAME="Scale/new.gcode"')
                self.assertIs(held,r.sd.current_file)
                self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                self.assertEqual([],r.moves)
            finally:
                if r.sd.current_file:r.sd.current_file.close();r.sd.current_file=None


    def test_homing_timeout_restores_idle_without_start_or_motion(self):
        # Current G28 guard expires after 900s; this is not a recovery lock.
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='homing'
            r.render('_HOMING_GUARD_OFF',kind='delayed_gcode')
            self.assertEqual('idle',r.p['gcode_macro _STATE']['mode'])
            self.assertEqual([],r.moves)
            self.assertIsNone(r.sd.current_file)
            self.assertFalse(any(n in ('BASE_SDCARD_PRINT_FILE','M24') for n,_ in r.events))


    def test_preheat_failure_does_not_start_and_load_check_turns_off_partial_heat(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='idle'
            r.p['save_variables']['variables'].update(start_confirm=True,preheat_on=True)
            for name in ('_DIALOG_PEEK','_OPT_PROMPT_RESOLVE','_UNIVERSAL_START_INTERCEPT','BASE_SDCARD_PRINT_FILE'):
                r.register(name,lambda c:None,extended=True)
            r.register('M25',lambda c:None)
            def fail(_):
                r.p['extruder']['target']=182
                raise r.g.error('injected partial preheat failure')
            r.register('_PREHEAT_SELECTED',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
            self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
            self.assertEqual(182,r.p['extruder']['target'])
            self.assertEqual(3,r.timers['_START_LOAD_CHECK'])
            self.assertEqual([],r.moves)
            r.render('_START_LOAD_CHECK',kind='delayed_gcode')
            self.assertEqual((0,0),(r.p['extruder']['target'],r.p['heater_bed']['target']))
            self.assertIsNone(r.sd.current_file)
            self.assertEqual('idle',r.p['gcode_macro _STATE']['mode'])


    def test_partial_preheat_failure_with_held_reader_preserves_file_and_reports(self):
        # _START_LOAD_CHECK does not switch off heat if a file remains held;
        # verify this actual limit rather than pretending it is a safety latch.
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'held.gcode';path.write_text('G1 X1\n')
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='waiting'
            held=path.open();r.sd.current_file=held;r.stats.state='paused'
            r.p['extruder']['target']=182
            try:
                r.render('_START_LOAD_CHECK',kind='delayed_gcode')
                self.assertIs(held,r.sd.current_file)
                self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                self.assertEqual(182,r.p['extruder']['target'])
                self.assertEqual(2,r.timers['_START_CONFIRM_WAITER'])
                self.assertTrue(any(n=='RESPOND' and 'preparation stopped' in v.get('MSG','').lower() for n,v in r.events))
                self.assertEqual([],r.moves)
            finally:
                held.close();r.sd.current_file=None

    def test_cancel_order_stops_heaters_before_native_cancel_and_reset(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'held.gcode';path.write_text('G1 X1\n')
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='waiting'
            r.p['extruder']['target']=180;r.p['heater_bed']['target']=60
            r.sd.current_file=path.open();r.stats.state='paused'
            observed=[]
            def native(_):observed.append(('cancel',r.p['extruder']['target'],r.p['heater_bed']['target']))
            def reset(_):observed.append(('reset',r.p['extruder']['target'],r.p['heater_bed']['target']))
            r.register('CANCEL_PRINT_BASE',native,extended=True)
            r.register('SDCARD_RESET_FILE',reset,extended=True)
            try:
                r.cmd('CANCEL_PRINT')
                self.assertEqual([('cancel',0,0),('reset',0,0)],observed)
                self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
                self.assertIsNotNone(r.sd.current_file)
                self.assertEqual([],r.moves)
            finally:
                if r.sd.current_file:r.sd.current_file.close()


    def test_mutation_automatic_selection_would_violate_completion_contract(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, 'idle', False)
            section = 'gcode_macro _SELECT_FILE'
            body = r.cfg.get(section, 'gcode')
            marker = 'RESPOND MSG="[Gen] File ready:'
            self.assertIn(marker, body)
            r.cfg.set(section, 'gcode', body.replace(marker,
                'SDCARD_PRINT_FILE FILENAME="{fn}"\n' + marker, 1))
            r.cmd(pp._sel_line({'gen_out': 1}, 'Range/job.gcode').strip())
            self.assertIn('BASE_SDCARD_PRINT_FILE', [n for n, _ in r.calls])



if __name__ == '__main__':
    unittest.main(verbosity=2)
