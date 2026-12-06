#!/usr/bin/env python3
"""Independent legacy PA measurement and actual pinned Klipper SD-reader tests.

Device I/O is simulated; no physical print, adhesion or MCU-stop certification.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
import hashlib
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from shapely.geometry import LineString
from shapely.ops import unary_union
import r2_pa_sd as pa
import r2_flow_service as service
import r2_postproc as stable
import r2_postproc_next as next_engine
import test_release43_flow_sd as reference
from test_release41_flow_plan import machine
from test_release67_smooth_sd import read_moves
from test_calibration_and_pause_guards import CalibrationGuardTests,load_macro,render_gcode

ROOT=Path(__file__).resolve().parents[1]


def request(**explicit):return repr(dict(schema=4,machine=asdict(machine()),explicit=explicit,saved={}))
def artifact(**explicit):
    spec,req=pa.parse_request(request(**explicit));raw=pa.build(spec,req)
    return spec,req,raw,pa.verify(raw)[1]
def moves(body):return read_moves(body.replace('_PA_SD_VALUE ','_SMOOTH_SD_VALUE '))


class Rig(reference.Rig):
    """Add only status plumbing for the real SET_VELOCITY_LIMIT MCR parameter."""
    def __init__(self,root):
        super().__init__(root);self.p['toolhead']['minimum_cruise_ratio']=.37
    def device(self,name,c):
        super().device(name,c)
        if name=='SET_VELOCITY_LIMIT'and 'MINIMUM_CRUISE_RATIO'in c.get_command_parameters():
            self.p['toolhead']['minimum_cruise_ratio']=float(c.get_command_parameters()['MINIMUM_CRUISE_RATIO'])


class GeometryAndQueue(unittest.TestCase):
    def test_actual_legacy_lines_and_angles_match_xy_extrusion_feeds_and_values(self):
        cases=[dict(lines=3,length=30,slow=17.33,fast=43.17),dict(lines=10,length=100),
               dict(pattern='ANGLE',lines=3),dict(pattern='ANGLE',lines=5,spacing=1.5),
               dict(lines=7,length=61.2,spacing=3.1,base=2,layer=.16)]
        for case in cases:
            with self.subTest(case=case):
                spec,_,_,body=artifact(**case)
                printer=CalibrationGuardTests()._printer()
                printer['toolhead']['axis_maximum'].x=235;printer['toolhead']['axis_maximum'].y=235
                params=dict(START=spec.start,STEP=spec.step,LINES=spec.lines,LINE_LEN=spec.length,
                    SLOW=spec.slow,FAST=spec.fast,SPACING=spec.spacing,BASE=spec.base,PATTERN=spec.pattern,LAYER=spec.layer)
                rendered=render_gcode(load_macro('macros/12_maintenance.cfg','gcode_macro CALIBRATE_PA'),printer,params)
                begin=next(i for i,t in enumerate(rendered)if t.startswith('M117 PA pattern:'))
                x=y=None;legacy=[];values=[]
                for text in rendered[begin:]:
                    if text.startswith('SET_PRESSURE_ADVANCE ADVANCE='):values.append(float(text.split('=')[1]))
                    if not text.startswith(('G0 ','G1 ')):continue
                    d={k:float(v)for k,v in re.findall(r'\b([XYEF])(-?[0-9.]+)',text)}
                    x=d.get('X',x);y=d.get('Y',y)
                    if text.startswith('G1 ')and 'X'in d and d.get('E',0)>0:legacy.append((x,y,d['E'],d['F']))
                measured=[(r['x'],r['y'],r['e'],r['feed'])for r in moves(body)if r['line']and r['xy']and r['e']>0]
                self.assertEqual(legacy,measured)
                self.assertEqual(int(spec.lines)*(3 if spec.pattern=='LINES'else 5),len(measured))
                self.assertEqual(values[:-1],[float(v)for v in re.findall(r'^_PA_SD_VALUE ADVANCE=([0-9.]+)',body,re.M)])
                for r in moves(body):
                    if r['line']and r['xy']and r['e']>0:self.assertAlmostEqual(spec.layers*spec.layer,r['z'])

    def test_nominal_base_fully_supports_every_measurement_and_brim_contacts(self):
        for pattern in ('LINES','ANGLE'):
            for nozzle in (.25,.4,.6,.8):
                req=repr(dict(schema=4,machine=asdict(machine(nozzle=nozzle)),explicit=dict(pattern=pattern,lines=3,base=1,fast=35),saved={}))
                spec,req=pa.parse_request(req);body=pa.verify(pa.build(spec,req))[1];base=[];test=[]
                for r in moves(body):
                    if not r['xy']or r['e']<=0:continue
                    bead=LineString([r['previous'],(r['x'],r['y'])]).buffer(spec.width/2)
                    if r['line']:test.append(bead)
                    else:
                        self.assertLessEqual(r['feed'],min(spec.fast,spec.slow)*30)
                        self.assertAlmostEqual(spec.layer,r['z']);base.append(bead)
                support=unary_union(base)
                self.assertEqual(1,len(getattr(support,'geoms',[support])))
                for bead in test:self.assertLess(bead.difference(support).area,1e-7)
                a,b,c,d=spec.base_bounds
                self.assertAlmostEqual(a-2-spec.width/2,support.bounds[0],places=5)
                self.assertAlmostEqual(c+2+spec.width/2,support.bounds[2],places=5)

    def test_retractions_are_balanced_before_every_measurement(self):
        spec,_,_,body=artifact(lines=3,retract=.83,retract_speed=32.7)
        debt=0
        for r in moves(body):
            if r['e']<0:debt-=r['e']
            elif r['e']>0:
                if r['line']and r['xy']:self.assertAlmostEqual(0,debt)
                debt=max(0,debt-r['e'])
        self.assertAlmostEqual(spec.retract,debt)
        self.assertNotIn('G28',body);self.assertNotIn('TEMPERATURE_WAIT',body)

    def test_invalid_range_geometry_hardware_or_strings_fail_without_clamping(self):
        cases=[dict(base=0),dict(base=1.5),dict(lines=True),dict(lines=3.2),dict(lines=41),
            dict(start=.19,lines=10),dict(step=0),dict(pattern='OTHER'),dict(pattern=1),
            dict(pattern='ANGLE',lines=10),dict(width=-1),dict(width=2),dict(layer=.7),
            dict(length=186),dict(length=61.234),dict(spacing=10,lines=40),dict(fast='100'),dict(fast=float('inf')),
            dict(velocity=20,fast=100),dict(mcr=1.1),dict(accel=1234.5),dict(scv=21),dict(retract=-1),dict(flow=301)]
        for values in cases:
            with self.subTest(values=values),self.assertRaises(service.FlowPlanError):pa.parse_request(request(**values))
        self.assertFalse(pa.is_request('x'*8193))
        with self.assertRaises(service.FlowPlanError):pa.parse_request(repr(dict(schema=4,machine=asdict(machine()),explicit=dict(fast=30),saved=dict(pa_cal_fast='ignored bad'))))

    def test_explicit_saved_hardware_default_provenance_and_no_silent_range_reduction(self):
        req=repr(dict(schema=4,machine=asdict(machine(nozzle=.6)),explicit=dict(fast=82),saved=dict(pa_cal_fast=25,pa_cal_base=2,pa_cal_lines=6)))
        spec,_=pa.parse_request(req);self.assertEqual((82,2,6,.3),(spec.fast,spec.base,spec.lines,spec.layer))
        import json
        origins=json.loads(spec.provenance_json)
        self.assertEqual(['explicit','saved','hardware','legacy-default'],[origins[k]for k in ('fast','base','layer','step')])
        self.assertEqual(6,spec.lines)

    def test_atomic_versions_cancel_and_both_engines_preserve_sealed_bytes(self):
        spec,req,raw,_=artifact(lines=3,base=1)
        with tempfile.TemporaryDirectory()as d:
            with ThreadPoolExecutor(max_workers=3)as pool:paths=list(pool.map(lambda _:pa.publish(d,spec,req)[0],range(3)))
            self.assertEqual(3,len(set(paths)));before={p:p.read_bytes()for p in paths}
            def stop():raise InterruptedError('cancelled')
            with self.assertRaises(InterruptedError):pa.publish(d,spec,req,stop)
            with patch.object(service.os,'link',side_effect=OSError('link failure')):
                with self.assertRaises(OSError):pa.publish(d,spec,req)
            self.assertEqual(before,{p:p.read_bytes()for p in paths});self.assertFalse(list(Path(d).rglob('*.tmp')))
            for p in paths:
                for engine in(stable,next_engine):
                    self.assertTrue(engine.process(str(p),retract_rewrite=True,verify_tagged=True)['skipped'])
                    self.assertEqual('foreign',engine._meta_finalize(str(p),force=True))
                    self.assertEqual(raw,p.read_bytes())
        with tempfile.TemporaryDirectory()as d:
            (Path(d)/'PA').symlink_to(Path(d)/'outside')
            with self.assertRaises(service.FlowPlanError):pa.publish(d,spec,req)
        for bad in(raw.replace(b'F=300',b'F=301',1),raw.replace(b'"base_layers":1',b'"base_layers":2',1)):
            with self.assertRaises(service.FlowPlanError):pa.verify(bad)

    def test_real_producer_fifo_snapshot_and_confirmation_do_not_start_or_replay(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True
            r.cmd('PA_PRINT_CREATE CONFIRM=1 LINES=3 PATTERN=ANGLE FAST=82 BASE=1')
            sv=r.p['save_variables']['variables'];self.assertNotIn('flow_plan_request',sv)
            r.cmd('PA_PRINT_CREATE CONFIRM=1 LINES=4 PATTERN=ANGLE FAST=82 BASE=1')
            self.assertNotIn('flow_plan_request',sv) # full snapshot, not just tool name
            r.cmd('PA_PRINT_CREATE CONFIRM=1 LINES=4 PATTERN=ANGLE FAST=82 BASE=1')
            self.assertEqual(4,sv['flow_plan_request']['schema']);values={k:str(v)for k,v in sv.items()};jobs=[];push=[]
            service.poll(dict(started=True,nonce=None),values,d,lambda *a,**kw:jobs.append((a,kw))or True,push.append)
            self.assertEqual('PASD',jobs[0][0][0]);self.assertEqual(dict(ram_min=60),jobs[0][1])
            sv['pa_cal_fast']=25;paths=jobs[0][0][2]();receipt,_=pa.verify(Path(paths[0]).read_bytes())
            self.assertEqual(82,receipt['parameters']['fast']);self.assertEqual(4,receipt['parameters']['lines'])
            self.assertEqual('ANGLE',receipt['parameters']['pattern']);self.assertFalse(r.moves)
            self.assertIsNone(r.sd.current_file);self.assertNotIn('SDCARD_PRINT_FILE','\n'.join(push))
            service.poll({},values,d,lambda *a,**kw:self.fail('replayed after restart'),push.append)

    def test_producer_freezes_actual_motion_flow_retract_and_smooth_inheritance(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True
            r.p['save_variables']['variables'].update(ov_velocity_on=True,ov_velocity=140,ov_square_corner_on=True,ov_square_corner=6,
                ov_min_cruise_on=True,ov_min_cruise=.3,ov_flow_on=True,ov_flow=107,ov_retract_len_on=True,ov_retract_len=.9,ov_retract_speed_on=True,ov_retract_speed=28)
            r.cmd('PA_PRINT_CREATE LINES=3');data=r.p['save_variables']['variables']['flow_plan_request'];spec,_=pa.parse_request(repr(data))
            self.assertEqual((140,6,.3,107,.9,28,.06),(spec.velocity,spec.scv,spec.mcr,spec.flow,spec.retract,spec.retract_speed,spec.smooth))


class ActualStream(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.spec,req,_,_=artifact(lines=3,base=1,scv=7,mcr=.2,flow=107)
        self.path,_=pa.publish(self.root,self.spec,req);self.r=Rig(self.root)
        from test_release97_material_profiles import context
        context(self.r)
        self.r.p['save_variables']['variables']['material']='PLA'
        self.r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
        self.r.start(self.path)
    def tearDown(self):
        if self.r.sd.current_file is not None:self.r.sd.current_file.close()
        self.tmp.cleanup()

    def test_actual_reader_success_result_frozen_math_and_complete_cleanup(self):
        r=self.r;r.body();r.run();self.assertEqual('complete',r.stats.state)
        self.assertEqual((False,3,2),(r.f['active'],r.f['test_line'],r.stats.current_layer))
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertAlmostEqual(.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.06,r.p['extruder']['smooth_time'])
        self.assertEqual(5,r.p['toolhead']['square_corner_velocity']);self.assertEqual(.37,r.p['toolhead']['minimum_cruise_ratio'])
        sv=r.p['save_variables']['variables'];sv.update(pa_cal_start=.1,pa_cal_step=.03,pa_test_start=.15,pa_test_step=.01)
        r.register('NOTIFY',lambda c:None,extended=True);r.cmd('PA_SD_RESULT SEG=3')
        self.assertAlmostEqual(.01,sv['ov_pa']);self.assertTrue(sv['ov_pa_on'])

    def test_pause_live_z_fan_resume_then_cancel_has_no_measurement_tail(self):
        r=self.r;r.body()
        r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and r.f['test_line']==1,'PAUSE')
        self.assertEqual('paused',r.stats.state)
        self.assertEqual(.2,r.p['toolhead']['minimum_cruise_ratio']);self.assertEqual(7,r.p['toolhead']['square_corner_velocity'])
        self.assertAlmostEqual(1.07,r.p['gcode_move']['extrude_factor'])
        r.cmd('FLOW_SD_Z DZ=0.025\nFLOW_SD_FAN PCT=75');z=r.p['gcode_move']['homing_origin']['z']
        self.assertAlmostEqual(.025,z);self.assertAlmostEqual(.75,r.p['fan']['speed'],places=2)
        r.cmd('RESUME');r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and r.f['test_line']==2,'CANCEL_PRINT\nCANCEL_PRINT')
        before=len(r.moves)
        if r.sd.current_file is not None:r.run()
        self.assertEqual(before,len(r.moves));self.assertFalse(r.f['active'])
        self.assertEqual('cancelled',r.stats.state);self.assertFalse(r.p['save_variables']['variables']['pa_sd_result'])
        self.assertEqual(.37,r.p['toolhead']['minimum_cruise_ratio']);self.assertEqual(0,r.p['heater_bed']['target'])
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 E=1 F=300')

    def test_cancel_at_bed_hotend_base_and_measurement_cannot_commit_result(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for stage in('bed','hotend','base','measurement'):
            with self.subTest(stage=stage):
                r=Rig(self.root);r.start(self.path)
                if stage=='bed':r.run();r.cmd('CANCEL_PRINT\nCANCEL_PRINT')
                elif stage=='hotend':r.run();r.heat();r.run();r.cmd('CANCEL_PRINT\nCANCEL_PRINT')
                else:
                    r.body();r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and bool(r.f['test_line'])==(stage=='measurement'),'CANCEL_PRINT\nCANCEL_PRINT')
                self.assertFalse(r.f['active']);self.assertFalse(r.p['save_variables']['variables']['pa_sd_result'])
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                before=len(r.moves)
                if r.sd.current_file is not None:r.run()
                self.assertEqual(before,len(r.moves))
                if r.sd.current_file is not None:r.sd.current_file.close()

    def test_missing_new_firmware_and_changed_hardware_reject_before_heat(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for kind in('helper','nozzle','hook','min_temp'):
            with self.subTest(kind=kind):
                r=Rig(self.root);r.start(self.path)
                if kind=='helper':del r.g.gcode_handlers['_PA_SD_BEGIN']
                elif kind=='nozzle':r.p['configfile']['settings']['extruder']['nozzle_diameter']=.6
                elif kind=='hook':r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
                else:r.p['configfile']['settings']['extruder']['min_extrude_temp']=230
                r.run();self.assertFalse(r.moves);self.assertFalse(r.f['active'])
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                if r.sd.current_file is not None:r.sd.current_file.close()

    def test_pre_begin_watcher_window_never_injects_legacy_start(self):
        r=self.r;r.stats.state='printing';r.sync()
        body=r.cfg.get('delayed_gcode _STATE_WATCHER','gcode');body='\n'.join(t.split('#',1)[0]for t in body.splitlines())
        output=reference.ENV.from_string(body).render(printer=deepcopy(r.p))
        for token in('_LEGACY_DIALOG','_LEGACY_PREP','SET_HEATER_TEMPERATURE','VARIABLE=mode'):self.assertNotIn(token,output)
        old=body.replace(",'PA/PA-V'",'')
        self.assertIn('_LEGACY_DIALOG',reference.ENV.from_string(old).render(printer=deepcopy(r.p)))

    def test_frozen_measurement_controls_and_result_blocked_during_print_pause(self):
        r=self.r;r.body();before=deepcopy(r.p['save_variables']['variables'])
        for cmd in('SET_LIVE_PRESSURE_ADVANCE VALUE=.1','SET_LIVE_PA_SMOOTH TIME=.1','SET_PRESSURE_ADVANCE ADVANCE=.1','PA_RESULT VALUE=.1','PA_SD_RESULT SEG=2'):
            r.cmd(cmd);self.assertEqual(before,r.p['save_variables']['variables'])
        for invalid in ('_PA_SD_VALUE ADVANCE=.1 TIME=.04 N=2','_PA_SD_VALUE ADVANCE=0 TIME=.04 N=1.5'):
            with self.assertRaises(r.g.error):r.cmd(invalid)
        r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0,'PAUSE');r.cmd('PA_SD_RESULT SEG=2')
        self.assertEqual(before,r.p['save_variables']['variables']);r.cmd('CANCEL_PRINT\nCANCEL_PRINT')

    def test_mesh_and_cleanup_failures_do_not_commit_success(self):
        r=self.r;r.run();r.heat()
        def broken(c):raise r.g.error('simulated probe failure')
        r.register('BED_MESH_CALIBRATE',broken,extended=True);r.run()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.moves);self.assertFalse(r.f['active'])
        self.assertFalse(r.p['save_variables']['variables']['pa_sd_result'])
        r=Rig(self.root);r.start(self.path);r.body()
        def restore_error(c):raise r.g.error('simulated restore failure')
        r.register('RESTORE_GCODE_STATE',restore_error,extended=True);r.run()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.p['save_variables']['variables']['pa_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()

    def test_lcd_two_click_start_and_result_path_are_not_legacy_direct_print(self):
        import configparser
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        self.assertEqual('PA_PRINT_CREATE CONFIRM=1',cfg.get('menu __main __maint __pa __go','gcode'))
        self.assertIn('PA_SD_RESULT',cfg.get('menu __main __maint __pa __res','gcode'))
        self.assertEqual('1',cfg.get('menu __main __maint __pa __base','input_min'))
        r=Rig(self.root);r.f.update(ready=True,file=str(self.path.relative_to(self.root)))
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNotNone(r.sd.current_file)
        if r.sd.current_file is not None:r.sd.current_file.close()


if __name__=='__main__':unittest.main()
