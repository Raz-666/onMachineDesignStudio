#!/usr/bin/env python3
"""Real Klipper-dialect renders: quiet automatic diagnostics, not quiet safety.

No printer/network access. Quiet and verbose must emit identical non-console
commands (except the pre-existing fecho_* diagnostic cache). Native Klipper
command responses and klippy.log are deliberately outside this guarantee.
"""
import ast
from functools import lru_cache
from copy import deepcopy
from pathlib import Path
import re
import unittest
from jinja2 import Environment

ROOT = Path(__file__).resolve().parents[1]
ENV = Environment(variable_start_string='{', variable_end_string='}')


class Obj(dict):
    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError as exc:
            raise AttributeError(key) from exc


def obj(value):
    if isinstance(value, dict):
        return Obj({k: obj(v) for k, v in value.items()})
    return value


@lru_cache(maxsize=1)
def defaults():
    text = (ROOT / 'macros/01_state.cfg').read_text()
    block = text.split('\n[gcode_macro _STATE]\n', 1)[1].split('\n[', 1)[0]
    return {m[1]: ast.literal_eval(m[2].split('#', 1)[0].strip())
            for m in re.finditer(r'^variable_(\w+):\s*(.+)$', block, re.M)}


@lru_cache(maxsize=64)
def body(name, source=None):
    if source is None:
        file = '04_notify.cfg' if name in ('NOTIFY', 'SHOW_STATUS', 'SET_CONSOLE_VERBOSE') else (
            '10_live_tuning.cfg' if name in ('APPLY_TYPE', 'SET_PRESSURE_ADVANCE', 'SET_RETRACTION',
                                           'SET_GLOBAL_SPEED', 'SET_FLOW_RATE', 'SET_FAN_HARD', '_SET_PA')
            else '06_temp_controls.cfg')
        source = (ROOT / 'macros' / file).read_text()
    block = source.split('[gcode_macro ' + name + ']', 1)[1].split('\n[', 1)[0]
    return '\n'.join(line.split('#', 1)[0] for line in block.split('\ngcode:\n', 1)[1].splitlines())


def context(verbose=False, **updates):
    state = dict(defaults())
    state.update(mode='printing', layer=2, console_verbose=verbose,
                 f_fan_scale=0.6, g_speed_clean=100, global_flow=105,
                 feat_acc_active=1200, file_pa=0.04,
                 fov_wallouter=(1, 80, 1200, 98, 0.055),
                 fov_wallinner=(1, 90, 1500, 100, 0.04),
                 fova_shp_on=True, fova_shp_feat='wallouter')
    state.update(updates)
    sv = dict(ov_hotend_first_on=True, ov_hotend_first=230,
              ov_hotend_after_on=True, ov_hotend_after=235,
              ov_bed_on=True, ov_bed=70, ov_bed_after_on=True, ov_bed_after=65,
              ov_pa_on=True, ov_pa=0.055, ov_pa_smooth_on=True, ov_pa_smooth=0.04,
              ov_retract_len_on=True, ov_retract_len=0.8,
              ov_retract_speed_on=True, ov_retract_speed=30,
              ov_unretract_speed_on=True, ov_unretract_speed=25,
              ov_flow_on=True, ov_flow=105, first_layer_rules=True, first_layer_speed=75,
              material='PLA', preheat_hotend=182)
    return obj({'gcode_macro _STATE': state, 'save_variables': {'variables': sv},
                'extruder': {'target': 210, 'temperature': 200, 'pressure_advance': 0.04},
                'heater_bed': {'target': 60}, 'gcode_move': {'speed_factor': 1, 'extrude_factor': 1},
                'toolhead': {'homed_axes': 'xyz', 'max_accel': 3000},
                'configfile': {'settings': {'extruder': {'min_extrude_temp': 170}}},
                'input_shaper': {'shaper_freq_x': 40, 'shaper_freq_y': 45},
                'print_stats': {'state': 'printing'},
                'gcode_macro _MATERIALS': {'presets': {'PLA': {'hot1': 210, 'hot2': 215, 'bed1': 60, 'bed2': 55}}}})


@lru_cache(maxsize=64)
def compiled(name, source):
    return ENV.from_string(body(name, source))


def render(name, params, printer, source=None):
    def fail(message):
        raise ValueError(message)
    text = compiled(name, source).render(
        printer=printer, params=obj(params), action_raise_error=fail,
        action_respond_info=lambda message: 'RESPOND MSG="' + message + '"')
    return [line.strip() for line in text.splitlines() if line.strip()]


def physical(lines):
    return [line for line in lines if not line.startswith('RESPOND ') and 'VARIABLE=fecho_' not in line]


def apply_state(lines, printer):
    # Narrow test interpreter: applies only _STATE assignments between renders.
    # Never dispatches motion, heater, shell or network commands.
    for line in lines:
        m = re.fullmatch(r'SET_GCODE_VARIABLE MACRO=_STATE VARIABLE=(\w+) VALUE=(.+)', line)
        if m:
            printer['gcode_macro _STATE'][m[1]] = ast.literal_eval(m[2].strip("'"))


