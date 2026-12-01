#!/usr/bin/env python3
"""Offline LCD feedback/temperature and actual Bridge support-oracle tests.

Not a real printer test. Legacy direct calibration print control is still open.
"""
import ast
import configparser
from copy import deepcopy
import math
from pathlib import Path
import re
import shlex
import tempfile
import unittest
import jinja2
import r2_postproc as pp

ROOT = Path(__file__).resolve().parents[1]


def config(path):
    c = configparser.RawConfigParser(delimiters=('=', ':'), interpolation=None,
                                    inline_comment_prefixes=(), strict=True)
    c.read(ROOT/path)
    return c


CFG = config('macros/12_maintenance.cfg')
LCD = config('menus/lcd_menues.cfg')


def render(body, printer, params=None):
    e = jinja2.Environment(variable_start_string='{', variable_end_string='}',
                           comment_start_string='{#', comment_end_string='#}')
    def reject(message):
        raise ValueError(message)
    e.globals['action_raise_error'] = reject
    text = '\n'.join('' if x.lstrip().startswith('#') else x for x in body.splitlines())
    return e.from_string(text).render(printer=printer, params=params or {})


def macro(name, p, params=None):
    return render(CFG.get('gcode_macro '+name, 'gcode'), p, params)


def printer():
    return {
        'gcode_macro _STATE': {'mode': 'idle'},
        'gcode_macro _MATERIALS': {'presets': {'PLA': {'bed1': 60}}},
        'gcode_macro _BED_SCREWS_UI': {'idx': 2, 'n': 4, 'round': 1},
        'save_variables': {'variables': {}},
        'configfile': {'settings': {
            'extruder': {'max_temp': 285, 'min_temp': 0},
            'heater_bed': {'max_temp': 120, 'min_temp': 0},
            'probe': {'x_offset': -20, 'y_offset': 5},
            'screws_tilt_adjust': {
                'screw1': (45,25), 'screw1_name': 'front left reference',
                'screw2': (195,25), 'screw2_name': 'very long front right screw name',
                'horizontal_move_z': 5}}},
        'screws_tilt_adjust': {'results': {
            'screw1': {'is_base': True, 'adjust': '00:00', 'sign': 'CW'},
            'screw2': {'is_base': False, 'adjust': '01:20', 'sign': 'CCW'}}},
        'toolhead': {'homed_axes': 'xyz', 'position': {'z': 2},
                     'axis_minimum': {'x':0,'y':0,'z':0},
                     'axis_maximum': {'x':220,'y':220,'z':250}},
        'gcode_move': {'homing_origin': {'x':0,'y':0,'z':0}},
        'heater_bed': {'target': 90}, 'bed_mesh': {'profiles': {}},
    }


def variables(script):
    out = {}
    for line in script.splitlines():
        if line.strip().startswith('SET_GCODE_VARIABLE '):
            p = dict(x.split('=',1) for x in shlex.split(line)[1:])
            out[p['VARIABLE']] = ast.literal_eval(p['VALUE'])
    return out


