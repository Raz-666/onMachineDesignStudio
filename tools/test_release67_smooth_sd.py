#!/usr/bin/env python3
"""Actual pinned Klipper VirtualSD dispatch of the new executable Smooth path.

Device/machine status is simulated, never hardware/adhesion certification.
Independent legacy XY/E/feed, nominal bead coverage, and cancel oracles.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
import hashlib
import math
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from shapely.geometry import LineString
from shapely.ops import unary_union
import r2_smooth_sd as smooth
import r2_flow_sd as flow
import r2_flow_service as service
import r2_postproc as pp
import r2_postproc_next as nextpp
from test_calibration_and_pause_guards import load_macro,render_gcode
import test_release41_flow_plan as geometry
import test_release43_flow_sd as reference

ROOT=Path(__file__).resolve().parents[1]


def request(**explicit):
    return repr(dict(schema=3,machine=asdict(geometry.machine()),explicit=explicit,saved={}))


def spec_and_body(**explicit):
    spec,raw=smooth.parse_request(request(**explicit));data=smooth.build(spec,raw)
    return spec,smooth.verify(data)[1],data


def read_moves(body):
    """Independent coordinate interpreter: extract actual XY/E/F moves and Z."""
    x=y=z=None;result=[];line=0
    for text in body.splitlines():
        if text.startswith('_SMOOTH_SD_VALUE '):line=int(re.search(r' N=(\d+)',text)[1])
        if not text.startswith('_FLOW_SD_MOVE '):continue
        d={k:float(v)for k,v in re.findall(r'\b([XYZEF])=(-?[0-9.]+)',text)}
        previous=(x,y)
        x=d.get('X',x);y=d.get('Y',y);z=d.get('Z',z)
        result.append(dict(x=x,y=y,z=z,previous=previous,e=d.get('E',0),feed=d['F'],line=line,xy='X'in d or 'Y'in d))
    return result


class GeometryAndQueue(unittest.TestCase):
    def test_measurements_match_real_legacy_render_except_documented_base_z(self):
        for count,length,speed,spacing in ((3,30,42,2.5),(10,100,100,2.5),(19,100,83,2.5),(5,61.2,71,3.1)):
            spec,body,_=spec_and_body(lines=count,length=length,speed=speed,spacing=spacing)
            from test_calibration_and_pause_guards import CalibrationGuardTests
            printer=CalibrationGuardTests()._printer()
            printer['toolhead']['axis_maximum'].x=235;printer['toolhead']['axis_maximum'].y=235
            output=render_gcode(load_macro('macros/12_maintenance.cfg','gcode_macro CALIBRATE_PA_SMOOTH'),printer,dict(LINES=count,LINE_LEN=length,FAST=speed,SPACING=spacing))
            legacy=[tuple(map(float,m.groups()))for text in output if (m:=re.fullmatch(r'G1 X([0-9.]+) E([0-9.]+) F([0-9.]+)',text))][1:]
            measured=[(r['x'],r['e'],r['feed'])for r in read_moves(body)if r['line']and r['xy']and r['e']>0]
            self.assertEqual(len(legacy),len(measured));self.assertEqual(count,len(measured))
            for old,new in zip(legacy,measured):
                self.assertAlmostEqual(old[0],new[0],places=10) # Jinja float repr vs numeric serialization
                self.assertEqual(old[1:],new[1:]) # exact legacy E rounding and feed
            self.assertEqual([round(spec.start+i*spec.step,4)for i in range(count)],
                [float(t)for t in re.findall(r'^_SMOOTH_SD_VALUE PA=[0-9.]+ TIME=([0-9.]+)',body,re.M)])
            for r in read_moves(body):
                if r['line']and r['xy']and r['e']>0:self.assertAlmostEqual(2*spec.layer,r['z'])

    def test_first_layer_is_slow_and_measurements_have_nominal_full_base_support(self):
        for nozzle in (.25,.4,.6,.8):
            machine=asdict(geometry.machine(nozzle=nozzle))
            spec,req=smooth.parse_request(repr(dict(schema=3,machine=machine,explicit=dict(lines=5,speed=35),saved={})))
            moves=read_moves(smooth.verify(smooth.build(spec,req))[1]);base=[];measure=[]
            for r in moves:
                if not r['xy']or r['e']<=0:continue
                bead=LineString([r['previous'],(r['x'],r['y'])]).buffer(spec.width/2,cap_style=1)
                if r['line']:measure.append(bead)
                else:
                    self.assertLessEqual(r['feed'],spec.speed*30)
                    self.assertAlmostEqual(spec.layer,r['z']);base.append(bead)
            support=unary_union(base)
            for bead in measure:self.assertLess(bead.difference(support).area,1e-7)
            x0,y0,x1,y1=spec.base_bounds
            self.assertAlmostEqual(x0-2-spec.width/2,support.bounds[0],places=5)
            self.assertAlmostEqual(x1+2+spec.width/2,support.bounds[2],places=5)
            self.assertEqual(1,len(getattr(support,'geoms',[support]))) # contacting brim, no detached islands

    def test_every_measurement_has_balanced_recovery_after_travel(self):
        spec,body,_=spec_and_body();debt=0;measurements=0
        for r in read_moves(body):
            if r['e']<0:debt-=r['e']
            elif r['e']>0:
                if r['line']and r['xy']:
                    self.assertEqual(0,debt);measurements+=1
                debt=max(0,debt-r['e'])
        self.assertEqual(spec.lines,measurements);self.assertEqual(2,debt)
        self.assertNotIn('G28',body);self.assertNotIn('M109',body);self.assertNotIn('M190',body)

    def test_invalid_inputs_fail_closed_no_clamping_or_strings(self):
        for explicit in (dict(lines=3.2),dict(lines=True),dict(step=0),dict(start=.19,lines=3),dict(layer=.7),dict(speed=301),dict(pa=.201),dict(bed=120),dict(length=186),dict(spacing=10),dict(speed='100'),dict(extra=0),dict(speed=float('inf'))):
            with self.subTest(explicit=explicit):
                with self.assertRaises(service.FlowPlanError):smooth.parse_request(request(**explicit))
        with self.assertRaises(service.FlowPlanError):smooth.parse_request('x'*8193)

    def test_atomic_versions_and_cancel_never_overwrite_or_select(self):
        spec,req=smooth.parse_request(request(lines=3))
        with tempfile.TemporaryDirectory()as d:
            with ThreadPoolExecutor(max_workers=3)as pool:paths=list(pool.map(lambda _:smooth.publish(d,spec,req)[0],range(3)))
            self.assertEqual(3,len(set(paths)));before={p:p.read_bytes()for p in paths}
            class _JobCancelled(Exception):pass
            def stop():raise _JobCancelled()
            with self.assertRaises(_JobCancelled):smooth.publish(d,spec,req,stop)
            with patch.object(service.os,'link',side_effect=OSError('unsupported')):
                with self.assertRaises(OSError):smooth.publish(d,spec,req)
            self.assertEqual(before,{p:p.read_bytes()for p in paths})
            self.assertFalse(list(Path(d).rglob('*.tmp')))
            for p in paths:
                for engine in (pp,nextpp):
                    self.assertTrue(engine.process(str(p),retract_rewrite=True,verify_tagged=True)['skipped'])
                    self.assertEqual('foreign',engine._meta_finalize(str(p),force=True))
                    self.assertEqual(before[p],p.read_bytes())
        with tempfile.TemporaryDirectory()as d:
            (Path(d)/'Smooth').symlink_to(Path(d)/'outside')
            with self.assertRaises(service.FlowPlanError):smooth.publish(d,spec,req)

    def test_shared_start_refactor_preserves_frozen_flow_files_byte_for_byte(self):
        fixtures=json.loads((ROOT/'tools/fixtures/calibration/flow-sd-26.66-sha256.json').read_text())
        for case in fixtures['cases']:
            spec,req=flow.parse_print_request(reference.raw_request(**case['explicit']))
            raw=flow.build(spec,req)
            self.assertEqual(case['bytes'],len(raw));self.assertEqual(case['sha256'],hashlib.sha256(raw).hexdigest())

    def test_seal_rejects_changed_body_or_manifest(self):
        _,_,raw=spec_and_body(lines=3)
        for changed in (raw.replace(b'F=300',b'F=301',1),raw.replace(b'"base_layers":1',b'"base_layers":2',1)):
            with self.assertRaises(service.FlowPlanError):smooth.verify(changed)

    def test_actual_producer_to_existing_fifo_never_autostarts_or_replays(self):
        with tempfile.TemporaryDirectory()as d:
            r=reference.Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True
            r.cmd('SMOOTH_PRINT_CREATE LINES=5 FAST=83 PA=0.067')
            sv=r.p['save_variables']['variables'];self.assertEqual(3,sv['flow_plan_request']['schema'])
            values={k:str(v)for k,v in sv.items()};jobs=[];push=[]
            service.poll(dict(started=True,nonce=None),values,d,lambda *a,**kw:jobs.append((a,kw))or True,push.append)
            self.assertEqual('SmoothSD',jobs[0][0][0]);self.assertEqual(dict(ram_min=60),jobs[0][1])
            sv['pa_cal_fast']=42 # editing later must not alter the queued snapshot
            paths=jobs[0][0][2]();receipt,_=smooth.verify(Path(paths[0]).read_bytes())
            self.assertEqual(83,receipt['parameters']['speed']);self.assertEqual(5,receipt['parameters']['lines'])
            self.assertNotIn('SDCARD_PRINT_FILE','\n'.join(push));self.assertFalse(r.moves);self.assertIsNone(r.sd.current_file)
            service.poll({},values,d,lambda *a,**kw:self.fail('replayed after restart'),push.append)


class ActualStream(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        spec,req=smooth.parse_request(request(lines=5));self.path,_=smooth.publish(self.root,spec,req)
        self.r=reference.Rig(self.root)
        from test_release97_material_profiles import context
        context(self.r)
        self.r.p['save_variables']['variables']['material']='PLA'
        self.r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
        self.r.start(self.path)
    def tearDown(self):
        if self.r.sd.current_file is not None:self.r.sd.current_file.close()
        self.tmp.cleanup()
    def test_real_reader_success_cleanup_result_snapshot_and_no_stale_setting_math(self):
        r=self.r;r.body();r.run()
        self.assertEqual('complete',r.stats.state);self.assertFalse(r.f['active']);self.assertEqual(2,r.stats.current_layer)
        self.assertEqual(5,r.f['test_line']);self.assertEqual(0,r.p['heater_bed']['target']);self.assertEqual(0,r.p['extruder']['target'])
        self.assertAlmostEqual(.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.06,r.p['extruder']['smooth_time'])
        sv=r.p['save_variables']['variables'];sv.update(smooth_test_start=.1,smooth_test_step=.02)
        # Real result uses completed snapshot .02 + 3*.01, not edited values .16.
        r.register('NOTIFY',lambda c:None,extended=True) # display/sound device, not result math
        r.cmd('SMOOTH_SD_RESULT SEG=4');self.assertAlmostEqual(.05,sv['ov_pa_smooth'])
        self.assertEqual(0,r.p['fan']['speed'])

    def test_real_measurement_pause_live_z_fan_resume_then_cancel_has_no_tail(self):
        r=self.r;r.body()
        predicate=lambda n,d:n=='G1'and float(d.get('E',0))>0 and r.f['test_line']>0
        r.interrupt(predicate,'PAUSE');self.assertEqual('paused',r.stats.state)
        r.cmd('FLOW_SD_Z DZ=0.025\nFLOW_SD_FAN PCT=75');z=r.p['gcode_move']['homing_origin']['z']
        r.cmd('RESUME');r.interrupt(predicate,'CANCEL_PRINT')
        self.assertEqual(z,r.moves[-1]['z_offset']);self.assertAlmostEqual(191/255,r.moves[-1]['fan'])
        before=len(r.moves);r.cmd('CANCEL_PRINT');self.assertIsNone(r.sd.current_file)
        self.assertEqual(before,len(r.moves));self.assertFalse(r.f['active'])
        self.assertFalse(r.p['save_variables']['variables']['smooth_sd_result'])
        with self.assertRaises(r.g.error):r.cmd('_SMOOTH_SD_VALUE PA=.05 TIME=.1 N=1')

    def test_cancel_in_heat_and_base_and_measurements_leaves_no_success_result(self):
        for phase in ('bed','hotend','base','measurement'):
            with self.subTest(phase=phase):
                r=reference.Rig(self.root);r.start(self.path);r.run()
                if phase!='bed':r.heat();r.run()
                if phase in ('base','measurement'):
                    r.heat();r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and (r.f['test_line']>0 if phase=='measurement'else r.f['test_line']==0),'CANCEL_PRINT')
                    r.cmd('CANCEL_PRINT')
                else:r.cmd('CANCEL_PRINT\nCANCEL_PRINT')
                self.assertIsNone(r.sd.current_file);self.assertFalse(r.f['active'])
                self.assertFalse(r.p['save_variables']['variables']['smooth_sd_result'])
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])

    def test_old_firmware_missing_first_helper_fails_before_any_heat_or_motion(self):
        r=self.r;del r.g.gcode_handlers['_SMOOTH_SD_BEGIN'];r.run()
        self.assertFalse(r.moves);self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertFalse(r.f['active'])

    def test_pre_begin_reader_window_does_not_inject_legacy_start(self):
        r=self.r;r.stats.state='printing';r.sync()
        source=r.cfg.get('delayed_gcode _STATE_WATCHER','gcode')
        cleaned='\n'.join(line.split('#',1)[0]for line in source.splitlines())
        output=reference.ENV.from_string(cleaned).render(printer=reference.deepcopy(r.p))
        for forbidden in ('_LEGACY_DIALOG','_LEGACY_PREP','SET_HEATER_TEMPERATURE','VARIABLE=mode'):
            self.assertNotIn(forbidden,output)
        old=cleaned.replace(",\'Smooth/Smooth-V\'",'')
        self.assertIn('_LEGACY_DIALOG',reference.ENV.from_string(old).render(printer=reference.deepcopy(r.p)))

    def test_all_normal_pa_controls_cannot_override_test_or_persist_new_values(self):
        r=self.r;r.body()
        before=dict(r.p['save_variables']['variables']);pa=r.p['extruder']['pressure_advance'];t=r.p['extruder']['smooth_time']
        for command in ('SET_LIVE_PA_SMOOTH TIME=.1','SET_LIVE_PRESSURE_ADVANCE VALUE=.1','SET_PRESSURE_ADVANCE ADVANCE=.1 SMOOTH_TIME=.1'):
            r.cmd(command)
            self.assertEqual(before,r.p['save_variables']['variables']);self.assertEqual(pa,r.p['extruder']['pressure_advance']);self.assertEqual(t,r.p['extruder']['smooth_time'])
        r.run() # let the actual worker drain; do_pause needs a running worker

    def test_changed_hardware_or_missing_error_hook_blocks_before_heating(self):
        for field in ('nozzle','hook','min_temp'):
            with self.subTest(field=field):
                r=reference.Rig(self.root);r.start(self.path)
                if field=='nozzle':r.p['configfile']['settings']['extruder']['nozzle_diameter']=.6
                elif field=='hook':r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
                else:r.p['configfile']['settings']['extruder']['min_extrude_temp']=230
                r.run();self.assertFalse(r.moves);self.assertEqual('error',r.stats.state)
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                if r.sd.current_file is not None:r.sd.current_file.close();r.sd.current_file=None

    def test_cleanup_failure_does_not_commit_success_result(self):
        r=self.r;r.body()
        def broken(c):raise r.g.error('simulated restore failure')
        r.register('RESTORE_GCODE_STATE',broken,extended=True)
        r.run()
        self.assertFalse(r.p['save_variables']['variables']['smooth_sd_result'])
        self.assertEqual('error',r.stats.state);self.assertEqual(0,r.p['extruder']['target'])

    def test_mesh_error_cannot_publish_success_or_resume_measurement_tail(self):
        r=self.r;r.run();r.heat()
        def broken(c):raise r.g.error('simulated probe failure')
        r.register('BED_MESH_CALIBRATE',broken,extended=True);r.run()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.f['active']);self.assertFalse(r.moves)
        self.assertFalse(r.p['save_variables']['variables']['smooth_sd_result'])
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 E=1 F=300')

    def test_result_cannot_be_applied_during_pause_or_after_cancel(self):
        r=self.r;r.body()
        r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0,'PAUSE')
        sv=r.p['save_variables']['variables'];sv['smooth_sd_result']=dict(start=.02,step=.01,lines=5)
        before=dict(sv);r.cmd('SMOOTH_SD_RESULT SEG=2');self.assertEqual(before,sv)
        sv['smooth_sd_result']={};r.cmd('CANCEL_PRINT\nCANCEL_PRINT')
        r.cmd('SMOOTH_SD_RESULT SEG=2');self.assertNotIn('ov_pa_smooth',sv)

    def test_producer_confirmation_is_bound_to_full_snapshot_no_first_click_enqueue(self):
        r=reference.Rig(self.root);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True
        r.cmd('SMOOTH_PRINT_CREATE CONFIRM=1 LINES=5')
        self.assertNotIn('flow_plan_nonce',r.p['save_variables']['variables'])
        r.p['gcode_macro _STATE']['gen_arm']='smooth_sd_create'
        r.cmd('SMOOTH_PRINT_CREATE CONFIRM=1 LINES=6') # changed value must re-arm
        self.assertNotIn('flow_plan_nonce',r.p['save_variables']['variables'])
        r.cmd('SMOOTH_PRINT_CREATE CONFIRM=1 LINES=6')
        self.assertEqual(1,r.p['save_variables']['variables']['flow_plan_nonce'])
        self.assertTrue(r.p['gcode_macro _FLOW_PLAN_UI']['pending']);self.assertFalse(r.moves)

    def test_lcd_two_confirmations_bound_to_same_smooth_file(self):
        r=reference.Rig(self.root);r.f.update(ready=True,file=str(self.path.relative_to(self.root)))
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.p['gcode_macro _STATE']['gen_arm']='flow_sd_start'
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNotNone(r.sd.current_file);r.sd.current_file.close();r.sd.current_file=None
        self.assertFalse(r.f['ready'])


if __name__=='__main__':unittest.main()
