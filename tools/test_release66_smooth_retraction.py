#!/usr/bin/env python3
"""Real Smooth macro render: every measuring stroke starts with zero E debt.

No printer commands. Counter-mutation restores the old missing-unretract bug.
This does not claim Virtual-SD conversion, brims or calibration hardware tests.
"""
import re
import unittest
from test_calibration_and_pause_guards import load_macro,render_gcode
import test_calibration_and_pause_guards as guards

BODY=load_macro('macros/12_maintenance.cfg','gcode_macro CALIBRATE_PA_SMOOTH')
FIX='{% if n > 0 %}G1 E2 F2400{% endif %}'


def run(params=None,saved=None,mode='idle',body=BODY):
    p=guards.CalibrationGuardTests()._printer(mode=mode)
    p['save_variables']['variables'].update(saved or {})
    return render_gcode(body,p,params)


def strokes(lines):
    """Independent interpreter of active relative-E moves, not string counts."""
    relative=False;debt=0.;rows=[];last_xy=None;recoveries=[];current_smooth=None
    for index,line in enumerate(lines):
        if line=='M83':relative=True
        if line=='M82':relative=False
        if line.startswith('SET_PRESSURE_ADVANCE '):
            match=re.search(r'\bSMOOTH_TIME=([0-9.]+)',line)
            if match:current_smooth=float(match[1])
        if not re.match(r'^G[01](?:\s|$)',line):continue
        words={k:float(v)for k,v in re.findall(r'\b([XYEF])(-?\d+(?:\.\d+)?)',line)}
        if 'X'in words or 'Y'in words:last_xy=index
        if 'E'not in words:continue
        if not relative:raise AssertionError('Smooth test must use relative E')
        e=words['E']
        if e<0:debt-=e
        elif 'X'in words or 'Y'in words:
            rows.append(dict(index=index,debt=debt,missing_mm=min(debt,e),e=e,feed=words.get('F'),smooth=current_smooth))
            debt=max(0.,debt-e)
        else:
            debt=max(0.,debt-e);recoveries.append(dict(index=index,after_travel=last_xy,e=e))
    return rows,debt,recoveries


class SmoothRetraction(unittest.TestCase):
    def test_default_all_19_lines_are_primed_not_only_the_first(self):
        rows,debt,recoveries=strokes(run());self.assertEqual(len(rows),20) # prime +19
        self.assertTrue(all(r['debt']==0 for r in rows));self.assertEqual(debt,2)
        self.assertEqual(len(recoveries),19) # prime recovery +18 inter-line
        self.assertEqual([r['smooth']for r in rows[1:]],[round(.02+i*.01,2)for i in range(19)])

    def test_old_missing_unretract_counterexample_fails_from_line_two(self):
        self.assertEqual(BODY.count(FIX),1)
        rows,debt,_=strokes(run(body=BODY.replace(FIX,'')))
        self.assertEqual(rows[1]['debt'],0)
        self.assertGreater(rows[2]['debt'],0)
        self.assertEqual(debt,2) # final retract is intentional in both versions
        self.assertEqual(sum(r['missing_mm']for r in rows),36) #18 under-primed measuring strokes

    def test_all_valid_line_counts_nozzles_and_saved_retraction_overrides(self):
        for count in (3,5,10,19):
            for width in (.25,.4,.6,.8):
                with self.subTest(lines=count,nozzle=width):
                    p=guards.CalibrationGuardTests()._printer();p['configfile']['settings']['extruder']['nozzle_diameter']=width
                    p['save_variables']['variables'].update(dict(ov_retract_len_on=True,ov_retract_len=1.1,ov_retract_speed_on=True,ov_retract_speed=25,ov_unretract_speed_on=True,ov_unretract_speed=20,ov_flow_on=True,ov_flow=91))
                    lines=render_gcode(BODY,p,dict(LINES=count))
                    rows,debt,recoveries=strokes(lines)
                    self.assertEqual(len(rows),count+1);self.assertTrue(all(r['debt']==0 for r in rows))
                    self.assertEqual(debt,2);self.assertTrue(all(r['e']==2 for r in recoveries))
                    self.assertIn('M221 S91.0',lines)

    def test_only_added_commands_are_balancing_recoveries_no_test_geometry_changes(self):
        fixed=run(dict(LINES=7,PA=.067,FAST=83,LINE_LEN=70));old=run(dict(LINES=7,PA=.067,FAST=83,LINE_LEN=70),body=BODY.replace(FIX,''))
        _,_,recoveries=strokes(fixed)
        extra={r['index']for r in recoveries[1:]}
        self.assertEqual([line for i,line in enumerate(fixed)if i not in extra],old)
        self.assertEqual(len(extra),6)

    def test_recovery_follows_the_next_line_travel_and_precedes_measurement(self):
        lines=run(dict(LINES=5));rows,_,recoveries=strokes(lines)
        for row,recovery in zip(rows[2:],recoveries[1:]):
            self.assertLess(recovery['after_travel'],recovery['index']);self.assertLess(recovery['index'],row['index'])
            self.assertTrue(lines[recovery['after_travel']].startswith('G0 X'))
            self.assertEqual(lines[recovery['index']],'G1 E2 F2400')

    def test_busy_and_invalid_parameter_paths_do_not_gain_recovery_moves(self):
        for mode,params in [('printing',{}),('paused',{}),('idle',dict(START=.3)),('idle',dict(STEP=0)),('idle',dict(LINES=40))]:
            with self.subTest(mode=mode,params=params):
                lines=run(params,mode=mode)
                self.assertFalse(any(re.match(r'^G[01] ',line)for line in lines))
                self.assertNotIn('G28',lines)


if __name__=='__main__':unittest.main()
