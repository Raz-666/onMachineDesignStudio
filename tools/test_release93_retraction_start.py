#!/usr/bin/env python3
"""Retraction start routing/native acceptance, with doubled non-retraction hardware."""
from copy import deepcopy
import configparser,hashlib,json,tempfile,unittest
from pathlib import Path
from test_release88_unretract_extra import Rig,install,status
from test_release91_apply_retraction import arm
from test_release80_calibration_heat import CASES,rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore
from test_calibration_and_pause_guards import render_gcode
ROOT=Path(__file__).resolve().parents[1]
MESSAGE='Kalib SD: Retract eingefroren - keine Live-Aenderung'


def setup(r,with_native=True):
    fr=install(r)if with_native else None;arm(r,7)
    # Actual configured values deliberately differ from native and saved values.
    r.p['configfile']['settings']['firmware_retraction']=dict(retract_length=.9,retract_speed=31.,unretract_speed=47.)
    r.p['toolhead']['axis_maximum']=dict(x=235,y=235,z=250)
    r.p['save_variables']['variables'].update(mesh_mode='OFF',start_confirm=True)
    # Infrastructure/device boundaries only. PRINT_START, waiter, _RUN,
    # _LIVE_RESET, SET_RETRACTION, _START_RETRACTION and native handlers stay real.
    for name in ('_OPT_PROMPT_RESOLVE','_OPT_SNAP_WRITE','_PURGE_SMART','_PRIME_LINE',
                 '_DIALOG_PEEK','_SOUND_LIB','_WAIT_IDLE_RESTORE','_CALIBRATE_MESH_PROFILE',
                 'LOAD_MESH_PROFILE','TEMPERATURE_WAIT','_SYNC_OV_ACCEL'):
        r.register(name,lambda c,n=name:r.events.append((n,dict(c.get_command_parameters()))),extended=True)
    for name in ('G28','G0','G4','M107'):
        r.register(name,lambda c,n=name:r.events.append((n,dict(c.get_command_parameters()))))
    return fr


def historical(r):
    p=ROOT/'testfixtures/retraction_start_26_90.cfg'
    assert hashlib.sha256(p.read_bytes()).hexdigest()=='f60dcd6771ad2df5b44dfa6f3047670d76d0e9b8cb750f74cc115f82aa73a14e'
    cfg=configparser.RawConfigParser(interpolation=None);cfg.read(p)
    for name in ('PRINT_START','_RUN_PRINT_START','_APPLY_OVERRIDES_CORE'):
        r.cfg.set('gcode_macro '+name,'gcode',cfg.get('gcode_macro '+name,'gcode'))