class FeedbackTests(unittest.TestCase):
    def test_screw_name_cannot_push_clock_or_direction_off_the_lcd(self):
        p = printer();v = variables(macro('_BED_SCREWS_SHOW', p, {'MOVE':0}))
        self.assertEqual('01:20 U:min', v['turn'])
        self.assertEqual('CCW: links drehen', v['direction'])
        self.assertLessEqual(len(v['turn']),20);self.assertLessEqual(len(v['direction']),20)
        p['gcode_macro _BED_SCREWS_UI'].update(v)
        for field in ('turn','dir'):
            text = render(LCD.get('menu __main __maint __level __screws __'+field,'name'),p)
            self.assertIn('01:20' if field=='turn' else 'CCW',text)
        old = '2/4 very long front right screw name:CCW 01:20'
        self.assertNotIn('01:20',old[:20])  # old full-line status loses the actual result

    def test_base_zero_cw_and_nonfirst_reference_are_from_real_status(self):
        p=printer()
        for index,base,clock,sign,turn,direction in (
            (1,True,'00:00','CW','Referenz: 00:00','Nicht drehen'),
            (2,False,'00:00','CCW','OK: 00:00','Nicht drehen'),
            (2,False,'00:35','CW','00:35 U:min','CW: rechts drehen'),
            (2,True,'00:00','CCW','Referenz: 00:00','Nicht drehen')):
            p['screws_tilt_adjust']['results']['screw'+str(index)].update(is_base=base,adjust=clock,sign=sign)
            v=variables(macro('_BED_SCREWS_SHOW',p,{'INDEX':index}))
            self.assertEqual((turn,direction),(v['turn'],v['direction']))

    def test_nozzle_position_uses_probe_offset_safe_lift_and_preserves_modes(self):
        p=printer();s=macro('_BED_SCREWS_SHOW',p,{'MOVE':1})
        self.assertIn('G0 Z5.0 F600',s);self.assertIn('G0 X175.0 Y30.0 F3000',s)
        self.assertLess(s.index('G0 Z'),s.index('G0 X'))
        self.assertIn('RESTORE_GCODE_STATE NAME=BS_SHOW MOVE=0',s)
        self.assertIn('Duese ueber 2',s)
        p['gcode_move']['homing_origin']={'x':2,'y':-1,'z':-.1}
        s=macro('_BED_SCREWS_SHOW',p,{'MOVE':1});self.assertIn('G0 X173.0 Y31.0',s);self.assertIn('G0 Z5.1',s)

    def test_no_move_unhomed_busy_or_unreachable(self):
        for kind in ('unhomed','busy','outside','zlimit'):
            p=printer()
            if kind=='unhomed':p['toolhead']['homed_axes']='xy'
            if kind=='busy':p['gcode_macro _STATE']['mode']='printing'
            if kind=='outside':p['configfile']['settings']['screws_tilt_adjust']['screw2']=(-30,20)
            if kind=='zlimit':p['toolhead']['axis_maximum']['z']=4
            s=macro('_BED_SCREWS_SHOW',p,{'MOVE':1})
            self.assertNotIn('G0 ',s,kind);self.assertNotIn('Duese ueber',s,kind)

    def test_missing_screw_component_reports_no_result_without_motion(self):
        p=printer();p.pop('screws_tilt_adjust');p['configfile']['settings'].pop('screws_tilt_adjust')
        s=macro('_BED_SCREWS_SHOW',p,{'MOVE':1})
        self.assertIn('measure first',s);self.assertNotIn('G0 ',s)

    def test_next_and_initial_eval_schedule_position_after_measurement(self):
        next_body=CFG.get('gcode_macro BED_SCREWS_NEXT','gcode')
        self.assertIn('_BED_SCREWS_SHOW INDEX={idx} MOVE=1',next_body)
        self.assertIn('_BED_SCREWS_SHOW INDEX={idx} MOVE=1',CFG.get('delayed_gcode _BS_EVAL','gcode'))
        start=macro('BED_SCREWS_START',printer())
        self.assertIn('VARIABLE=round VALUE=0',start)
        self.assertIn('VARIABLE=idx VALUE=1',start)

    def test_shared_mesh_temperature_is_exact_even_when_bed_was_hotter(self):
        p=printer();p['save_variables']['variables'].update(mesh_temperature=45,mesh_temperature_on=True)
        s=macro('CALIBRATE_MESH',p)
        self.assertIn('TARGET=45.0',s);self.assertIn('MINIMUM=43.0 MAXIMUM=47.0',s)
        self.assertNotIn('TARGET=90',s)
        s=macro('CALIBRATE_MESH',p,{'TEMP':70});self.assertIn('TARGET=70.0',s)
        p['save_variables']['variables']['mesh_temperature_on']=False
        self.assertIn('TARGET=60.0',macro('CALIBRATE_MESH',p))
        for suffix in ('temp','tempauto','travel'):
            left=LCD.get('menu __main __preprint __mesh __'+suffix,'gcode')
            right=LCD.get('menu __main __maint __mesh __'+suffix,'gcode')
            self.assertEqual(left,right)

    def test_mesh_and_pid_reject_busy_and_outside_temperature(self):
        for name,params in [('CALIBRATE_MESH',{'TEMP':119}),('_RUN_PID_TUNE',{'HEATER':'extruder','TARGET':300})]:
            with self.assertRaises(ValueError):macro(name,printer(),params)
        p=printer();p['gcode_macro _STATE']['mode']='printing'
        for name in ('CALIBRATE_MESH','_RUN_PID_TUNE'):
            with self.assertRaises(ValueError):macro(name,p)

    def test_pid_saved_fan_explicit_zero_and_separate_start(self):
        p=printer();p['save_variables']['variables']['pid_fan_percent']=60
        self.assertIn('M99106 S153',macro('_RUN_PID_TUNE',p,{'FAN':-1}))
        self.assertNotIn('M99106 S153',macro('_RUN_PID_TUNE',p,{'FAN':0}))
        for heater in ('hot','bed'):
            edit=LCD.get('menu __main __maint __pid __'+heater+' __t','gcode')
            self.assertIn('SAVE_VARIABLE',edit);self.assertNotIn('TUNE',edit)
            self.assertIn('TUNE_PID',LCD.get('menu __main __maint __pid __'+heater+' __start','gcode'))

    def test_resonance_tree_is_not_hidden_without_shaper_or_accelerometer(self):
        self.assertFalse(LCD.has_option('menu __main __maint __vib','enable'))
        for section in ('dgp','dgl','ap'):
            self.assertTrue(LCD.has_section('menu __main __maint __vib __'+section))
        for section in ('cx','cy','cb','dump'):
            path='menu __main __maint __vib __'+section
            if LCD.has_section(path):self.assertIn('resonance_tester',LCD.get(path,'enable'))

    def test_shared_profile_writes_consumed_tool_keys_without_heating(self):
        p=printer();p['save_variables']['variables'].update(cal_hotend=240,cal_bed=85,cal_speed=80,cal_accel=2000,cal_fan=60)
        s=render(LCD.get('menu __main __maint __profile __apply','gcode'),p)
        self.assertIn('VARIABLE=pa_cal_hotend VALUE=240',s)
        self.assertIn('VARIABLE=flow_t_bed VALUE=85',s)
        self.assertIn('VARIABLE=rt_speed VALUE=80',s)
        self.assertIn('VARIABLE=pa_cal_accel VALUE=2000',s)
        self.assertNotIn('SET_HEATER_TEMPERATURE',s)
        self.assertNotIn('PID_CALIBRATE',s)


