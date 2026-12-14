#!/usr/bin/env python3
"""Profile preflight through pinned Klipper dispatcher, devices simulated."""
from copy import deepcopy
import unittest
from test_release105_profile_load import idle, snapshot


class ProfileValidation(unittest.TestCase):
    def check_invalid(self, mutation, source='depot'):
        with idle() as (r, fr):
            sv = r.p['save_variables']['variables']
            paths = {'default': sv['default_preset_1'], 'depot': sv['depot_preset'],
                     'file': sv['file_profiles']['part.gcode']['pre'], 'opt': sv['opt_baked']}
            mutation(paths[source])
            r.p['gcode_macro _STATE']['opt_pending'] = True
            r.p['save_variables']['variables']['opt_baseline'] = {'flow': 77}
            before = snapshot(r, fr); start = len(r.events)
            args = {'default': 'SRC=default N=1', 'depot': 'SRC=depot',
                    'file': 'SRC=file FILE=part.gcode WHICH=pre', 'opt': 'SRC=opt'}[source]
            with self.assertRaises(r.g.error): r.cmd('_PROFILE_APPLY ' + args)
            self.assertEqual(before, snapshot(r, fr))
            self.assertEqual([], r.events[start:])

    def test_corruption_all_four_sources_no_partial_write_native_or_prompt(self):
        for source in ('default', 'depot', 'file', 'opt'):
            for key, value in (('flow', -1), ('pa', 'NaN'), ('pa_smooth', .201),
                               ('machine_velocity', 'inf'), ('machine_mcr', 1),
                               ('machine_scv', -1), ('machine_accel_cap', -1),
                               ('fan', 101), ('bed_on', 'False'), ('retract_speed', 0),
                               ('material', 'PLA\nM104 S290'), ('drive', 'direct\" VALUE=True'),
                               ('shaper_off_feat', "x'\nM104 S290"), ('overrides', '3')):
                with self.subTest(source=source, key=key):
                    self.check_invalid(lambda p, k=key, v=value: p.update({k:v}), source)

    def test_feature_shape_flags_and_all_numeric_fields_rejected_before_effects(self):
        for feature in ([True], [True, 100, 0, 100, 'bad'], [True, 100, 0, -1],
                        ['True', 100, 0, 100], [True, float('nan'), 0, 100],
                        [True, 100, float('inf'), 100], 'bad', {'foo': 'bar'}):
            with self.subTest(feature=feature):
                self.check_invalid(lambda p, v=feature: p.update(feats={'wallouter':v}))
        self.check_invalid(lambda p: p.update(feats=[]))

    def test_temperatures_use_actual_heater_max_and_no_mask_bypass(self):
        for heater, key in (('heater_bed', 'bed'), ('extruder', 'hotend_first')):
            with idle() as (r, fr):
                r.p['configfile']['settings'].setdefault(heater, {})['max_temp'] = 100
                sv = r.p['save_variables']['variables']; sv['depot_preset'][key] = 101
                sv['depot_preset'][key + '_on'] = False
                before = snapshot(r, fr)
                with self.assertRaises(r.g.error): r.cmd('_PROFILE_APPLY SRC=depot')
                self.assertEqual(before, snapshot(r, fr))

    def test_legacy_missing_fields_and_four_value_feature_still_load(self):
        with idle() as (r, fr):
            d = r.p['save_variables']['variables']['depot_preset']
            d.clear(); d.update(material='PLA', feats={'wallouter':[True, 80, 300, 98]})
            r.cmd('_PROFILE_APPLY SRC=depot')
            sv = r.p['save_variables']['variables']
            self.assertEqual(80., sv['ovf_wallouter_spd'])
            self.assertEqual(0., sv['ovf_wallouter_pa'])
            self.assertEqual('PLA', sv['material'])

    def test_auto_load_never_claims_success_after_rejection(self):
        with idle() as (r, fr):
            sv = r.p['save_variables']['variables']
            sv['file_profiles']['part.gcode']['pre']['feats']['wallouter'][4] = 'not-a-number'
            before = deepcopy(sv); start = len(r.events)
            with self.assertRaises(r.g.error): r.cmd('FILE_PROFILE_AUTO FILE=part.gcode')
            self.assertEqual(before, sv)
            self.assertFalse(any(n == 'RESPOND' and 'applied for' in p.get('MSG','') for n,p in r.events[start:]))

    def test_caller_rejection_preserves_confirmation_and_file_flags(self):
        for cmd, path, arm in (('LOAD_DEPOT_PRESET CONFIRM=1', 'depot', 'pld'),
                               ('FILE_PROFILE_LOAD FILE=part.gcode CONFIRM=1', 'file', 'plf'),
                               ('FILE_PROFILE_AUTO FILE=part.gcode', 'file', '')):
            with self.subTest(cmd=cmd), idle() as (r, fr):
                sv = r.p['save_variables']['variables']
                profile = sv['depot_preset'] if path == 'depot' else sv['file_profiles']['part.gcode']['pre']
                profile['flow'] = 'bad'
                r.p['gcode_macro _STATE']['gen_arm'] = arm
                r.timers['_GEN_ARM_CLEAR'] = 10
                before = snapshot(r, fr); start = len(r.events)
                with self.assertRaises(r.g.error): r.cmd(cmd)
                self.assertEqual(before, snapshot(r, fr))
                self.assertEqual([], r.events[start:])

    def test_legacy_material_name_and_enabled_missing_values(self):
        with idle() as (r, fr):
            sv = r.p['save_variables']['variables']
            sv['depot_preset']['material'] = 'PLA+ Pro 1.75'
            r.cmd('_PROFILE_APPLY SRC=depot')
            self.assertEqual('PLA+ Pro 1.75', sv['material'])
        for key in ('flow', 'retract_speed', 'unretract_speed', 'accel', 'velocity'):
            def mutation(p):
                p.pop(key, None); p[key + '_on'] = True
            with self.subTest(key=key): self.check_invalid(mutation)

    def test_material_preset_validation_before_any_save(self):
        for key, value in (('bed1', 'bad'), ('hot1', float('inf')), ('pasmooth', .21),
                           ('flow', 0), ('retspd', 0), ('unret', -1), ('fan', 101)):
            with self.subTest(key=key), idle() as (r, fr):
                sv = r.p['save_variables']['variables']; sv['mat_petg_' + key] = value
                before = snapshot(r, fr); start = len(r.events)
                with self.assertRaises(r.g.error): r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=1')
                self.assertEqual(before, snapshot(r, fr)); self.assertEqual([], r.events[start:])
        with idle() as (r, fr):
            sv = r.p['save_variables']['variables']; sv['mat_petg_hot1'] = 251
            r.p['configfile']['settings'].setdefault('extruder', {})['max_temp'] = 250
            before = snapshot(r, fr)
            with self.assertRaises(r.g.error): r.cmd('SET_MATERIAL MATERIAL=PETG')
            self.assertEqual(before, snapshot(r, fr))
            r.cmd('SET_MATERIAL MATERIAL=PETG APPLY_PRESET=0')
            self.assertEqual('PETG', sv['material'])

    def test_successful_callers_keep_historical_final_state_and_saved_values(self):
        for cmd in ('LOAD_DEPOT_PRESET', 'FILE_PROFILE_LOAD FILE=part.gcode',
                    'FILE_PROFILE_AUTO FILE=part.gcode'):
            with self.subTest(cmd=cmd), idle() as (r, fr), idle(old=True) as (o, fo):
                r.cmd(cmd); o.cmd(cmd)
                self.assertEqual(snapshot(o, fo), snapshot(r, fr))
                saved = lambda events: [e for e in events if e[0] in ('SAVE_VARIABLE', 'SET_VELOCITY_LIMIT')]
                self.assertEqual(saved(o.events), saved(r.events))
                if cmd.startswith('FILE_PROFILE_AUTO'):
                    apply_end = max(i for i, e in enumerate(r.events) if e[0] == 'SAVE_VARIABLE')
                    success = next(i for i, e in enumerate(r.events) if e[0] == 'RESPOND' and 'applied for' in e[1].get('MSG',''))
                    self.assertGreater(success, apply_end)

    def test_optimized_replay_rejection_does_save_raw_snapshot_first(self):
        # Klipper's SAVE_VARIABLE performs literal_eval; the outer replay has to
        # store SNAP before _PROFILE_APPLY can read and validate its dictionary.
        with idle() as (r, fr):
            sv = r.p['save_variables']['variables']; before = deepcopy(sv)
            with self.assertRaises(r.g.error):
                r.cmd("_OPT_BAKED SNAP=\"{'material':'PETG','flow':-1}\"")
            self.assertEqual({'material':'PETG', 'flow':-1}, sv.pop('opt_baked'))
            before.pop('opt_baked'); self.assertEqual(before, sv)
            self.assertFalse(any(n == 'RESPOND' and 'optimized values applied' in p.get('MSG','') for n,p in r.events))

    def test_previous_source_would_silently_convert_bad_number_to_zero(self):
        with idle(old=True) as (r, fr):
            sv = r.p['save_variables']['variables']; sv['depot_preset']['flow'] = 'not-a-number'
            r.cmd('_PROFILE_APPLY SRC=depot')
            self.assertEqual(0., sv['ov_flow'])

if __name__ == '__main__': unittest.main(verbosity=2)
