#!/usr/bin/env python3
"""LCD Z aliases must share the SD phase/step/latch guard; simulated devices only.

Pinned native dispatch/VirtualSD/PauseResume. SET_GCODE_OFFSET is a recording
status double, not a motor/MCU assertion. Historical macro bodies are SHA pinned.
"""
import configparser
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import unittest
from test_release80_calibration_heat import CASES,rig,Rig,artifact,results
from test_release81_calibration_stop import break_cancel
from test_release82_calibration_cleanup import break_restore

ROOT=Path(__file__).resolve().parents[1]
ALIASES={'BABYSTEP_UP':.04,'BABYSTEP_DOWN':-.04,'BABYSTEP_UP_FINE':.12,'BABYSTEP_DOWN_FINE':-.12}
COMMANDS=tuple(ALIASES)+('FLOW_SD_Z DZ=0.025','FLOW_SD_Z DZ=-0.025')
REJECT='Kalib SD: Z gesperrt - Druckphase, Schritt max 0.05mm und Offset max 0.5mm erforderlich'


def observe(r):
    return deepcopy(dict(offset=r.p['gcode_move']['homing_origin'],moves=r.moves,saved=r.p['save_variables']['variables'],frozen=r.f))


def offsets(r):return [p for n,p in r.events if n=='SET_GCODE_OFFSET']


def sound_double(r):
    # Sound transport is unrelated to movement; legacy path still invokes it.
    r.register('_SOUND_LIB',lambda c:r.events.append(('_SOUND_LIB',c.get_command_parameters())),extended=True)


def old_bodies(r):
    fixture=ROOT/'testfixtures/calibration_babysteps_26_81.cfg'
    assert hashlib.sha256(fixture.read_bytes()).hexdigest()=='2c92fd52e7c4fcb9b98b676f7505a0bba1b07700e9780c90ba7ac38edb4c9d5b'
    c=configparser.RawConfigParser(interpolation=None);c.read(fixture)
    for sec in c.sections():r.cfg.set(sec,'gcode',c.get(sec,'gcode'))
    sound_double(r)