CASES = [('M104', {'S': '210'}), ('M109', {'S': '210'}),
         ('M140', {'S': '60'}), ('M190', {'S': '60'}),
         ('M106', {'S': '200'}), ('M204', {'S': '3000'}),
         ('M220', {'S': '100'}), ('M221', {'S': '100'}),
         ('SET_RETRACTION', {'RETRACT_LENGTH': '1.2', 'RETRACT_SPEED': '40'}),
         ('SET_PRESSURE_ADVANCE', {'ADVANCE': '0.08', 'SMOOTH_TIME': '0.06'}),
         ('APPLY_TYPE', {'TYPE': 'WALL-OUTER'})]


class ConsoleTests(unittest.TestCase):
    def test_default_is_quiet_and_not_persisted(self):
        self.assertIs(defaults()['console_verbose'], False)
        self.assertNotIn('SAVE_VARIABLE', body('SET_CONSOLE_VERBOSE'))
        p = context()
        del p['gcode_macro _STATE']['console_verbose']
        self.assertFalse(any(l.startswith('RESPOND ') for l in render('M106', {'S': '200'}, p)))

    def test_quiet_verbose_identical_commands_matrix(self):
        # Covers all changed interceptors, both override modes, first/later layer,
        # paused/idle, and fan LIVE/HOLD/SCALE plus off. No parameter weakened.
        for name, params in CASES:
            for ignore in (False, True):
                for layer in (1, 2):
                    for mode in ('printing', 'paused', 'idle'):
                        for fan in ({}, {'f_fan_live_on': True, 'f_fan_live': 80}, {'f_fan_hold': 40}):
                            with self.subTest(name=name, ignore=ignore, layer=layer, mode=mode, fan=fan):
                                p = context(ignore_overrides=ignore, layer=layer, mode=mode, **fan)
                                if name == 'SET_RETRACTION':
                                    p['firmware_retraction'] = obj(dict(retract_length=.75, retract_speed=35., unretract_speed=40., unretract_extra_length=.08))
                                q = deepcopy(p); q['gcode_macro _STATE']['console_verbose'] = True
                                self.assertEqual(physical(render(name, params, p)), physical(render(name, params, q)))
        for s in ('0', '1', '255', '300'):
            p = context(); q = context(True)
            self.assertEqual(physical(render('M106', {'S': s}, p)), physical(render('M106', {'S': s}, q)))

    def test_repeated_file_hot_path_has_no_r2_success_chatter(self):
        count = {False: 0, True: 0}
        by_macro = {False: {}, True: {}}
        commands = {False: [], True: []}
        for verbose in (False, True):
            p = context(verbose)
            # Positive firmware-retraction path only: minimal context elsewhere
            # deliberately remains without this optional module.
            p['firmware_retraction'] = obj(dict(retract_length=.75, retract_speed=35., unretract_speed=40., unretract_extra_length=.08))
            # 51 objects x 20 layers, not a real timing/MCU certification.
            for i in range(1020):
                for name, params in (('M106', {'S': str(100 + i % 100)}),
                                     ('SET_PRESSURE_ADVANCE', {'ADVANCE': '0.08'}),
                                     ('SET_RETRACTION', {'RETRACT_LENGTH': '1.2'})):
                    lines = render(name, params, p)
                    n = sum(l.startswith('RESPOND ') for l in lines)
                    count[verbose] += n
                    by_macro[verbose][name] = by_macro[verbose].get(name, 0) + n
                    commands[verbose].extend(physical(lines))
                    apply_state(lines, p)
        self.assertEqual(0, count[False])
        # PA now delegates to _SET_PA without an interceptor success echo;
        # fan/retraction diagnostics still respond when verbose.
        self.assertEqual(2040, count[True])
        self.assertEqual({'M106': 1020, 'SET_PRESSURE_ADVANCE': 0, 'SET_RETRACTION': 1020}, by_macro[True])
        self.assertEqual(commands[False], commands[True])

    def test_shaper_transitions_still_execute_and_restore(self):
        for verbose in (False, True):
            p = context(verbose)
            off = render('APPLY_TYPE', {'TYPE': 'WALL-OUTER'}, p)
            self.assertIn('SET_INPUT_SHAPER SHAPER_FREQ_X=0 SHAPER_FREQ_Y=0', off)
            apply_state(off, p)
            on = render('APPLY_TYPE', {'TYPE': 'WALL-INNER'}, p)
            self.assertIn('SET_INPUT_SHAPER SHAPER_FREQ_X=40.0 SHAPER_FREQ_Y=45.0', on)
            self.assertEqual(verbose, any('input shaper back ON' in l for l in on))
            self.assertEqual(verbose, any('input shaper OFF' in l for l in off))

    def test_verbose_feature_signature_dedupe_retained(self):
        p = context(True)
        first = render('APPLY_TYPE', {'TYPE': 'WALL-OUTER'}, p)
        self.assertTrue(any('[Feature]' in l for l in first))
        apply_state(first, p)
        self.assertFalse(any('[Feature]' in l for l in render('APPLY_TYPE', {'TYPE': 'WALL-OUTER'}, p)))

    def test_diagnostic_switch_strict_and_runtime_only(self):
        for enable in ('0', '1'):
            lines = render('SET_CONSOLE_VERBOSE', {'ENABLE': enable}, context())
            self.assertIn('SET_GCODE_VARIABLE MACRO=_STATE VARIABLE=console_verbose VALUE=' + str(enable == '1'), lines)
        for invalid in ('2', '-1', 'yes', '1.0', '', '0 RESPOND MSG=x'):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                render('SET_CONSOLE_VERBOSE', {'ENABLE': invalid}, context())
        self.assertIn('VALUE=False', render('SET_CONSOLE_VERBOSE', {}, context())[0])

    def test_notifications_and_live_feedback_are_not_muted(self):
        for level in ('info', 'warn', 'error', 'ok'):
            lines = render('NOTIFY', {'TEXT': 'Keep me visible', 'LEVEL': level}, context())
            self.assertTrue(any(l.startswith('RESPOND ') and 'Keep me visible' in l for l in lines))
            self.assertTrue(any(l.startswith('M117 ') for l in lines))
        for name, params in [('SET_GLOBAL_SPEED', {'PERCENT': '85'}),
                             ('SET_FLOW_RATE', {'PERCENT': '98'}),
                             ('SET_FAN_HARD', {'PERCENT': '55'})]:
            self.assertTrue(any(l.startswith('RESPOND ') for l in render(name, params, context(layer=2 if name == 'M221' else 1))), name)
        # File-origin M221 is intentionally quiet; LIVE feedback belongs to
        # SET_FLOW_RATE. Verify the physical redirect rather than inventing an echo.
        flow = render('M221', {'S': '90'}, context(layer=2))
        self.assertTrue(any(l.startswith('M99221 S105') for l in flow))
        self.assertFalse(any(l.startswith('RESPOND ') for l in flow))
        p = context(start_pending='as_legacy')
        self.assertTrue(any('waiting only up to' in l for l in render('M109', {'S': '230'}, p)))

        # Safety refusals remain visible even in quiet mode. Never silence a
        # missing-module diagnosis to satisfy the successful-hot-path count.
        for verbose in (False, True):
            p = context(verbose)
            self.assertNotIn('firmware_retraction', p)
            lines = render('SET_RETRACTION', {'RETRACT_LENGTH': '1.2'}, p)
            self.assertTrue(any(l.startswith('RESPOND ') and 'firmware_retraction' in l for l in lines))
            self.assertTrue(any(l.startswith('M117 ') for l in lines))
            self.assertFalse(any(l.startswith(('SET_RETRACTION_BASE', 'SET_GCODE_VARIABLE', 'SAVE_VARIABLE')) for l in lines))

    def test_smooth_only_redirect_and_heater_shutdown(self):
        p = context()
        p['save_variables'].variables['ov_pa_on'] = False
        lines = render('SET_PRESSURE_ADVANCE', {'SMOOTH_TIME': '0.08'}, p)
        self.assertIn('_SET_PA SMOOTH_TIME=0.04', lines)
        native = render('_SET_PA', {'SMOOTH_TIME': '0.04'}, p)
        self.assertIn('SET_PRESSURE_ADVANCE_BASE SMOOTH_TIME=0.04', native)
        self.assertFalse(any(l.startswith('RESPOND ') for l in lines))
        for name, base in (('M104', 'M99104'), ('M109', 'M99109'),
                           ('M140', 'M99140'), ('M190', 'M99190')):
            for verbose in (False, True):
                self.assertTrue(any(l.startswith(base + ' ') and 'S0' in l
                                    for l in render(name, {'S': '0'}, context(verbose))), name)

    def test_inventory_is_source_sites_not_native_or_lcd_output(self):
        from r2_console_audit import inventory
        report = inventory()
        self.assertEqual(report['total_sites'], sum(report['counts_by_kind'].values()))
        self.assertFalse(any(s['source'].startswith(('[', 'description:')) for s in report['sites']))
        self.assertTrue(any(s['section'] == 'gcode_macro NOTIFY' for s in report['sites']))
        self.assertFalse(any(s['kind'] == 'M117' for s in report['sites']))

    def test_mutation_detects_lost_fan_output(self):
        source = (ROOT / 'macros/06_temp_controls.cfg').read_text()
        mutant = source.replace('M99106 S{scaled}', '# removed output', 1)
        expected = physical(render('M106', {'S': '200'}, context()))
        with self.assertRaises(AssertionError):
            self.assertEqual(expected, physical(render('M106', {'S': '200'}, context(), mutant)))


if __name__ == '__main__':
    unittest.main()
