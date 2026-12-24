#!/usr/bin/env python3
"""Explicit rate-question escape through pinned parser, all devices simulated."""
from copy import deepcopy
import unittest
from test_release106_profile_writers import idle


class KeepCurrent(unittest.TestCase):
    def prepare(self,r):
        s=r.p['gcode_macro _STATE']
        s.update(mode='idle',opt_pending=True,opt_prompt_seq=7,opt_baseline={'flow':'invalid'},gen_arm='')
        r.stats.state='standby';r.stats.filename=''
        r.register('_UI_SOUND',lambda c:None,extended=True)
        return s

    def test_two_presses_keep_every_setting_and_never_start(self):
        with idle() as (r,fr):
            s=self.prepare(r);sv=deepcopy(r.p['save_variables']['variables'])
            before_native=deepcopy(fr.get_status(0));targets=(r.p['extruder']['target'],r.p['heater_bed']['target'])
            r.cmd('OPT_KEEP_CURRENT');self.assertEqual('',s['gen_arm'])
            r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            self.assertEqual('opt_keep_current_7',s['gen_arm']);self.assertTrue(s['opt_pending'])
            self.assertEqual({'flow':'invalid'},s['opt_baseline'])
            r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            self.assertFalse(s['opt_pending']);self.assertEqual(0,s['opt_baseline']);self.assertEqual('',s['gen_arm'])
            self.assertEqual(sv,r.p['save_variables']['variables']);self.assertEqual(before_native,fr.get_status(0))
            self.assertEqual(targets,(r.p['extruder']['target'],r.p['heater_bed']['target']))
            self.assertEqual([],r.moves);self.assertIsNone(r.sd.current_file)
            self.assertFalse(any(n in ('SAVE_VARIABLE','SDCARD_PRINT_FILE','_GEN_QUEUE_INTAKE') for n,p in r.events))
            self.assertTrue(any(n=='RESPOND' and 'no copy created' in p.get('MSG','') for n,p in r.events))

    def test_recovery_from_rejected_restore_allows_later_explicit_profile_load(self):
        with idle() as (r,fr):
            s=self.prepare(r);sv=deepcopy(r.p['save_variables']['variables'])
            with self.assertRaisesRegex(r.g.error,'Keep current 2x'):r.cmd('_OPT_PROMPT_NO')
            self.assertTrue(s['opt_pending']);self.assertEqual(sv,r.p['save_variables']['variables'])
            r.cmd('OPT_KEEP_CURRENT CONFIRM=1');r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            self.assertEqual(sv,r.p['save_variables']['variables'])
            r.cmd('_PROFILE_APPLY SRC=depot')
            self.assertEqual('PETG',r.p['save_variables']['variables']['material'])
            self.assertFalse(s['opt_pending'])

    def test_new_question_does_not_inherit_armed_confirmation(self):
        with idle() as (r,fr):
            s=self.prepare(r);r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            r.p['save_variables']['variables']['opt_snap']='different'
            r.cmd('_OPT_END_ASK')
            self.assertEqual(8,s['opt_prompt_seq'])
            r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            self.assertTrue(s['opt_pending']);self.assertEqual('opt_keep_current_8',s['gen_arm'])
            r.cmd('OPT_KEEP_CURRENT CONFIRM=1');self.assertFalse(s['opt_pending'])

    def test_busy_and_calibration_guards_do_not_consume_armed_confirmation(self):
        for case in ('active','abort_pending','cleanup_pending','printing','paused','mode','sd','held'):
            with self.subTest(case=case),idle() as (r,fr):
                s=self.prepare(r);r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
                if case in ('active','abort_pending','cleanup_pending'):r.f[case]=True
                elif case in ('printing','paused'):r.stats.state=case
                elif case=='mode':s['mode']='starting'
                elif case=='held':
                    source=r.root/'held.gcode';source.write_text('G1 X1\n');r.sd.current_file=source.open()
                else:r.sd.work_timer=object()
                before=deepcopy(s);sv=deepcopy(r.p['save_variables']['variables'])
                r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
                self.assertEqual(before,s);self.assertEqual(sv,r.p['save_variables']['variables'])
                self.assertTrue(s['opt_pending'])
                if case=='sd':r.sd.work_timer=None
                if case=='held':r.sd.current_file.close();r.sd.current_file=None

    def test_confirmation_expires_and_unknown_status_is_rejected(self):
        with idle() as (r,fr):
            s=self.prepare(r);r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            r.render('_GEN_ARM_CLEAR',kind='delayed_gcode')
            self.assertEqual('',s['gen_arm'])
            r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            self.assertTrue(s['opt_pending']);self.assertEqual('opt_keep_current_7',s['gen_arm'])
            r.stats.state='unknown'
            before=deepcopy(s);r.cmd('OPT_KEEP_CURRENT CONFIRM=1');self.assertEqual(before,s)

    def test_menu_and_web_export_offer_explicit_action(self):
        import configparser,json
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]
        config=configparser.RawConfigParser(interpolation=None,strict=False)
        config.read(root/'menus/lcd_menues.cfg')
        self.assertEqual('OPT_KEEP_CURRENT CONFIRM=1',config.get('menu __main __endq __keep','gcode').strip())
        tree=json.loads((root/'web/menu_structure.json').read_text())['tree'];nodes={}
        def walk(node):
            nodes[node['id']]=node
            for child in node.get('children',[]):walk(child)
        walk(tree)
        self.assertEqual(['OPT_KEEP_CURRENT CONFIRM=1'],nodes['__main __endq __keep']['gcode'])
        self.assertIn('opt_pending',nodes['__main __endq']['enable'])

    def test_no_question_does_not_arm_or_touch_preferences(self):
        with idle() as (r,fr):
            s=self.prepare(r);s['opt_pending']=False
            before=deepcopy(s);r.cmd('OPT_KEEP_CURRENT CONFIRM=1')
            self.assertEqual(before,s)

if __name__=='__main__':unittest.main()
