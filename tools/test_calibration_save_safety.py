#!/usr/bin/env python3
"""Real upstream ACCEPT decision and shipped Jinja save guards, device doubles only."""
import hashlib
import importlib.util
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from test_calibration_and_pause_guards import load_macro, render_gcode

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'analyse/klipper-referenz/manual_probe.py'
assert hashlib.sha256(REF.read_bytes()).hexdigest() == 'd8952593e9b921513413d6876ac211758a77bad866689e7c909a9e4da631371d'
spec = importlib.util.spec_from_file_location('klipper_manual_probe_reference', REF)
manual_probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manual_probe)


def printer():
    return {'gcode_macro _STATE': {'mode': 'idle'},
            'gcode_macro _FLOW_SD': {'active': False},
            'save_variables': {'variables': {'gen_busy': 0}},
            'print_stats': {'state': 'standby'},
            'manual_probe': {'is_active': True},
            'virtual_sdcard': {'is_active': False, 'file_path': None, 'file_position': 0},
            'configfile': {'save_config_pending': False, 'save_config_pending_items': {}}}


def macro(file, name, p, params=None):
    return render_gcode(load_macro(file, name), p, params)


class ProbeAcceptSafety(unittest.TestCase):
    def run_accept(self, p, success):
        # Execute the actual upstream decision/finalization with simulated devices.
        messages, results = [], []
        toolhead = SimpleNamespace(get_position=lambda: [10., 10., 4. if success else 5.])
        helper = manual_probe.ManualProbeHelper.__new__(manual_probe.ManualProbeHelper)
        helper.toolhead = toolhead
        helper.start_position = [10., 10., 5.]
        helper.manual_probe = SimpleNamespace(reset_status=lambda: p['manual_probe'].update(is_active=False))
        helper.gcode = SimpleNamespace(register_command=lambda *args, **kw: None)
        helper.get_kinematics_pos = lambda: [10., 10., 4.]
        def finalize(result):
            results.append(result)
            if result is not None:
                p['configfile']['save_config_pending'] = True
                p['configfile']['save_config_pending_items'] = {'probe': {'z_offset': '1.000'}}
        helper.finalize_callback = finalize
        helper.cmd_ACCEPT(SimpleNamespace(respond_info=messages.append))
        return results, messages

    def test_success_failure_and_old_pending_never_trigger_restart(self):
        for success in (True, False):
            for old in (False, True):
                with self.subTest(success=success, old=old):
                    p = printer()
                    p['configfile']['save_config_pending'] = old
                    p['configfile']['save_config_pending_items'] = {'extruder': {'rotation_distance': '30'}} if old else {}
                    first = macro('macros/12_maintenance.cfg', 'gcode_macro CALIBRATION_ACCEPT', p)
                    self.assertEqual(['ACCEPT', '_CALIBRATION_ACCEPT_RESULT'], first)
                    results, messages = self.run_accept(p, success)
                    self.assertEqual(success, results[0] is not None)
                    self.assertEqual(not success, bool(messages))
                    result = macro('macros/12_maintenance.cfg', 'gcode_macro _CALIBRATION_ACCEPT_RESULT', p)
                    self.assertFalse(any('SAVE_CONFIG' == line or 'UPDATE_DELAYED_GCODE' in line for line in result))
                    self.assertIn('Check Klipper response' if success or old else 'No config change', result[0])
        p = printer(); p['manual_probe']['is_active'] = False
        self.assertNotIn('ACCEPT', macro('macros/12_maintenance.cfg', 'gcode_macro CALIBRATION_ACCEPT', p))

    def test_system_save_checks_both_before_and_after_wait(self):
        p = printer(); p['manual_probe']['is_active'] = False
        p['configfile']['save_config_pending'] = True
        first = macro('macros/13_system.cfg', 'gcode_macro SYS_SAVE_CONFIG', p, {'CONFIRM': 1})
        self.assertIn('M400', first); self.assertIn('_SYS_SAVE_CONFIG_COMMIT', first)
        self.assertNotIn('SAVE_CONFIG', first)
        commit = lambda x: macro('macros/13_system.cfg', 'gcode_macro _SYS_SAVE_CONFIG_COMMIT', x)
        self.assertIn('SAVE_CONFIG', commit(p))
        for obj, key, value in [('manual_probe', 'is_active', True), ('virtual_sdcard', 'is_active', True),
                                ('print_stats', 'state', 'printing'), ('print_stats', 'state', 'error'),
                                ('gcode_macro _STATE', 'mode', 'starting'), ('configfile', 'save_config_pending', False)]:
            q = deepcopy(p); q[obj][key] = value
            with self.subTest(obj=obj, value=value): self.assertNotIn('SAVE_CONFIG', commit(q))
        for flag in ('active', 'abort_pending', 'cleanup_pending'):
            q = deepcopy(p); q['gcode_macro _FLOW_SD'][flag] = True
            self.assertNotIn('SAVE_CONFIG', commit(q))
        q = deepcopy(p); q['save_variables']['variables']['gen_busy'] = 1
        self.assertNotIn('SAVE_CONFIG', commit(q))
        self.assertNotIn('_SYS_SAVE_CONFIG_COMMIT', macro('macros/13_system.cfg', 'gcode_macro SYS_SAVE_CONFIG', q, {'CONFIRM': 1}))

    def test_compatibility_timer_and_lcd_never_schedule_restart(self):
        p = printer()
        lines = macro('macros/12_maintenance.cfg', 'delayed_gcode _SAVE_AFTER_CAL', p)
        self.assertFalse(any(x.startswith(('SAVE_CONFIG', 'UPDATE_DELAYED_GCODE')) for x in lines))
        for sec in ('menu __main __maint __level __accept', 'menu __main __maint __extruder __s3'):
            body = load_macro('menus/lcd_menues.cfg', sec)
            self.assertNotIn('_SAVE_AFTER_CAL', body)
        self.assertIn('CALIBRATION_ACCEPT', load_macro('menus/lcd_menues.cfg', 'menu __main __maint __level __accept'))

    def test_probe_and_generator_admission_are_mutually_exclusive(self):
        p = printer(); p['manual_probe']['is_active'] = False
        p['save_variables']['variables']['gen_busy'] = 1
        self.assertNotIn('G28', macro('macros/12_maintenance.cfg', 'gcode_macro CALIBRATE_PROBE_OFFSET', p))
        p['save_variables']['variables']['gen_busy'] = 0
        self.assertIn('G28', macro('macros/12_maintenance.cfg', 'gcode_macro CALIBRATE_PROBE_OFFSET', p))
        p['manual_probe']['is_active'] = True
        # action_raise_error is a Klipper action. Test rendering must provide it.
        import jinja2
        env = jinja2.Environment(variable_start_string='{', variable_end_string='}')
        env.globals['action_raise_error'] = lambda msg: 'DENIED'
        body = load_macro('macros/17_generator.cfg', 'gcode_macro _GEN_ACQUIRE_HOLD')
        out = env.from_string(body).render(printer=p)
        self.assertIn('DENIED', out)
        self.assertNotIn('SAVE_VARIABLE VARIABLE=gen_busy VALUE=1', out)

if __name__ == '__main__': unittest.main()