def bridge_moves(text):
    pos={'X':0.,'Y':0.,'Z':0.};obj='';out=[];feed=0
    for line in text.splitlines():
        line=line.split(';')[0].strip()
        if line.startswith('EXCLUDE_OBJECT_START '):obj=line.split('NAME=')[1].split()[0]
        if line.startswith('EXCLUDE_OBJECT_END'):obj=''
        if re.match(r'^G[01]\s',line):
            n={k:float(v) for k,v in re.findall(r'([XYZEF])([-+\d.]+)',line)}
            new={k:n.get(k,pos[k]) for k in pos};feed=n.get('F',feed)
            if n.get('E',0)>0 and (new['X'],new['Y'])!=(pos['X'],pos['Y']):
                out.append((obj,dict(pos),dict(new),feed))
            pos=new
    return out


class BridgeSupportTests(unittest.TestCase):
    def test_every_actual_bridge_strand_starts_and_ends_on_support(self):
        d=math.sqrt(.5)
        with tempfile.TemporaryDirectory() as folder:
            for nozzle in (.2,.4,.6,1.2):
                with self.subTest(nozzle=nozzle):
                    path,info=pp.make_bridge(nozzle=nozzle,h_long=15,h_short=3,out_dir=folder)
                    polys=info['support_polygons'];centers={k:(sum(p[0] for p in poly)/4,sum(p[1] for p in poly)/4) for k,poly in polys.items()}
                    bridge=[m for m in bridge_moves(Path(path).read_text()) if m[0].startswith('BRIDGE_')]
                    self.assertGreater(len(bridge),4)
                    old_square_failures=0
                    for name,start,end,feed in bridge:
                        for point,target in ((start,'TOWER_A'),(end,'TOWER_B' if name=='BRIDGE_LONG' else 'TOWER_C')):
                            cx,cy=centers[target];x=point['X']-cx;y=point['Y']-cy
                            self.assertLessEqual(abs((x+y)*d),info['tower']/2+.002)
                            self.assertLessEqual(abs((-x+y)*d),info['tower']/2+.002)
                            old_square_failures += max(abs(x),abs(y))>info['tower']/2+.002
                    self.assertGreater(old_square_failures,0,'counter-oracle must reject old axis-aligned tower geometry')

    def test_first_layer_15mm_s_all_three_brims_at_least_2mm_and_bed_bounds(self):
        with tempfile.TemporaryDirectory() as folder:
            path,info=pp.make_bridge(length=160,nozzle=.6,bed=(10,20,230,240),out_dir=folder)
            moves=bridge_moves(Path(path).read_text());first=[m for m in moves if abs(m[1]['Z']-.28)<.001]
            self.assertEqual({'TOWER_A','TOWER_B','TOWER_C'},{m[0] for m in first})
            self.assertTrue(all(m[3]<=900 for m in first))
            self.assertGreaterEqual(info['brim_width_mm'],2)
            for _,a,b,_ in moves:
                for pt in (a,b):
                    self.assertTrue(10<=pt['X']<=230 and 20<=pt['Y']<=240)
            text=Path(path).read_text()
            self.assertEqual(3,text.count(';TYPE:Brim'))

    def test_serialized_micro_moves_are_rate_limited_without_geometry_change(self):
        with tempfile.TemporaryDirectory() as folder:
            path,_=pp.make_bridge(h_long=15,h_short=3,out_dir=folder)
            xy=None;rates=[];small=[]
            for line in Path(path).read_text().splitlines():
                m=re.match(r'^G[01] X([-0-9.]+) Y([-0-9.]+).*? F([0-9]+)',line)
                if not m:continue
                new=(float(m[1]),float(m[2]));feed=int(m[3])
                if xy is not None:
                    dist=math.dist(xy,new)
                    if dist>.01:
                        rates.append(feed/60/dist)
                        if dist<.1:small.append(feed)
                xy=new
            self.assertTrue(small,'fixture must exercise the formerly >1000/s travel')
            self.assertLessEqual(max(rates),300.01)
            self.assertTrue(all(f<1800 for f in small))

    def test_fail_closed_for_overlapping_towers_and_unfittable_rotated_envelope(self):
        with tempfile.TemporaryDirectory() as folder:
            for args in ({'length':40,'short_pct':10},{'length':400},{'nozzle':float('nan')}):
                with self.assertRaises(ValueError):pp.make_bridge(out_dir=folder,**args)
            self.assertFalse(list(Path(folder).glob('*.gcode')))


if __name__=='__main__':
    unittest.main(verbosity=2)
