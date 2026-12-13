#!/usr/bin/env python3
"""Six real pinned VirtualSD lifecycles, simulated heaters/motors; no hardware claim.

Exercise shipped macros through real dispatch, not a reimplemented heat guard.
Counter-mutations demonstrate the pre-.78 Flow/PA/etc temperature bypass.
"""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import r2_flow_sd as flow
import r2_smooth_sd as smooth
import r2_pa_sd as pa
import r2_retract_sd as retract
import r2_temp_sd as temp
import r2_iron_sd as iron
from test_release78_temp_sd import Rig as BaseRig
from test_release41_flow_plan import machine

CASES=(('Flow',2,flow,dict(size=10,height=.6)),
       ('Smooth',3,smooth,dict(lines=3,length=30,spacing=1)),
       ('PA',4,pa,dict(lines=3,length=30,base=1,fast=35)),
       ('Retract',5,retract,dict(blocks=2,block=1,tower=6,distance=25)),
       ('Temp',6,temp,dict(blocks=2,block=1,size=10)),
       ('Iron',7,iron,dict(cards=1,base=1,length=12,depth=2)))


class Rig(BaseRig):
    def __init__(self,root):
        super().__init__(root)
        # Device/UI doubles only; no thermal policy is implemented here.
        self.register('NOTIFY',lambda c:None,extended=True)


def artifact(case):
    tool,schema,mod,values=case
    parse=mod.parse_print_request if tool=='Flow'else mod.parse_request
    spec,req=parse(repr(dict(schema=schema,machine=asdict(machine()),explicit=values,saved={})))
    raw=mod.build(spec,req)
    return spec,req,raw


@contextmanager
def rig(case,paused=True):
    with tempfile.TemporaryDirectory()as d:
        spec,req,_=artifact(case);path,_=case[2].publish(d,spec,req);r=Rig(d);r.start(path)
        try:
            r.body()
            if paused:r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,'PAUSE')
            yield r
        finally:
            if r.sd.current_file is not None:r.sd.current_file.close()


def blocked(r):return sum(n=='RESPOND'and 'eingefroren' in p.get('MSG','')for n,p in r.events)


def results(r):return {k:v for k,v in r.p['save_variables']['variables'].items()if k.endswith('_sd_result')}


def corrupt(r,kind):
    if kind=='hot_target':r.p['extruder']['target']+=10
    elif kind=='bed_target':r.p['heater_bed']['target']+=10
    elif kind=='cold':r.p['extruder']['temperature']=r.f['hot']-10
    elif kind=='hot':r.p['extruder']['temperature']=r.f['hot']+10
    elif kind=='cold_flag':r.p['extruder']['can_extrude']=False
    elif kind=='nan':r.p['extruder']['temperature']=float('nan')
    elif kind=='nan_target':r.p['extruder']['target']=float('nan')
    elif kind=='nan_bed':r.p['heater_bed']['target']=float('nan')
    else:raise AssertionError(kind)