class RetractionStart(unittest.TestCase):
    def blocked(self,r,fr):
        before=status(r,fr);start=len(r.events);r.cmd('_START_RETRACTION APPLY=1')
        self.assertEqual(before,status(r,fr));self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events[start:])

    def test_open_dialog_never_applies_saved_retraction_and_cancel_keeps_native(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);before=fr.get_status(0);r.cmd('PRINT_START')
            self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode']);self.assertEqual(before,fr.get_status(0))
            self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))
            r.cmd('CANCEL_PENDING_PRINT');self.assertEqual(before,fr.get_status(0))

    def test_apply_and_stale_ignore_matrix_uses_each_configured_unretract_speed(self):
        for apply in (0,1):
            for ignore in (False,True):
                for mask in range(8):
                    with self.subTest(apply=apply,ignore=ignore,mask=mask),tempfile.TemporaryDirectory()as d:
                        r=Rig(d);fr=setup(r);arm(r,mask);r.p['gcode_macro _STATE']['ignore_overrides']=ignore
                        r.cmd('_START_RETRACTION APPLY='+str(apply));expected=dict(retract_length=.9,retract_speed=31.,unretract_speed=47.,unretract_extra_length=.08)
                        for bit,(field,value)in enumerate((('retract_length',1.2),('retract_speed',25.),('unretract_speed',28.))):
                            if apply and mask&(1<<bit):expected[field]=value
                        self.assertEqual(expected,fr.get_status(0));self.assertEqual('SET_RETRACTION_BASE',r.events[0][0])
                        for key,field in (('ret_len','retract_length'),('ret_spd','retract_speed'),('ret_unret','unretract_speed'),('ret_unretx','unretract_extra_length')):self.assertEqual(expected[field],r.p['gcode_macro _STATE'][key])
                        self.assertFalse(any(n=='SAVE_VARIABLE'for n,p in r.events))

    def test_complete_marked_start_pending_as_sliced_or_takeover_ignores_old_flag(self):
        for pending,apply in (('as_sliced',0),('overrides',1),('as_legacy',1)):
            for ignore in (False,True):
                with self.subTest(pending=pending,ignore=ignore),tempfile.TemporaryDirectory()as d:
                    r=Rig(d);fr=setup(r);s=r.p['gcode_macro _STATE'];s.update(mode='printing',start_pending=pending,ignore_overrides=ignore);r.stats.state='printing';r.stats.filename='normal.gcode'
                    r.cmd('PRINT_START');self.assertEqual(1.2 if apply else .9,fr.retract_length);self.assertEqual(28. if apply else 47.,fr.unretract_speed)
                    self.assertEqual(not bool(apply),s['ignore_overrides']);self.assertEqual('printing',s['mode'])
                    self.assertEqual(1,sum(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_marked_dialog_waiter_both_decisions_route_to_the_same_native_policy(self):
        for decision,apply in (('as_sliced',0),('with_overrides',1),('as_legacy',1)):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=setup(r);r.cmd('PRINT_START');r.p['save_variables']['variables']['start_decision']=decision
                r.render('_START_CONFIRM_WAITER',kind='delayed_gcode')
                self.assertEqual(1.2 if apply else .9,fr.retract_length);self.assertEqual(28. if apply else 47.,fr.unretract_speed)

    def test_print_start_preserves_file_pa_and_clears_previous_job_pins(self):
        for pending,known,file_pa,expect in (('as_sliced',True,0.,0.),
                                             ('as_sliced',True,.04,.04),
                                             ('as_sliced',False,0.,.09),
                                             ('as_legacy',True,.04,.17)):
            with self.subTest(pending=pending,known=known,file_pa=file_pa),tempfile.TemporaryDirectory() as d:
                r=Rig(d);setup(r);sv=r.p['save_variables']['variables'];sv.update(ov_pa_on=True,ov_pa=.17)
                r.p['configfile']['settings']['extruder']['pressure_advance']=.09
                s=r.p['gcode_macro _STATE'];s.update(mode='printing',start_pending=pending,
                    file_pa=file_pa,file_pa_known=known,live_pa=.14,ignore_overrides=False)
                r.stats.state='printing';r.stats.filename='normal.gcode'
                r.cmd('PRINT_START')
                self.assertEqual(expect,r.p['extruder']['pressure_advance'])
                self.assertEqual(file_pa,s['file_pa']);self.assertEqual(known,s['file_pa_known'])
                self.assertEqual(-1,s['live_pa'])

    def test_no_dialog_starts_as_sliced_without_early_preference_application(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);r.p['save_variables']['variables']['start_confirm']=False;r.cmd('PRINT_START')
            self.assertEqual(.9,fr.retract_length);self.assertEqual(47.,fr.unretract_speed);self.assertEqual(1,sum(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_invalid_enabled_values_preflight_before_any_home_heater_or_other_writes(self):
        for invalid in ('bad',None,float('nan'),float('inf'),-1):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=setup(r);r.p['save_variables']['variables']['ov_retract_len']=invalid;before=fr.get_status(0);state=deepcopy(r.p['gcode_macro _STATE'])
                with self.assertRaises(r.g.error):r.cmd('_RUN_PRINT_START APPLY=1')
                self.assertEqual([],r.events);self.assertEqual(before,fr.get_status(0));self.assertEqual(state,r.p['gcode_macro _STATE'])
                r.cmd('_START_RETRACTION APPLY=0');self.assertEqual(.9,fr.retract_length)

    def test_check_only_is_write_free_then_missing_config_uses_actual_native_status(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);before=status(r,fr);r.cmd('_START_RETRACTION APPLY=1 CHECK=1');self.assertEqual(before,status(r,fr));self.assertEqual([],r.events)
            r.p['configfile']['settings'].pop('firmware_retraction');r.cmd('_START_RETRACTION APPLY=0');self.assertEqual(.75,fr.retract_length);self.assertEqual(40.,fr.unretract_speed)

    def test_bad_config_or_current_extra_cannot_be_hidden_by_defaults(self):
        for field,value in (('retract_length',-1),('retract_speed',0),('unretract_speed','bad'),('unretract_speed',float('inf'))):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=setup(r);r.p['configfile']['settings']['firmware_retraction'][field]=value;before=status(r,fr)
                with self.assertRaises(r.g.error):r.cmd('_START_RETRACTION APPLY=0')
                self.assertEqual(before['native'],fr.get_status(0));self.assertEqual([],r.events)
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);fr.unretract_extra_length=-1
            with self.assertRaises(r.g.error):r.cmd('_START_RETRACTION APPLY=1')
            self.assertEqual([],r.events)
            fr.unretract_extra_length=1e308;r.p['configfile']['settings']['firmware_retraction']['retract_length']=1e308
            with self.assertRaises(r.g.error):r.cmd('_START_RETRACTION APPLY=0')
            self.assertEqual([],r.events)

    def test_missing_module_never_invents_native_or_ram_and_keeps_explicit_file_route(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);state=deepcopy(r.p['gcode_macro _STATE']);r.p.pop('firmware_retraction',None);r.cmd('_START_RETRACTION APPLY=1 CHECK=1\n_START_RETRACTION APPLY=1')
            self.assertEqual(state,r.p['gcode_macro _STATE']);self.assertFalse(any(n in ('SET_RETRACTION_BASE','SET_GCODE_VARIABLE','SAVE_VARIABLE')for n,p in r.events))
            self.assertTrue(any(n=='RESPOND'and 'firmware_retraction'in p['MSG']for n,p in r.events))
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);setup(r,with_native=False);r.p.pop('firmware_retraction',None)
            before={key:r.p['gcode_macro _STATE'][key]for key in ('ret_len','ret_spd','ret_unret','ret_unretx')}
            r.cmd('_RUN_PRINT_START APPLY=0');self.assertNotIn('firmware_retraction',r.p)
            self.assertEqual(before,{key:r.p['gcode_macro _STATE'][key]for key in before})
            self.assertFalse(any(n=='SET_RETRACTION_BASE'for n,p in r.events))

    def test_native_rejection_before_and_after_effect_cannot_emit_false_ram_values(self):
        for after in (False,True):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=setup(r);state=deepcopy(r.p['gcode_macro _STATE']);native=r.g.gcode_handlers['SET_RETRACTION_BASE']
                def fail(c):
                    if after:native(c)
                    raise r.g.error('injected start native exception')
                r.register('SET_RETRACTION_BASE',fail,extended=True)
                with self.assertRaises(r.g.error):r.cmd('_START_RETRACTION APPLY=1')
                self.assertEqual(1.2 if after else .75,fr.retract_length);self.assertEqual(state,r.p['gcode_macro _STATE'])
                self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE','RESPOND')for n,p in r.events))

    def test_legacy_core_preflight_and_native_acceptance_share_start_policy(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);r.cmd('_APPLY_OVERRIDES_CORE');self.assertEqual(1.2,fr.retract_length);self.assertEqual(28.,fr.unretract_speed)
            r.events.clear();r.p['save_variables']['variables']['ov_unretract_speed']=0
            with self.assertRaises(r.g.error):r.cmd('_APPLY_OVERRIDES_CORE')
            self.assertEqual([],r.events)

    def test_native_g10_g11_emit_decided_values_and_preserve_actual_extra(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r)
            for apply,length,speed,unret in ((0,.9,31,47),(1,1.2,25,28)):
                start=len(r.moves);pos=deepcopy(r.p['gcode_move']);r.cmd('_START_RETRACTION APPLY='+str(apply)+'\nG10\nG11')
                self.assertEqual([-length,round(length+.08,5)],[float(m['E'])for m in r.moves[start:]]);self.assertEqual([speed*60,unret*60],[int(m['F'])for m in r.moves[start:]]);self.assertEqual(pos,r.p['gcode_move'])

        # Full decided normal start, then a real native/live/file stream.
        # .96 closes the old live-lock gap; the raw file capture remains separate.
        for apply in (0,1):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=setup(r);r.cmd('_RUN_PRINT_START APPLY='+str(apply))
                r.cmd('SET_LIVE_RETRACTION LENGTH=1.5');self.assertEqual(1.5,fr.retract_length)
                r.cmd('SET_RETRACTION RETRACT_LENGTH=0.4');self.assertEqual(1.5,fr.retract_length) # .96 explicit LIVE wins in both decisions
                self.assertEqual(.4,r.p['gcode_macro _STATE']['file_retract_len'])

    def test_internal_params_and_sd_preflight_refuse_before_missing_context(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r)
            for params in ('','APPLY=2','APPLY=bad','APPLY=1 CHECK=2','APPLY=1 TYPO=1'):
                with self.assertRaises(r.g.error):r.cmd('_START_RETRACTION '+params)
                self.assertEqual([],r.events)
            for flag in ('active','abort_pending','cleanup_pending'):
                r.f[flag]=True
                with self.assertRaises(r.g.error):r.cmd('_RUN_PRINT_START APPLY=1')
                self.assertEqual([],r.events);r.f[flag]=False

    def test_historical_pending_as_sliced_applies_saved_early_and_uses_wrong_unretract_speed(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);historical(r)
            # Stop at the infrastructure reset AFTER the premature native apply.
            def stop(c):raise r.g.error('stop after premature saved apply')
            r.register('_SYNC_OV_ACCEL',stop,extended=True)
            with self.assertRaises(r.g.error):r.cmd('PRINT_START')
            self.assertEqual(1.2,fr.retract_length)
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);historical(r);r.cmd('_RUN_PRINT_START APPLY=0');self.assertEqual(31.,fr.unretract_speed)
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);fr=setup(r);historical(r);r.p['configfile']['settings']['firmware_retraction']['retract_speed']=0
            r.cmd('_RUN_PRINT_START APPLY=0');self.assertEqual(35.,fr.retract_speed)
            self.assertEqual(0,r.p['gcode_macro _STATE']['ret_spd'])  # old friendly refusal followed by false RAM

    def test_all_six_paused_reject_without_native_ram_preference_or_move_changes(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:fr=setup(r);self.blocked(r,fr)

    def test_running_native_sd_boundary_leaves_frozen_and_current_retraction_unchanged(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                fr=setup(r);at={}
                def boundary(n,p):
                    if n=='G1'and float(p.get('E',0))>0:at['v']=status(r,fr);return True
                    return False
                r.interrupt(boundary,'_START_RETRACTION APPLY=1\nPAUSE')
                self.assertEqual('paused',r.stats.state)
                for k in ('native','saved','moves'):self.assertEqual(at['v'][k],status(r,fr)[k])
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state);self.assertTrue(all(results(r).values()))

    def test_both_initial_heat_gates_keep_every_live_field_locked_for_six_tools(self):
        for case in CASES:
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=setup(r);r.start(p)
                try:
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r,fr);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_native_pre_begin_first_reactor_yield_locks_all_six_file_families(self):
        for case in CASES:
            with tempfile.TemporaryDirectory()as d:
                s,q,_=artifact(case);p,_=case[2].publish(d,s,q);r=Rig(d);fr=setup(r);r.start(p)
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
                    fr=setup(r);native=fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.blocked(r,fr);self.assertFalse(any(results(r).values()))
                    r.g.gcode_handlers[name]=native;r.cmd('CANCEL_PRINT');r.cmd('_START_RETRACTION APPLY=1')
                    self.assertEqual(1.2,fr.retract_length);self.assertFalse(r.f['active'])

    def test_isolated_latches_guard_before_missing_context_bad_params_and_show_lcd_hint(self):
        for flag in ('active','abort_pending','cleanup_pending'):
            with tempfile.TemporaryDirectory()as d:
                r=Rig(d);fr=setup(r);r.f[flag]=True;r.p.pop('gcode_macro _STATE');r.p.pop('save_variables')
                r.cmd('_START_RETRACTION TYPO=bad');self.assertEqual(.75,fr.retract_length)
                self.assertEqual([('RESPOND',{'MSG':MESSAGE})],r.events)
                self.assertEqual(['RESPOND MSG="'+MESSAGE+'"','M117 SD: Retract fest'],render_gcode(r.cfg.get('gcode_macro _START_RETRACTION','gcode'),r.p))


if __name__=='__main__':unittest.main(verbosity=2)
