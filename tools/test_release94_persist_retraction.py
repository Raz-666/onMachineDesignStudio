#!/usr/bin/env python3
"""Validate generic retraction preference writes before native acceptance/storage.
Packed build-time fonts are original bytes, never new or substitute outlines.
"""
from copy import deepcopy
import configparser,hashlib,json,lzma,tempfile,unittest
from pathlib import Path
from test_release88_unretract_extra import Rig,install,status
from test_release91_apply_retraction import arm
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'
PERSIST_MESSAGE='Kalib SD: Einstellungen eingefroren - keine Aenderung gespeichert'
FIELDS=(('retract_len','RETRACT_LENGTH',1.2),('retract_speed','RETRACT_SPEED',25.),('unretract_speed','UNRETRACT_SPEED',28.))


def historical(r):
    p=ROOT/'testfixtures/retract_preference_26_91.cfg'
    meta=json.loads((ROOT/'docs-notes/verification-26.92/fixture.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==meta['sha256']
    c=configparser.RawConfigParser(interpolation=None);c.read(p);r.cfg.set('gcode_macro SET_OVERRIDE_VALUE','gcode',c.get('gcode_macro SET_OVERRIDE_VALUE','gcode'))


class PersistRetraction(unittest.TestCase):
    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events)
        for name,key,value in FIELDS:r.cmd('SET_OVERRIDE_VALUE NAME='+name+' VALUE='+str(value))
        self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':PERSIST_MESSAGE})]*3,r.events[start:])

    def test_each_key_masks_modes_and_ignore_states_native_before_ram_and_two_saves(self):
        for mode in ('idle','printing','paused'):
            for ignore in (False,True):
                for mask in range(8):
                    for index,(name,key,value)in enumerate(FIELDS):
                        with self.subTest(mode=mode,ignore=ignore,mask=mask,name=name),tempfile.TemporaryDirectory()as d:
                            r=Rig(d);fr=install(r);arm(r,mask);s=r.p['gcode_macro _STATE'];s.update(mode=mode,ignore_overrides=ignore);r.stats.state=mode;r.stats.filename='ordinary.gcode'
                            before=fr.get_status(0);saved=deepcopy(r.p['save_variables']['variables']);s0=deepcopy(s);r.cmd('SET_OVERRIDE_VALUE NAME='+name.upper()+' VALUE='+str(value))
                            expected=dict(before);selected={}
                            for bit,(n,k,v)in enumerate(FIELDS):
                                if mask&(1<<bit)or index==bit:expected[k.lower()]=v;selected[k]=str(v)
                            self.assertEqual(expected,fr.get_status(0));self.assertEqual(('SET_RETRACTION_BASE',selected),r.events[0])
                            sv=r.p['save_variables']['variables'];self.assertEqual(dict(saved,**{'ov_'+name:value,'ov_'+name+'_on':True}),sv)
                            saves=[p for n,p in r.events if n=='SAVE_VARIABLE'];self.assertEqual([dict(VARIABLE='ov_'+name,VALUE=str(value)),dict(VARIABLE='ov_'+name+'_on',VALUE='True')],saves)
                            self.assertLess(next(i for i,(n,p)in enumerate(r.events)if n=='SET_GCODE_VARIABLE'),next(i for i,(n,p)in enumerate(r.events)if n=='SAVE_VARIABLE'))
                            for k in ('file_retract_len','file_retract_speed','live_retract_on','ignore_overrides'):self.assertEqual(s0[k],s[k])
                            for k,f in (('ret_len','retract_length'),('ret_spd','retract_speed'),('ret_unret','unretract_speed'),('ret_unretx','unretract_extra_length')):self.assertEqual(expected[f],s[k])

    def test_bad_new_value_or_parameters_cannot_save_enable_apply_or_claim_success(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r)
            for name,key,value in FIELDS:
                for raw in ('bad','nan','inf','-inf','-1')+(('0','.99')if name!='retract_len'else()):
                    before=status(r,fr);start=len(r.events);r.cmd('SET_OVERRIDE_VALUE NAME='+name+' VALUE='+raw)
                    self.assertEqual(before,status(r,fr));self.assertFalse(any(n in ('SAVE_VARIABLE','SET_RETRACTION_BASE','SET_GCODE_VARIABLE')for n,p in r.events[start:]))
                for suffix in ('',' VALUE=1.2 TYPO=1'):
                    before=status(r,fr);r.cmd('SET_OVERRIDE_VALUE NAME='+name+suffix);self.assertEqual(before,status(r,fr))

    def test_other_armed_corrupt_preference_refuses_before_changing_the_requested_preference(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);arm(r,7);r.p['save_variables']['variables']['ov_unretract_speed']=0
            before=status(r,fr);r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.3');self.assertEqual(before,status(r,fr));self.assertFalse(any(n in ('SAVE_VARIABLE','SET_RETRACTION_BASE','SET_GCODE_VARIABLE')for n,p in r.events))
            # Explicitly replacing the corrupt key repairs it; disabled stale values do not participate.
            r.cmd('SET_OVERRIDE_VALUE NAME=unretract_speed VALUE=30');self.assertEqual(30.,fr.unretract_speed)
            r.p['save_variables']['variables'].update(ov_retract_speed='bad',ov_retract_speed_on=False);r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=0');self.assertEqual(0.,fr.retract_length)

    def test_missing_module_missing_current_status_minima_and_sum_are_not_defaulted(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p.pop('firmware_retraction',None);state=deepcopy(r.p['gcode_macro _STATE']);saved=deepcopy(r.p['save_variables'])
            r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2');self.assertNotIn('firmware_retraction',r.p);self.assertEqual(saved,r.p['save_variables']);self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertTrue(any(n=='RESPOND'and 'firmware_retraction'in p['MSG']for n,p in r.events))
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);fr.unretract_speed=None;r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2');self.assertFalse(any(n=='SAVE_VARIABLE'for n,p in r.events))
            fr.unretract_speed=40.;fr.unretract_extra_length=1e308;r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1e308');self.assertFalse(any(n=='SAVE_VARIABLE'for n,p in r.events))
            fr.unretract_extra_length=.08
            for name,value in (('retract_len',0),('retract_speed',1),('unretract_speed',1),('retract_len',15),('retract_speed',120)):
                r.cmd('SET_OVERRIDE_VALUE NAME='+name+' VALUE='+str(value));self.assertEqual(float(value),r.p['save_variables']['variables']['ov_'+name])

    def test_native_exception_before_or_after_effect_never_saves_or_mirrors(self):
        for after in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);before=deepcopy(r.p['gcode_macro _STATE']);saved=deepcopy(r.p['save_variables']);native=r.g.gcode_handlers['SET_RETRACTION_BASE']
                def fail(c):
                    if after:native(c)
                    raise r.g.error('injected persistence native failure')
                r.register('SET_RETRACTION_BASE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2')
                self.assertEqual(1.2 if after else .75,fr.retract_length);self.assertEqual(before,r.p['gcode_macro _STATE']);self.assertEqual(saved,r.p['save_variables']);self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','RESPOND')for n,p in r.events))

    def test_storage_failure_after_native_and_ram_is_not_a_transaction_or_false_success(self):
        for which in (1,2):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.p['save_variables']['variables'].update(ov_retract_len=.7,ov_retract_len_on=False);native=r.g.gcode_handlers['SAVE_VARIABLE'];count=[]
                def fail(c):
                    count.append(True)
                    if len(count)==which:raise r.g.error('injected save failure')
                    native(c)
                r.register('SAVE_VARIABLE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2')
                self.assertEqual(1.2,fr.retract_length);self.assertEqual(1.2,r.p['gcode_macro _STATE']['ret_len']);self.assertEqual(.7 if which==1 else 1.2,r.p['save_variables']['variables']['ov_retract_len']);self.assertFalse(r.p['save_variables']['variables']['ov_retract_len_on']);self.assertFalse(any(n=='RESPOND'for n,p in r.events))

    def test_actual_g10_g11_and_ordinary_non_retract_generic_branch_stay_separate(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);pos=deepcopy(r.p['gcode_move']);r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2\nG10\nG11');self.assertEqual([-1.2,1.28],[float(m['E'])for m in r.moves]);self.assertEqual(pos,r.p['gcode_move'])
            before=fr.get_status(0);r.cmd('SET_OVERRIDE_VALUE NAME=flow VALUE=115');self.assertEqual(before,fr.get_status(0));self.assertEqual(115.,r.p['save_variables']['variables']['ov_flow'])

    def test_historical_setter_stores_invalid_value_and_changes_preferences_while_sd_locked(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=install(r);historical(r);r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=-1');self.assertEqual(-1.,r.p['save_variables']['variables']['ov_retract_len']);self.assertTrue(r.p['save_variables']['variables']['ov_retract_len_on']);self.assertEqual(.75,fr.retract_length)
            r.f['active']=True;r.cmd('SET_OVERRIDE_VALUE NAME=retract_speed VALUE=25');self.assertEqual(25.,r.p['save_variables']['variables']['ov_retract_speed']);self.assertEqual(35.,fr.retract_speed)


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
                r.interrupt(boundary,'SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2\nPAUSE')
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
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=1.2')
                    self.assertEqual(1.2,fr.retract_length);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=install(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('SET_OVERRIDE_VALUE NAME=retract_len VALUE=bad TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':PERSIST_MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],render_gcode(r.cfg.get('gcode_macro _SET_OV_RETRACT','gcode'),r.p))

if __name__=='__main__':unittest.main(verbosity=2)
