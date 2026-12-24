#!/usr/bin/env python3
"""Global saved-override clear: write-free SD guard, not a native reset.
Pinned real GCode/VirtualSD/PauseResume/retraction, simulated transport/UI.
"""
from copy import deepcopy
import ast,configparser,hashlib,json,tempfile,unittest
from pathlib import Path
from test_release88_unretract_extra import Rig,install as native,status
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
from test_override_flow_regressions import Obj,KEYS,printer,active_lines,template
ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Overwrite-Praeferenzen eingefroren - kein Clear'

def install(r):
    fr=native(r);r.register('NOTIFY',lambda c:r.events.append(('NOTIFY',dict(c.get_command_parameters()))),extended=True);return fr

def old_template():
    p=ROOT/'testfixtures/clear_overrides_26_93.cfg';meta=json.loads((ROOT/'docs-notes/verification-26.94/fixture.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256'];return template(str(p.relative_to(ROOT)),'CLEAR_OVERRIDES')

def historical(r):
    old_template();cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'testfixtures/clear_overrides_26_93.cfg');r.cfg.set('gcode_macro CLEAR_OVERRIDES','gcode',cfg.get('gcode_macro CLEAR_OVERRIDES','gcode'))

def plan(sv):
    return active_lines(old_template().render(printer=printer(Obj(sv)),params=Obj()))

def seed(r):
    sv=r.p['save_variables']['variables']
    for name in KEYS:sv.update({'ov_'+name:42.,'ov_'+name+'_on':True})
    for code in ('wallouter','wallinner','infillsparse','infillsolid','surfacetop','surfacebottom','bridge','gaps','support','ironing','skirt','brim','overhangperim','internalbridge','primetower','custom','travel')+tuple('c'+str(i)for i in range(1,10)):
        sv.update({'ovf_'+code+'_on':True,'ovf_'+code+'_flw':111.,'ovf_'+code+'_spd':73.,'ovf_'+code+'_acc':850.,'ovf_'+code+'_pa':.033})
    sv.update(ov_unretract_extra=2.5,unknown_profile_value='keep',material='PETG')
    return sv

def changes(lines):
    out=[]
    for line in lines:
        if line.startswith('SAVE_VARIABLE '):
            d=dict(w.split('=',1)for w in line.split()[1:]);out.append((d['VARIABLE'],ast.literal_eval(d['VALUE'])))
    return out