class ThermalLifecycle(unittest.TestCase):
    def test_all_six_complete_with_frozen_targets_and_heaters_off(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                r.finish();self.assertEqual('complete',r.stats.state)
                self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                self.assertTrue(all(results(r).values()))

    def test_running_commands_cannot_replace_test_targets(self):
        commands='M104 S240\nM109 S240\nM140 S75\nM190 S75\nSET_LIVE_HOTEND_TEMP T=240\nSET_LIVE_BED_TEMP T=75\nPAUSE'
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case,paused=False)as r:
                before=deepcopy(r.p['save_variables']['variables']);targets=(r.f['hot'],r.f['bed']);messages=blocked(r)
                r.interrupt(lambda n,p:n=='G1'and float(p.get('E',0))>0,commands)
                self.assertEqual('paused',r.stats.state);self.assertEqual(before,r.p['save_variables']['variables']);self.assertEqual(messages+6,blocked(r))
                self.assertEqual(targets,(r.p['extruder']['target'],r.p['heater_bed']['target']))

    def test_paused_live_commands_leave_snapshot_and_motion_unchanged(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                before=deepcopy(r.p['save_variables']['variables']);count=len(r.moves);targets=(r.f['hot'],r.f['bed'])
                for cmd in ('M104 S240','M109 S240','M140 S75','M190 S75','SET_LIVE_HOTEND_TEMP T=240','SET_LIVE_BED_TEMP T=75'):
                    messages=blocked(r);r.cmd(cmd);self.assertEqual(before,r.p['save_variables']['variables']);self.assertEqual(messages+1,blocked(r))
                    self.assertEqual(targets,(r.p['extruder']['target'],r.p['heater_bed']['target']))
                self.assertEqual(count,len(r.moves));self.assertTrue(r.f['user_pause'])

    def test_every_s0_heater_command_aborts_every_tool_without_sd_tail_or_result(self):
        for case in CASES:
            for cmd in ('M104 S0','M109 S0','M140 S0','M190 S0'):
                with self.subTest(tool=case[0],cmd=cmd),rig(case)as r:
                    count=len(r.moves);r.cmd(cmd)
                    if r.sd.current_file is not None:r.run()
                    self.assertFalse(r.f['active']);self.assertEqual('cancelled',r.stats.state)
                    self.assertEqual(count,len(r.moves));self.assertFalse(any(results(r).values()))
                    self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])

    def test_native_target_changes_fail_at_next_positive_extrusion(self):
        for case in CASES:
            for heater,target in (('extruder',240),('heater_bed',75)):
                with self.subTest(tool=case[0],heater=heater),rig(case)as r:
                    count=len(r.moves);r.cmd('SET_HEATER_TEMPERATURE HEATER=%s TARGET=%s'%(heater,target))
                    r.cmd('RESUME');r.finish();self.assertEqual('error',r.stats.state)
                    self.assertEqual(count,len(r.moves));self.assertFalse(r.f['active']);self.assertFalse(any(results(r).values()))
                    self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])

    def test_cold_overheated_or_can_extrude_false_rejects_positive_motion(self):
        for case in CASES:
            for kind in ('cold','hot','cold_flag'):
                with self.subTest(tool=case[0],kind=kind),rig(case)as r:
                    corrupt(r,kind);count=len(r.moves);r.cmd('RESUME');r.finish()
                    self.assertEqual('error',r.stats.state);self.assertEqual(count,len(r.moves));self.assertFalse(any(results(r).values()))

    def test_nonfinite_status_fails_closed_instead_of_comparison_bypass(self):
        for case in CASES:
            for kind in ('nan','nan_target','nan_bed'):
                with self.subTest(tool=case[0],kind=kind),rig(case)as r:
                    corrupt(r,kind);count=len(r.moves);r.cmd('RESUME');r.finish()
                    self.assertEqual('error',r.stats.state);self.assertEqual(count,len(r.moves));self.assertFalse(any(results(r).values()))

    def test_window_boundaries_and_temperature_failure_still_allow_retract_and_travel(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                r.cmd('RESUME');r.stats.note_start() # controlled direct-command status boundary, not a completed reader run
                r.p['extruder']['temperature']=r.f['hot']+3
                r.p['extruder']['target']=r.f['hot']+.5;r.p['heater_bed']['target']=r.f['bed']-.5
                r.cmd('_FLOW_SD_MOVE E=0.01 F=60');count=len(r.moves)
                r.p['extruder']['temperature']=r.f['hot']+3.01
                with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE E=0.01 F=60')
                self.assertEqual(count,len(r.moves))
                r.cmd('_FLOW_SD_MOVE E=-0.1 F=60\n_FLOW_SD_MOVE Z=5 F=300')
                self.assertEqual(count+2,len(r.moves))
                r.run();self.assertEqual('error',r.stats.state)

    def test_z_fan_pause_and_temp_cooling_gates_still_work(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                r.cmd('FLOW_SD_Z DZ=.025\nFLOW_SD_FAN PCT=75')
                self.assertAlmostEqual(.025,r.p['gcode_move']['homing_origin']['z']);self.assertAlmostEqual(191/255,r.p['fan']['speed'])
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state)
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])

    def test_old_tool_filtered_move_guard_mutation_allows_unsafe_flow(self):
        with rig(CASES[0])as r:
            sec='gcode_macro _FLOW_SD_MOVE';text=r.cfg.get(sec,'gcode')
            mutated=text.replace('params.E|default(0)|float > 0 and not (',"f.tool in ('Temp','Iron') and params.E|default(0)|float > 0 and not (")
            self.assertNotEqual(text,mutated);r.cfg.set(sec,'gcode',mutated)
            r.cmd('RESUME');r.stats.note_start() # direct-command counter-mutation boundary
            corrupt(r,'hot_target');count=len(r.moves);r.cmd('_FLOW_SD_MOVE E=0.01 F=60')
            self.assertEqual(count+1,len(r.moves)) # negative witness, not an accepted success

    def test_old_tool_filtered_live_guard_mutation_allows_flow_target_change(self):
        with rig(CASES[0])as r:
            sec='gcode_macro SET_LIVE_HOTEND_TEMP';text=r.cfg.get(sec,'gcode')
            # Filter the entire modern guard, including its filename fallback;
            # attaching "and" to the end only filters the right side of "or".
            guard=next(line for line in text.splitlines() if line.strip().startswith('{% if '))
            condition=guard.strip()[len('{% if '):-len(' %}')]
            replacement=guard.replace(condition,"("+condition+") and printer['gcode_macro _FLOW_SD'].tool in ('Temp','Iron')")
            mutated=text.replace(guard,replacement,1)
            self.assertNotEqual(text,mutated);r.cfg.set(sec,'gcode',mutated);r.cmd('SET_LIVE_HOTEND_TEMP T=240')
            self.assertEqual(240,r.p['extruder']['target']) # proves regression oracle would catch old code

    def test_inactive_sd_does_not_intercept_normal_live_temperature_controls(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.cmd('SET_LIVE_HOTEND_TEMP T=230\nSET_LIVE_BED_TEMP T=70')
            self.assertEqual(230,r.p['extruder']['target']);self.assertEqual(70,r.p['heater_bed']['target'])
            sv=r.p['save_variables']['variables'];self.assertTrue(sv['ov_hotend_first_on']);self.assertTrue(sv['ov_bed_on'])


class Documentation(unittest.TestCase):
    def test_pdf_sources_match_shared_guard_and_report_only_iron(self):
        root=Path(__file__).resolve().parents[1]
        manual=(root/'tools/make_manual_pdf.py').read_text()
        calibration=(root/'tools/make_calibration_pdf.py').read_text()
        for text in (manual,calibration):
            self.assertIn('Flow/Smooth/PA/Retract/Temp/Iron',text)
            self.assertIn('CALIBRATION-HEAT-26.78.md',text)
        self.assertNotIn('Best = ironing speed + flow overrides ON.',manual)
        self.assertIn('IRON_SD_RESULT CARD=n',manual)
        self.assertIn('report only, no overrides',manual)


if __name__=='__main__':unittest.main(verbosity=2)
