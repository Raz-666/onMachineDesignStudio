#!/usr/bin/env python3
"""Drive presets through pinned native handlers/SD reader; no physical approval."""
from copy import deepcopy
import configparser
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import tempfile
import unittest
from test_release88_unretract_extra import Rig,install as native_install,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
import menu_json_export as menu
ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'


def install(r):
    # Device dwell transport only; retain the real _PACE macro.
    r.register('G4',lambda c:r.device('G4',c));return native_install(r)


def historical(r):
    p=ROOT/'testfixtures/extruder_drive_26_89.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='a4492bb714e3547ab631c47569e136d487d4db4bbcdc8aa5a62e1f5123617644'
    c=configparser.RawConfigParser(interpolation=None);c.read(p)
    r.cfg.set('gcode_macro SET_EXTRUDER_DRIVE','gcode',c.get('gcode_macro SET_EXTRUDER_DRIVE','gcode'))


class DriveProfile(unittest.TestCase):
    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events)
        for typ in ('DIRECT','BOWDEN'):r.cmd('SET_EXTRUDER_DRIVE TYPE='+typ)
        self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})]*2,r.events[start:])

    def test_both_presets_modes_ignore_and_hop_policy_native_before_ram_and_saves(self):
        for mode in ('idle','printing','paused'):
            for ignore in (False,True):
                with tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);s=r.p['gcode_macro _STATE'];s.update(mode=mode,ignore_overrides=ignore);r.stats.state=mode;r.stats.filename='Flow/user.gcode'
                    sv=r.p['save_variables']['variables'];sv.update(zh_on=True,zh_height=.7,ov_unretract_extra=2.5)
                    before=deepcopy(s)
                    for typ,length,speed in (('bowden',4.5,30.),('direct',.6,40.),('BOWDEN',4.5,30.)):
                        start=len(r.events);hop=sv['zh_on'];r.cmd('SET_EXTRUDER_DRIVE TYPE='+typ)
                        self.assertEqual(dict(retract_length=length,retract_speed=speed,unretract_speed=speed,unretract_extra_length=.08),fr.get_status(0))
                        ev=r.events[start:];self.assertEqual(('SET_RETRACTION_BASE',dict(RETRACT_LENGTH=str(length),RETRACT_SPEED=str(int(speed)),UNRETRACT_SPEED=str(int(speed)))),ev[0])
                        for key,value in (('ret_len',length),('ret_spd',speed),('ret_unret',speed),('ret_unretx',.08)):self.assertEqual(value,s[key])
                        for pref,value in (('retract_len',length),('retract_speed',speed),('unretract_speed',speed)):
                            self.assertEqual(value,sv['ov_'+pref]);self.assertIs(True,sv['ov_'+pref+'_on'])
                        self.assertEqual(typ.upper(),sv['ov_drive']);self.assertEqual(False if typ.lower()=='direct'else hop,sv['zh_on']);self.assertEqual(.7,sv['zh_height'])
                        self.assertEqual(2.5,sv['ov_unretract_extra'])
                        for key in ('file_retract_len','file_retract_speed','live_retract_on','ignore_overrides'):self.assertEqual(before[key],s[key])

    def test_native_g10_g11_both_presets_preserve_extra_and_restore_motion(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for typ,length,speed in (('DIRECT',.6,40),('BOWDEN',4.5,30)):
                pos=deepcopy(r.p['gcode_move']);start=len(r.moves);r.cmd('SET_EXTRUDER_DRIVE TYPE='+typ+'\nG10\nG11')
                self.assertEqual([-length,round(length+.08,5)],[float(m['E'])for m in r.moves[start:]])
                self.assertEqual([speed*60]*2,[int(m['F'])for m in r.moves[start:]]);self.assertEqual(pos,r.p['gcode_move']);self.assertFalse(fr.is_retracted)

    def test_missing_type_unknown_parameters_and_bad_type_have_no_writes(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for p in ('','TYPE=bad','TYPO=1','TYPE=DIRECT TYPO=1','TYPE=BOWDEN EXTRA=0.1','TYPE=DIRECT LENGTH=1.2'):
                before=status(r,fr);start=len(r.events);r.cmd('SET_EXTRUDER_DRIVE '+p);self.assertEqual(before,status(r,fr))
                self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events[start:]))

    def test_real_missing_module_has_no_save_or_fabricated_success(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None)
            for typ in ('DIRECT','BOWDEN'):
                saved=deepcopy(r.p['save_variables']);state=deepcopy(r.p['gcode_macro _STATE']);start=len(r.events);r.cmd('SET_EXTRUDER_DRIVE TYPE='+typ)
                self.assertNotIn('firmware_retraction',r.p);self.assertEqual(saved,r.p['save_variables']);self.assertEqual(state,r.p['gcode_macro _STATE'])
                self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events[start:]))
                self.assertTrue(any(n=='RESPOND'and 'firmware_retraction'in p['MSG']for n,p in r.events[start:]))

    def test_invalid_native_extra_rejected_before_native_ram_and_storage(self):
        for value in (None,'bad',float('nan'),float('inf'),-1):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);fr.unretract_extra_length=value
                state=deepcopy(r.p['gcode_macro _STATE']);saved=deepcopy(r.p['save_variables']);before=(fr.retract_length,fr.retract_speed,fr.unretract_speed)
                r.cmd('SET_EXTRUDER_DRIVE TYPE=DIRECT');self.assertEqual(before,(fr.retract_length,fr.retract_speed,fr.unretract_speed));self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertEqual(saved,r.p['save_variables'])
                self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_native_failure_before_or_after_effect_does_not_save_or_mirror_or_claim_rollback(self):
        for after in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);state=deepcopy(r.p['gcode_macro _STATE']);saved=deepcopy(r.p['save_variables']);native=r.g.gcode_handlers['SET_RETRACTION_BASE']
                def fail(c):
                    if after:native(c)
                    raise r.g.error('injected drive native failure')
                r.register('SET_RETRACTION_BASE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('SET_EXTRUDER_DRIVE TYPE=DIRECT')
                self.assertEqual(.6 if after else .75,fr.retract_length);self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertEqual(saved,r.p['save_variables'])
                self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','RESPOND')for n,p in r.events))

    def test_save_failure_is_not_rolled_back_and_success_is_not_emitted(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);saved=deepcopy(r.p['save_variables']);native=r.g.gcode_handlers['SAVE_VARIABLE'];count=[]
            def fail(c):
                count.append(True)
                if len(count)==3:raise r.g.error('injected storage failure')
                native(c)
            r.register('SAVE_VARIABLE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SET_EXTRUDER_DRIVE TYPE=DIRECT')
            self.assertEqual(.6,fr.retract_length);self.assertEqual(.6,r.p['gcode_macro _STATE']['ret_len']);self.assertNotEqual(saved,r.p['save_variables'])
            self.assertFalse(any(n=='RESPOND'for n,p in r.events))

    def test_historical_fixture_bypasses_latch_and_saves_before_native_exception(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);r.f['active']=True;r.cmd('SET_EXTRUDER_DRIVE TYPE=DIRECT');self.assertEqual(.6,fr.retract_length);self.assertEqual('DIRECT',r.p['save_variables']['variables']['ov_drive'])
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r)
            def fail(c):raise r.g.error('injected historical failure')
            r.register('SET_RETRACTION_BASE',fail,extended=True)
            with self.assertRaises(r.g.error):r.cmd('SET_EXTRUDER_DRIVE TYPE=BOWDEN')
            self.assertEqual('BOWDEN',r.p['save_variables']['variables']['ov_drive']);self.assertEqual(.75,fr.retract_length)

    def test_actual_lcd_toggle_is_unchanged_and_both_directions_use_guarded_command(self):
        text=(ROOT/'menus/lcd_menues.cfg').read_bytes()
        # Freeze the actual drive toggle, not unrelated future menu edits.
        # This section's bytes match the .90 shipped archive (SHA below).
        matches=re.findall(rb'\[menu __main __preprint __motion __ret __drv\]\n.*?(?=\[menu|\Z)',text,flags=re.S)
        self.assertEqual(1,len(matches))
        self.assertEqual('7bd1a08165a160845d69e1c7086950a0a719d840f0118f0a9f058f285811276f',hashlib.sha256(matches[0]).hexdigest())
        actions=[n['gcode']for n in menu.parse_menu_cfg(ROOT/'menus/lcd_menues.cfg')if 'SET_EXTRUDER_DRIVE'in n.get('gcode','')]
        self.assertEqual(1,len(actions))
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for saved,want,length in (('direct','bowden',4.5),('bowden','direct',.6)):
                r.p['save_variables']['variables']['ov_drive']=saved
                commands=render_gcode(actions[0],r.p);self.assertIn('SET_EXTRUDER_DRIVE TYPE='+want,commands)
                r.cmd('\n'.join(commands));self.assertEqual(length,fr.retract_length)

    def test_all_six_paused_reject_without_native_ram_preference_or_move_changes(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:fr=install(r);self.blocked(r,fr)

    def test_running_native_sd_boundary_leaves_frozen_and_current_retraction_unchanged(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                fr=install(r);at={}
                def boundary(n,p):
                    if n=='G1'and float(p.get('E',0))>0:at['v']=status(r,fr);return True
                    return False
                r.interrupt(boundary,'SET_EXTRUDER_DRIVE TYPE=DIRECT\nPAUSE')
                self.assertEqual('paused',r.stats.state)
                for k in ('native','saved','moves'):self.assertEqual(at['v'][k],status(r,fr)[k])
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))

    def test_both_initial_heat_gates_keep_every_live_field_locked_for_six_tools(self):
        for case in CASES:
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(p)
                try:
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_native_pre_begin_first_reactor_yield_locks_all_six_file_families(self):
        for case in CASES:
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=install(r);r.start(p)
                try:
                    native=r.reactor.pause;seen=[];errors=[]
                    def first(*a):
                        r.reactor.pause=native
                        try:
                            self.assertEqual('printing',r.stats.state);self.assertFalse(r.f['active']);self.blocked(r,fr);seen.append(True)
                        except BaseException as e:errors.append(e)
                        return native(*a)
                    r.reactor.pause=first;r.finish()
                    if errors:raise errors[0]
                    self.assertEqual([True],seen);self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_cancel_cleanup_faults_cannot_change_live_values_until_successful_retry(self):
        for case in CASES:
            for fault,name in ((break_cancel,'CANCEL_PRINT_BASE'),(break_restore,'RESTORE_GCODE_STATE')):
                with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                    fr=install(r);native=fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.blocked(r,fr);self.assertFalse(any(results(r).values()))
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('SET_EXTRUDER_DRIVE TYPE=DIRECT')
                    self.assertEqual(.6,fr.retract_length);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('SET_EXTRUDER_DRIVE TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],render_gcode(r.cfg.get('gcode_macro SET_EXTRUDER_DRIVE','gcode'),r.p))


class CompactMenu(unittest.TestCase):
    def test_same_full_document_order_and_all_actions_as_old_exporter(self):
        with tempfile.TemporaryDirectory()as d:
            p=ROOT/'testfixtures/menu_json_export_26_89.py';self.assertEqual('cfb43c71a6d03f520318334bc1dcfd1fd72de7736b5eb36f6b7a355c909bb545',hashlib.sha256(p.read_bytes()).hexdigest())
            spec=importlib.util.spec_from_file_location('old_menu',p);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
            cfg=ROOT/'menus/lcd_menues.cfg';a=Path(d)/'old.json';b=Path(d)/'new.json'
            self.assertEqual(old.export(cfg,a),menu.export(cfg,b));self.assertEqual(json.loads(a.read_text()),json.loads(b.read_text()))
            self.assertEqual(json.dumps(json.loads(a.read_text()),ensure_ascii=False,separators=(',',':'))+'\n',b.read_text())
            self.assertLess(len(b.read_bytes()),len(a.read_bytes()))

    def test_shipped_external_and_embedded_payload_are_equal_full_documents(self):
        text=(ROOT/'web/index.html').read_text();pre='const EMBEDDED_MENU_JSON = ';start=text.index(pre)+len(pre);embedded,end=json.JSONDecoder().raw_decode(text,start)
        self.assertEqual(';',text[end]);self.assertEqual(json.loads((ROOT/'web/menu_structure.json').read_text()),embedded)
        self.assertEqual(menu.export(ROOT/'menus/lcd_menues.cfg'),embedded)

    def test_reembed_and_old_placeholder_are_deterministic_without_trailing_null(self):
        with tempfile.TemporaryDirectory()as d:
            html=Path(d)/'page.html';out=Path(d)/'menu.json';html.write_text('const EMBEDDED_MENU_JSON = /*EMBEDDED_MENU_JSON*/ null;')
            menu.export(ROOT/'menus/lcd_menues.cfg',out,html);first=html.read_bytes();menu.export(ROOT/'menus/lcd_menues.cfg',out,html);self.assertEqual(first,html.read_bytes())
            pre='const EMBEDDED_MENU_JSON = ';doc,end=json.JSONDecoder().raw_decode(html.read_text(),len(pre));self.assertEqual(';',html.read_text()[end:]);self.assertEqual(json.loads(out.read_text()),doc)


if __name__=='__main__':unittest.main(verbosity=2)