class ClearOverrides(unittest.TestCase):
    def blocked(self,r,fr):
        seed(r);before=status(r,fr);start=len(r.events);r.cmd('CLEAR_OVERRIDES');self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events[start:])

    def test_unlocked_plan_and_save_order_are_identical_to_old_source_all_modes(self):
        for mode in ('idle','printing','paused','finished'):
            for ignore in (False,True):
                with self.subTest(mode=mode,ignore=ignore),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);sv=seed(r);s=r.p['gcode_macro _STATE'];s.update(mode=mode,ignore_overrides=ignore);r.stats.state=mode;r.stats.filename='ordinary.gcode';before=status(r,fr);steps=changes(plan(sv));expected=dict(sv);expected.update(steps)
                    r.cmd('CLEAR_OVERRIDES');after=status(r,fr);self.assertEqual(expected,sv);self.assertEqual(steps,[(p['VARIABLE'],ast.literal_eval(p['VALUE']))for n,p in r.events if n=='SAVE_VARIABLE'])
                    for k in ('native','retracted','frozen','moves','hot','bed','motion'):self.assertEqual(before[k],after[k])
                    for k,v in before['state'].items():
                        if not k.startswith(('fov_','fova_')):self.assertEqual(v,after['state'][k],k)
                    self.assertEqual((0,73.,850.,100.,.033),s['fov_wallouter']);self.assertEqual((1,73.,850.,111.,.033),s['fov_travel']) # historical target list unchanged, not silently expanded
                    self.assertEqual('NOTIFY',r.events[-1][0]);self.assertIn('native Werte bleiben bestehen',r.events[-1][1]['TEXT']);self.assertNotIn('file prints 1:1',r.events[-1][1]['TEXT'])
                    self.assertLess(max(i for i,(n,p)in enumerate(r.events)if n=='SAVE_VARIABLE'),min(i for i,(n,p)in enumerate(r.events)if n=='SET_GCODE_VARIABLE'))

    def test_unlocked_rendered_commands_match_old_body_except_honest_success_text(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);seed(r);context=dict(printer=r.p,params=Obj());old=plan(r.p['save_variables']['variables']);new=active_lines(template('macros/07_start_confirm.cfg','CLEAR_OVERRIDES').render(**context));self.assertEqual(old[:-1],new[:-1]);self.assertTrue(new[-1].startswith('NOTIFY '));self.assertNotIn('file prints 1:1',new[-1])

    def test_unexpected_parameters_are_not_a_force_bypass(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);seed(r)
            for arg in ('FORCE=1','CONFIRM=1','NAME=retract_len','TYPO=bad'):
                before=status(r,fr);start=len(r.events);r.cmd('CLEAR_OVERRIDES '+arg);self.assertEqual(before,status(r,fr));self.assertTrue(any(n=='RESPOND'for n,p in r.events[start:]));self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','NOTIFY')for n,p in r.events[start:]))

    def test_native_module_is_not_required_or_invented_for_a_preference_only_clear(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None);seed(r);r.cmd('CLEAR_OVERRIDES');self.assertNotIn('firmware_retraction',r.p);self.assertFalse(r.p['save_variables']['variables']['ov_retract_len_on']);self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_native_g10_g11_and_retracted_latch_are_preserved(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);seed(r);r.cmd('G10');self.assertTrue(fr.is_retracted);r.cmd('CLEAR_OVERRIDES');self.assertTrue(fr.is_retracted);r.cmd('G11');self.assertEqual([-.75,.83],[float(m['E'])for m in r.moves]);self.assertEqual([2100,2400],[int(m['F'])for m in r.moves])

    def test_save_failures_before_or_after_effect_are_partial_not_transactions_no_success(self):
        for which in (1,18,43,66):
            for after in (False,True):
                with self.subTest(which=which,after=after),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);sv=seed(r);expected=dict(sv);steps=changes(plan(sv));self.assertEqual(66,len(steps));expected.update(steps[:which if after else which-1]);state=deepcopy(r.p['gcode_macro _STATE']);old=r.g.gcode_handlers['SAVE_VARIABLE'];count=[]
                    def fail(c):
                        count.append(True)
                        if len(count)==which:
                            if after:old(c)
                            raise r.g.error('injected clear storage failure')
                        old(c)
                    r.register('SAVE_VARIABLE',fail,extended=True)
                    with self.assertRaises(r.g.error):r.cmd('CLEAR_OVERRIDES')
                    self.assertEqual(expected,sv);self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertEqual(.75,fr.retract_length);self.assertFalse(any(n in ('NOTIFY','SET_GCODE_VARIABLE','SET_RETRACTION_BASE')for n,p in r.events))

    def test_printing_and_paused_reserved_prefix_status_lock_before_begin_no_false_normal_prefix_lock(self):
        for family in ('Flow','Smooth','PA','Retract','Temp','Iron'):
            for mode in ('printing','paused'):
                with tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=install(r);r.stats.state=mode;r.stats.filename=family+'/'+family+'-V1.gcode';r.f['active']=False;self.blocked(r,fr)
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);seed(r);r.stats.state='paused';r.stats.filename='Flow/user.gcode';r.cmd('CLEAR_OVERRIDES');self.assertFalse(r.p['save_variables']['variables']['ov_retract_len_on'])

    def test_historical_clear_changes_sd_preferences_and_claims_one_to_one_without_native_reset(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);sv=seed(r);r.f['active']=True;r.cmd('CLEAR_OVERRIDES');self.assertFalse(sv['ov_retract_len_on']);self.assertEqual(.75,fr.retract_length);self.assertIn('file prints 1:1',r.events[-1][1]['TEXT'])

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
                r.interrupt(boundary,'CLEAR_OVERRIDES\nPAUSE')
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
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('CLEAR_OVERRIDES')
                    self.assertEqual(.75,fr.retract_length);self.assertFalse(r.p['save_variables']['variables']['ov_retract_len_on']);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('CLEAR_OVERRIDES FORCE=1');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Kein Clear'],render_gcode(r.cfg.get('gcode_macro CLEAR_OVERRIDES','gcode'),r.p))



if __name__=='__main__':unittest.main(verbosity=2)