class ZGuard(unittest.TestCase):
    def blocked(self,r,commands=COMMANDS):
        before=observe(r);count=len(offsets(r));seen=sum(n=='RESPOND'and p.get('MSG')==REJECT for n,p in r.events)
        for i,cmd in enumerate(commands,1):
            r.cmd(cmd);self.assertEqual(before,observe(r),cmd);self.assertEqual(count,len(offsets(r)),cmd)
            self.assertEqual(seen+i,sum(n=='RESPOND'and p.get('MSG')==REJECT for n,p in r.events),cmd)

    def test_all_six_paused_fine_steps_route_bounded_native_move_and_coarse_rejects(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                sound_double(r)
                for name in ('BABYSTEP_UP','BABYSTEP_DOWN'):
                    before=observe(r);count=len(offsets(r));z=r.p['gcode_move']['homing_origin']['z'];r.cmd(name)
                    self.assertAlmostEqual(z+ALIASES[name],r.p['gcode_move']['homing_origin']['z'])
                    self.assertEqual(count+1,len(offsets(r)));self.assertEqual({'Z_ADJUST':str(ALIASES[name]),'MOVE':'1','MOVE_SPEED':'2'},offsets(r)[-1])
                    self.assertEqual(before['saved'],r.p['save_variables']['variables']);self.assertEqual(before['frozen'],r.f)
                self.blocked(r,('BABYSTEP_UP_FINE','BABYSTEP_DOWN_FINE'))
                self.assertFalse(any(n=='_SOUND_LIB'for n,_ in r.events))

    def test_running_reader_observes_alias_offset_on_next_positive_extrusion(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'BABYSTEP_UP\nPAUSE')
                self.assertEqual('paused',r.stats.state);self.assertAlmostEqual(.04,r.p['gcode_move']['homing_origin']['z'])
                # Resume through a second real worker boundary and inspect dispatched path metadata.
                count=len(r.moves);r.cmd('RESUME')
                r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE')
                self.assertGreater(len(r.moves),count);self.assertAlmostEqual(.04,r.moves[-1]['z_offset'])
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state)
                self.assertAlmostEqual(.1,r.p['gcode_move']['homing_origin']['z'])

    def test_bed_and_hotend_initial_heat_gates_reject_every_z_path(self):
        for case in CASES:
            with self.subTest(tool=case[0]),tempfile.TemporaryDirectory()as d:
                spec,req,_=artifact(case);path,_=case[2].publish(d,spec,req);r=Rig(d);r.start(path)
                try:
                    for stage in ('bed','hotend'):
                        r.run();self.assertEqual(stage,r.f['heat_stage']);self.blocked(r);r.heat()
                    r.finish();self.assertEqual('complete',r.stats.state)
                finally:
                    if r.sd.current_file is not None:r.sd.current_file.close()

    def test_cancel_and_restore_exceptions_block_aliases_and_retry_restores_without_moves(self):
        for case in CASES:
            for fault in (break_cancel,break_restore):
                with self.subTest(tool=case[0],fault=fault.__name__),rig(case)as r:
                    native=fault(r)
                    with self.assertRaises(r.g.error):r.cmd('M104 S0')
                    self.blocked(r);count=len(offsets(r));moves=len(r.moves)
                    r.g.gcode_handlers['CANCEL_PRINT_BASE'if fault==break_cancel else 'RESTORE_GCODE_STATE']=native
                    r.cmd('CANCEL_PRINT');self.assertEqual('cancelled',r.stats.state)
                    self.assertEqual(count,len(offsets(r)));self.assertEqual(moves,len(r.moves));self.assertFalse(any(results(r).values()))

    def test_either_pending_latch_without_active_still_blocks_before_parameter_conversion(self):
        for flag in ('abort_pending','cleanup_pending'):
            with self.subTest(flag=flag),rig(CASES[0])as r:
                r.f['active']=False;r.f[flag]=True;r.f['stage']='Druck'
                self.blocked(r,COMMANDS+('FLOW_SD_Z DZ=nan','FLOW_SD_Z DZ=inf','FLOW_SD_Z DZ=garbage'))

    def test_invalid_phases_unhomed_or_terminal_stats_reject_all_paths(self):
        with rig(CASES[0])as r:
            for stage in ('Idle','Homing','Mesh','Bett heizt','Duese heizt','Abbruch','Wiederherstellung','Fertig'):
                r.f['stage']=stage;self.blocked(r)
            r.f['stage']='Druck';r.p['toolhead']['homed_axes']='xy';self.blocked(r)
            r.p['toolhead']['homed_axes']='xyz'
            for state in ('standby','error','cancelled','complete'):
                r.stats.state=state;self.blocked(r)

    def test_step_and_total_offset_boundaries_and_nonfinite_inputs_fail_closed(self):
        with rig(CASES[0])as r:
            for cmd in ('FLOW_SD_Z DZ=0.05001','FLOW_SD_Z DZ=-0.05001','FLOW_SD_Z DZ=nan','FLOW_SD_Z DZ=inf','FLOW_SD_Z DZ=-inf','FLOW_SD_Z DZ=garbage','FLOW_SD_Z'):
                self.blocked(r,(cmd,))
            for z,dz in ((.46,.04),(-.46,-.04),(.45,.05),(-.45,-.05)):
                r.p['gcode_move']['homing_origin']['z']=z;count=len(offsets(r));r.cmd('FLOW_SD_Z DZ='+str(dz))
                self.assertEqual(count+1,len(offsets(r)));self.assertAlmostEqual(z+dz,r.p['gcode_move']['homing_origin']['z'])
                self.blocked(r,('BABYSTEP_UP'if dz>0 else 'BABYSTEP_DOWN',))
            for invalid in (float('nan'),float('inf'),float('-inf')):
                r.p['gcode_move']['homing_origin']['z']=invalid;count=len(offsets(r));r.cmd('FLOW_SD_Z DZ=.01');self.assertEqual(count,len(offsets(r)))

    def test_temp_block_gate_keeps_existing_bounded_z_exception(self):
        case=next(c for c in CASES if c[0]=='Temp')
        with rig(case,paused=False)as r:
            r.block_gate(2);r.cmd('PAUSE');self.assertEqual('paused',r.stats.state);self.assertTrue(r.f['auto_wait']);self.assertTrue(r.f['user_pause'])
            self.assertEqual('Duese heizt',r.f['stage']);r.cmd('BABYSTEP_UP');self.assertAlmostEqual(.04,r.p['gcode_move']['homing_origin']['z'])
            self.blocked(r,('BABYSTEP_UP_FINE','BABYSTEP_DOWN_FINE'))
            # RESUME releases the user latch; the heat tick still controls continuation.
            r.cmd('RESUME');r.heat();r.finish();self.assertEqual('complete',r.stats.state)

    def test_normal_idle_printing_paused_and_missing_sd_keep_original_alias_bodies(self):
        for state in ('standby','printing','paused','missing_sd'):
            with self.subTest(state=state),tempfile.TemporaryDirectory()as d:
                r=Rig(d);sound_double(r)
                if state=='missing_sd':del r.p['gcode_macro _FLOW_SD']
                else:r.stats.state=state;r.p['gcode_macro _STATE']['mode']='idle'if state=='standby'else state
                for name,dz in ALIASES.items():
                    z=r.p['gcode_move']['homing_origin']['z'];r.cmd(name);self.assertAlmostEqual(z+dz,r.p['gcode_move']['homing_origin']['z'])
                    self.assertNotIn('MOVE_SPEED',offsets(r)[-1]);self.assertEqual('1',offsets(r)[-1]['MOVE'])
                self.assertEqual(4,sum(n=='_SOUND_LIB'for n,_ in r.events))

    def test_successful_cancel_and_finish_release_aliases_back_to_ordinary_path(self):
        for complete in (False,True):
            with self.subTest(complete=complete),rig(CASES[0])as r:
                if complete:r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state)
                else:r.cmd('CANCEL_PRINT\nCANCEL_PRINT');self.assertEqual('cancelled',r.stats.state)
                self.assertFalse(r.f['active']);self.assertFalse(r.f['abort_pending']);self.assertFalse(r.f['cleanup_pending'])
                sound_double(r);z=r.p['gcode_move']['homing_origin']['z'];r.cmd('BABYSTEP_UP_FINE')
                self.assertAlmostEqual(z+.12,r.p['gcode_move']['homing_origin']['z']);self.assertNotIn('MOVE_SPEED',offsets(r)[-1])

    def test_lcd_routes_and_ordinary_bodies_equal_historical_81(self):
        old=configparser.RawConfigParser(interpolation=None);old.read(ROOT/'testfixtures/calibration_babysteps_26_81.cfg')
        now=configparser.RawConfigParser(interpolation=None);now.read(ROOT/'macros/10_live_tuning.cfg')
        menu=configparser.RawConfigParser(interpolation=None);menu.read(ROOT/'menus/lcd_menues.cfg')
        for name in ALIASES:
            body=now.get('gcode_macro '+name,'gcode').partition('{% else %}')[2].rsplit('{% endif %}',1)[0].strip()
            self.assertEqual(old.get('gcode_macro '+name,'gcode').strip(),body,name)
            self.assertTrue(any(menu.get(sec,'gcode',fallback='').strip()==name for sec in menu.sections()),name)


