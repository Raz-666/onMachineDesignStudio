#!/usr/bin/env python3
"""Baseline restore validation and rate prompt on pinned Klipper dispatch."""
from copy import deepcopy
import unittest
from test_release106_profile_writers import idle, snap


class BaselineValidation(unittest.TestCase):
    def test_invalid_consumed_data_never_writes_or_dismisses_prompt(self):
        fixtures = [
            ('flow', 'NaN'), ('pa_smooth', .3), ('machine_mcr', 1),
            ('machine_velocity', -1), ('fan', 101), ('bed_on', 'False'),
            ('hotend_first', 999), ('shaper_off_feat', 'x\nM104 S290'),
            ('feats', {'wallouter': [True, 100, 0, 100, '0.1\nM104 S290']}),
            ('feats', {'wallouter': [True]}), ('feats', []),
        ]
        for command in ('_OPT_RESTORE_BASELINE', '_OPT_PROMPT_NO', '_OPT_PROMPT_RESOLVE', '_PROFILE_APPLY SRC=depot'):
            for key,value in fixtures:
                with self.subTest(command=command, key=key, value=value), idle() as (r,fr):
                    r.p['configfile']['settings']['extruder']['max_temp']=250
                    r.p['gcode_macro _STATE']['opt_baseline'][key]=deepcopy(value)
                    r.timers['_OPT_PROMPT_HINT']=12
                    before=snap(r,fr); timers=deepcopy(r.timers);event_count=len(r.events)
                    with self.assertRaisesRegex(r.g.error,'Baseline rejected'):
                        r.cmd(command)
                    self.assertEqual(before,snap(r,fr));self.assertEqual(timers,r.timers)
                    self.assertEqual([],r.events[event_count:])
                    self.assertTrue(r.p['gcode_macro _STATE']['opt_pending'])

    def test_valid_and_legacy_restore_then_clear_prompt(self):
        for command in ('_OPT_PROMPT_NO','_OPT_PROMPT_RESOLVE'):
            with self.subTest(command=command), idle() as (r,fr), idle(old=True) as (o,fo):
                r.cmd(command);o.cmd(command)
                self.assertEqual(snap(o,fo),snap(r,fr))
                def saves(events):return [e for e in events if e[0]=='SAVE_VARIABLE']
                self.assertEqual(saves(o.events),saves(r.events))
                self.assertFalse(r.p['gcode_macro _STATE']['opt_pending'])
                self.assertGreater(next(i for i,e in enumerate(r.events) if e[0]=='SET_GCODE_VARIABLE' and e[1].get('VARIABLE')=='opt_pending'),
                                   max(i for i,e in enumerate(r.events) if e[0]=='SAVE_VARIABLE'))
        with idle() as (r,fr):
            state=r.p['gcode_macro _STATE'];state['opt_baseline']={'flow':95,'flow_on':True,'feats':{'wallouter':[True,80,0,100]},'machine_velocity':None}
            material=r.p['save_variables']['variables']['material']
            r.cmd('_OPT_PROMPT_NO')
            sv=r.p['save_variables']['variables']
            self.assertEqual(95,sv['ov_flow']);self.assertEqual(0,sv['ovf_wallouter_pa'])
            self.assertEqual(material,sv['material']);self.assertFalse(state['opt_pending'])

    def test_non_mapping_baseline_rejected_and_no_baseline_is_nonfatal(self):
        for invalid in ('not a mapping', '', []):
            with self.subTest(invalid=invalid), idle() as (r,fr):
                r.p['gcode_macro _STATE']['opt_baseline']=invalid
                before=snap(r,fr)
                with self.assertRaisesRegex(r.g.error,'invalid structure'):r.cmd('_OPT_PROMPT_NO')
                self.assertEqual(before,snap(r,fr))
        with idle() as (r,fr):
            r.p['gcode_macro _STATE']['opt_baseline']=0
            r.cmd('_OPT_PROMPT_NO')
            self.assertFalse(r.p['gcode_macro _STATE']['opt_pending'])
            self.assertFalse(any(n=='SAVE_VARIABLE' for n,p in r.events))

    def test_bad_cancelled_baseline_does_not_block_end_cleanup_tail(self):
        for invalid in ({'flow':'bad'}, 'broken'):
            with self.subTest(invalid=invalid), idle() as (r,fr):
                r.p['gcode_macro _STATE']['opt_baseline']=invalid
                r.stats.state='cancelled'
                r.register('_TEST_END_TAIL',lambda c:r.events.append(('END_TAIL',{})),extended=True)
                before=deepcopy(r.p['save_variables']['variables'])
                r.cmd('_OPT_END_CAPTURE\n_TEST_END_TAIL')
                self.assertEqual(before,r.p['save_variables']['variables'])
                self.assertTrue(any(n=='RESPOND' and 'restore skipped' in p.get('MSG','') for n,p in r.events))
                self.assertEqual('END_TAIL',r.events[-1][0])

    def test_invalid_baseline_during_print_end_reaches_heater_off_commands(self):
        with idle() as (r,fr):
            state=r.p['gcode_macro _STATE'];state.update(opt_baseline={'flow':'bad'},end_guard=False,mode='printing')
            r.p['toolhead']['homed_axes']=''
            r.p['save_variables']['variables'].update(heaters_off_at_end=True,cooldown_fan_time=0)
            r.stats.state='cancelled';r.stats.filename=''
            for name in ('_RESTORE_IDLE_TIMEOUT','_PRINT_CLEANUP','_SOUND_LIB'):
                r.register(name,lambda c:None,extended=True)
            for name in ('M99104','M99140'):
                r.register(name,lambda c,n=name:r.events.append((n,dict(c.get_command_parameters()))))
            r.cmd('PRINT_END')
            self.assertTrue(any(n=='RESPOND' and 'restore skipped' in p.get('MSG','') for n,p in r.events))
            for name in ('M99104','M99140'):
                self.assertTrue(any(n==name and p.get('S')=='0' for n,p in r.events),r.events)

    def test_shared_profile_and_baseline_field_lists_remain_aligned(self):
        import ast, re
        from pathlib import Path
        text=(Path(__file__).resolve().parents[1]/'macros/05_materials.cfg').read_text()
        profile=text.split('[gcode_macro _PROFILE_APPLY]',1)[1].split('[gcode_macro _PROFILE_SAVE]',1)[0]
        baseline=text.split('[gcode_macro _OPT_RESTORE_BASELINE]',1)[1].split('[gcode_macro _OPT_PROMPT_RESOLVE]',1)[0]
        def fields(body,name):
            return set(ast.literal_eval(re.search(r'{% set '+name+r' = (\[.*?\]) %}',body).group(1)))
        self.assertEqual(fields(profile,'number_keys')-{'zh_height'},fields(baseline,'number_keys'))
        self.assertEqual(fields(profile,'switch_keys')-{'zh_on'},fields(baseline,'switch_keys'))
        self.assertEqual(fields(profile,'feature_names'),fields(baseline,'feature_names'))

if __name__=='__main__':unittest.main()