class HistoricalWitnesses(unittest.TestCase):
    def test_81_alias_moves_during_failed_cleanup_and_exceeds_step_and_offset_limits(self):
        with rig(CASES[0])as r:
            old_bodies(r);r.p['gcode_move']['homing_origin']['z']=.48
            break_restore(r)
            with self.assertRaises(r.g.error):r.cmd('M104 S0')
            self.assertTrue(r.f['cleanup_pending']);count=len(offsets(r));r.cmd('BABYSTEP_UP_FINE')
            self.assertEqual(count+1,len(offsets(r)));self.assertAlmostEqual(.6,r.p['gcode_move']['homing_origin']['z'])
            self.assertNotIn('MOVE_SPEED',offsets(r)[-1]);self.assertTrue(r.f['cleanup_pending'])

    def test_81_alias_moves_during_initial_heat_gate_while_dedicated_control_rejects(self):
        case=CASES[0]
        with tempfile.TemporaryDirectory()as d:
            spec,req,_=artifact(case);path,_=case[2].publish(d,spec,req);r=Rig(d);old_bodies(r);r.start(path)
            try:
                r.run();self.assertTrue(r.f['auto_wait']);count=len(offsets(r));r.cmd('FLOW_SD_Z DZ=.025');self.assertEqual(count,len(offsets(r)))
                r.cmd('BABYSTEP_DOWN');self.assertEqual(count+1,len(offsets(r)));self.assertAlmostEqual(-.04,r.p['gcode_move']['homing_origin']['z'])
            finally:
                if r.sd.current_file is not None:r.sd.current_file.close()


if __name__=='__main__':unittest.main(verbosity=2)
