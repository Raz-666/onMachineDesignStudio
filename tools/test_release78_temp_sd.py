#!/usr/bin/env python3
"""Temperature SD oracle/FIFO and real pinned Klipper state-machine tests.

Devices and heat transfer are simulated. Not a physical print certificate.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
import configparser
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from shapely.geometry import LineString
from shapely.ops import unary_union
import r2_temp_sd as temp
import r2_flow_service as service
import r2_postproc as stable
import r2_postproc_next as next_engine
import test_release43_flow_sd as reference
from test_release76_pa_sd import Rig as BaseRig
from test_release41_flow_plan import machine
from test_calibration_and_pause_guards import CalibrationGuardTests,load_macro,render_gcode

ROOT=Path(__file__).resolve().parents[1]


def request(**explicit):return repr(dict(schema=6,machine=asdict(machine()),explicit=explicit,saved={}))
def artifact(**explicit):
    s,req=temp.parse_request(request(**explicit));raw=temp.build(s,req)
    return s,req,raw,temp.verify(raw)[1]
def moves(body):
    x=y=z=None;n=0;layer=0
    for text in body.splitlines():
        if text.startswith('_TEMP_SD_VALUE '):n=int(text.split(' N=')[1])
        if text.startswith('_FLOW_SD_LAYER '):layer=int(text.split('N=')[1])
        if not text.startswith('_FLOW_SD_MOVE '):continue
        d={k:float(v)for k,v in re.findall(r'\b([XYZEF])=(-?[0-9.]+)',text)}
        previous=(x,y);x=d.get('X',x);y=d.get('Y',y);z=d.get('Z',z)
        yield dict(x=x,y=y,z=z,e=d.get('E',0),feed=d['F'],xy='X'in d,previous=previous,n=n,layer=layer)


class Rig(BaseRig):
    def join(self):
        self.thread.join(30)
        if self.thread.is_alive():raise AssertionError('Temp SD worker exceeded 30 seconds')
    def finish(self):
        for _ in range(15):
            self.run()
            if not self.f['active']:return
            # .80: error cleanup deliberately retains active + cleanup_pending.
            # Stop driving the real worker at its terminal boundary; callers
            # still assert error/results/latches rather than fabricating EOF.
            if self.stats.state in ('error','cancelled') and self.sd.work_timer is None:return
            assert self.f['auto_wait']and not self.f['user_pause']
            self.heat()
        raise AssertionError('Temp SD exceeded bounded number of gates')
    def block_gate(self,n):
        for _ in range(15):
            self.run()
            if self.f['test_line']==n and self.f['auto_wait']:return
            assert self.f['active']and self.f['auto_wait']
            self.heat()
        raise AssertionError('Temp SD did not reach requested gate')


class GeometryAndQueue(unittest.TestCase):
    def test_actual_legacy_xy_e_decimal_feeds_temperatures_and_heights(self):
        for case in ({},{'blocks':2,'block':1,'step':5},{'blocks':3,'block':1.1,'layer':.16,'size':27.2,'speed':37.33}):
            with self.subTest(case=case):
                s,_,_,body=artifact(**case);p=CalibrationGuardTests()._printer()
                params=dict(START=s.start,STEP=s.step,BLOCK=s.block,BLOCKS=s.blocks,SIZE=s.size,LAYER=s.layer,SPEED=s.speed,
                            WIDTH=s.width,CENTER_X=s.center_x,CENTER_Y=s.center_y)
                old=render_gcode(load_macro('macros/12_maintenance.cfg','gcode_macro TEMP_TOWER_GEN'),p,params)
                begin=next(i for i,t in enumerate(old)if t.startswith('RESPOND MSG="Temp tower block'))
                legacy=[];z=None
                for text in old[begin:]:
                    if not text.startswith('G1 '):continue
                    d={k:float(v)for k,v in re.findall(r'\b([XYZEF])(-?[0-9.]+)',text)};z=d.get('Z',z)
                    if 'X'in d and d.get('E',0)>0:legacy.append((d['X'],d['Y'],z,d['E'],round(d['F'],5)))
                actual=[(r['x'],r['y'],r['z'],r['e'],r['feed']*(2 if r['layer']==1 else 1))for r in moves(body)if r['n']and r['xy']and r['e']>0]
                self.assertEqual(legacy,actual);self.assertEqual(4*s.layers,len(actual))
                self.assertEqual([s.start+i*s.step for i in range(int(s.blocks))],[float(v)for v in re.findall(r'^_TEMP_SD_VALUE TEMP=([-0-9.]+)',body,re.M)])
                self.assertEqual(int(s.blocks)+1,body.count('_FLOW_SD_HEAT STAGE=hotend'))
                receipt,_=temp.verify(temp.build(s,temp.parse_request(request(**case))[1]))
                self.assertEqual(int(s.block/s.layer),receipt['layers_per_block']);self.assertAlmostEqual(int(s.block/s.layer)*s.layer,receipt['actual_block_height'])

    def test_brim_contact_and_half_speed_layer_one_on_four_nozzles(self):
        for nozzle in (.3,.4,.6,.8):
            s,req=temp.parse_request(repr(dict(schema=6,machine=asdict(machine(nozzle=nozzle)),explicit=dict(blocks=2,block=1),saved={})))
            rows=list(moves(temp.verify(temp.build(s,req))[1]));beads=[];walls=[]
            for r in rows:
                if not r['xy']or r['e']<=0 or r['layer']!=1:continue
                bead=LineString([r['previous'],(r['x'],r['y'])]).buffer(s.width/2)
                beads.append(bead)
                if r['n']:walls.append(bead)
                self.assertEqual(s.speed*30,r['feed']);self.assertEqual(s.layer,r['z'])
            shape=unary_union(beads);self.assertEqual(1,len(getattr(shape,'geoms',[shape])))
            self.assertEqual(4,len(walls));self.assertAlmostEqual(s.bounds[0]-2-s.width/2,shape.bounds[0])

    def test_retract_balance_and_safe_gate_clearance_without_prime_debt(self):
        for retract in (0,.75,1.37):
            s,_,_,body=artifact(blocks=2,block=1,retract=retract);debt=0
            for r in moves(body):
                if r['e']<0:debt-=r['e']
                elif r['e']>0:
                    if r['xy']:self.assertAlmostEqual(0,debt)
                    debt=max(0,debt-r['e'])
            self.assertAlmostEqual(s.retract,debt)
            self.assertNotIn('G28',body);self.assertNotIn('TEMPERATURE_WAIT',body)
            chunks=body.split('_TEMP_SD_VALUE ')[1:]
            self.assertTrue(all(c.startswith('TEMP=')and '_FLOW_SD_HEAT STAGE=hotend\n_FLOW_SD_STAGE NAME=Druck'in c for c in chunks))

    def test_invalid_ranges_types_hardware_precision_and_unprintable_floor_fail_closed(self):
        cases=[dict(start=170),dict(start=280,step=5),dict(start=220.5),dict(step=0),dict(step=-.5),
            dict(start=220,step=-20),dict(block=.5),dict(blocks=1),dict(blocks=2.5),dict(blocks=True),
            dict(blocks=13),dict(block=40,blocks=12),dict(size=180,center_x=20),dict(size=0),dict(layer=.333),
            dict(layer=.7),dict(width=-1),dict(width=2),dict(speed=0),dict(speed='50'),dict(speed=float('inf')),
            dict(accel=1234.5),dict(fan=101),dict(fan=-1),dict(flow=301),dict(pa=.3),dict(smooth=0),dict(mcr=1.1),
            dict(retract=-1),dict(min_extrude=230),dict(velocity=20)]
        for case in cases:
            with self.subTest(case=case),self.assertRaises(service.FlowPlanError):temp.parse_request(request(**case))
        self.assertFalse(temp.is_request('x'*8193))
        with self.assertRaises(service.FlowPlanError):temp.parse_request(repr(dict(schema=6,machine=asdict(machine()),explicit=dict(speed=20),saved=dict(ttg_speed='bad'))))

    def test_provenance_preserves_legacy_layer_default_and_hardware_width(self):
        s,_=temp.parse_request(repr(dict(schema=6,machine=asdict(machine(nozzle=.3,max_velocity=200)),explicit=dict(speed=37),saved=dict(ttg_nb=3,ttg_speed=25))))
        self.assertEqual((37,3,.345,200,.2),(s.speed,s.blocks,s.width,s.velocity,s.layer))
        origins=json.loads(s.provenance_json);self.assertEqual(['explicit','saved','hardware','legacy-default'],[origins[k]for k in ('speed','blocks','velocity','layer')])

    def test_atomic_versions_cancellation_seals_and_both_postprocessors(self):
        s,req,raw,_=artifact(blocks=2,block=1)
        with tempfile.TemporaryDirectory()as d:
            with ThreadPoolExecutor(max_workers=3)as pool:paths=list(pool.map(lambda _:temp.publish(d,s,req)[0],range(3)))
            self.assertEqual(3,len(set(paths)));before={p:p.read_bytes()for p in paths}
            def stop():raise InterruptedError('cancelled')
            with self.assertRaises(InterruptedError):temp.publish(d,s,req,stop)
            with patch.object(service.os,'link',side_effect=OSError('link failed')):
                with self.assertRaises(OSError):temp.publish(d,s,req)
            self.assertEqual(before,{p:p.read_bytes()for p in paths});self.assertFalse(list(Path(d).rglob('*.tmp')))
            for p in paths:
                for engine in (stable,next_engine):
                    self.assertTrue(engine.process(str(p),retract_rewrite=True,verify_tagged=True)['skipped'])
                    self.assertEqual('foreign',engine._meta_finalize(str(p),force=True));self.assertEqual(raw,p.read_bytes())
        with tempfile.TemporaryDirectory()as d:
            (Path(d)/'Temp').symlink_to(Path(d)/'outside')
            with self.assertRaises(service.FlowPlanError):temp.publish(d,s,req)
        for bad in (raw.replace(b'F=300',b'F=301',1),raw.replace(b'"brim_mm":2',b'"brim_mm":3',1)):
            with self.assertRaises(service.FlowPlanError):temp.verify(bad)

    def test_fifo_full_snapshot_double_confirmation_frozen_floor_and_no_replay(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True;sv=r.p['save_variables']['variables']
            for count in (2,3):
                r.cmd('TEMP_PRINT_CREATE CONFIRM=1 BLOCKS=%d BLOCK=1'%count);self.assertNotIn('flow_plan_request',sv)
            r.cmd('TEMP_PRINT_CREATE CONFIRM=1 BLOCKS=3 BLOCK=1');self.assertEqual(6,sv['flow_plan_request']['schema'])
            values={k:str(v)for k,v in sv.items()};jobs=[];push=[]
            service.poll(dict(started=True,nonce=None),values,d,lambda *a,**kw:jobs.append((a,kw))or True,push.append)
            self.assertEqual('TempSD',jobs[0][0][0]);self.assertEqual(dict(ram_min=60),jobs[0][1])
            sv['ttg_nb']=12;paths=jobs[0][0][2]();receipt,_=temp.verify(Path(paths[0]).read_bytes())
            self.assertEqual(3,receipt['parameters']['blocks']);self.assertEqual(170,receipt['parameters']['min_extrude'])
            self.assertFalse(r.moves);self.assertIsNone(r.sd.current_file);self.assertNotIn('SDCARD_PRINT_FILE','\n'.join(push))
            service.poll({},values,d,lambda *a,**kw:self.fail('restart replay'),push.append)

    def test_producer_freezes_pa_motion_retract_flow_and_rejects_unknowns(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True;sv=r.p['save_variables']['variables']
            for cmd in ('TEMP_PRINT_CREATE UNKNOWN=1','TEMP_PRINT_CREATE START=nan','TEMP_PRINT_CREATE BLOCK=oops'):
                r.cmd(cmd);self.assertNotIn('flow_plan_request',sv)
            sv.update(ov_velocity_on=True,ov_velocity=180,ov_flow_on=True,ov_flow=107,ov_square_corner_on=True,ov_square_corner=7,ov_min_cruise_on=True,ov_min_cruise=.2,ov_retract_len_on=True,ov_retract_len=1.2,ov_retract_speed_on=True,ov_retract_speed=28)
            r.cmd('TEMP_PRINT_CREATE BLOCKS=2 BLOCK=1');s,_=temp.parse_request(repr(sv['flow_plan_request']))
            self.assertEqual((180,107,7,.2,.077,.06,1.2,28),(s.velocity,s.flow,s.scv,s.mcr,s.pa,s.smooth,s.retract,s.retract_speed))


class ActualStream(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.spec,req,_,_=artifact(blocks=2,block=1,flow=107,scv=7,mcr=.2,pa=.033,smooth=.05)
        self.path,_=temp.publish(self.root,self.spec,req);self.r=Rig(self.root)
        self.r.p['save_variables']['variables']['material']='PLA'
        self.r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
        self.r.start(self.path)
    def tearDown(self):
        if self.r.sd.current_file is not None:self.r.sd.current_file.close()
        self.tmp.cleanup()

    def test_success_result_frozen_math_and_complete_cleanup(self):
        r=self.r;r.body();r.finish();self.assertEqual('complete',r.stats.state)
        self.assertEqual((False,2,10),(r.f['active'],r.f['test_line'],r.stats.current_layer))
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertAlmostEqual(.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.06,r.p['extruder']['smooth_time'])
        self.assertEqual(5,r.p['toolhead']['square_corner_velocity']);self.assertEqual(.37,r.p['toolhead']['minimum_cruise_ratio'])
        sv=r.p['save_variables']['variables'];sv.update(ttg_start=250,ttg_step=10,ttg_nb=12)
        r.cmd('TEMP_SD_RESULT BLOCK=2');self.assertEqual(215,sv['ov_hotend_first']);self.assertEqual(215,sv['ov_hotend_after'])
        self.assertTrue(sv['ov_hotend_first_on']);self.assertTrue(sv['ov_hotend_after_on'])

    def test_cooling_gate_requires_real_window_and_respects_user_pause(self):
        r=self.r;r.body();r.block_gate(2)
        self.assertEqual(220,r.p['extruder']['temperature']);self.assertEqual(215,r.p['extruder']['target'])
        count=len(r.moves);r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
        self.assertTrue(r.f['auto_wait']);self.assertEqual('paused',r.stats.state);self.assertEqual(count,len(r.moves))
        r.cmd('PAUSE');r.heat();self.assertTrue(r.f['user_pause']);self.assertTrue(r.f['auto_wait'])
        r.cmd('FLOW_SD_Z DZ=0.025\nFLOW_SD_FAN PCT=75');self.assertAlmostEqual(.025,r.p['gcode_move']['homing_origin']['z'])
        r.cmd('RESUME');r.heat();r.finish();self.assertEqual('complete',r.stats.state)

    def test_pause_measured_block_frozen_settings_live_z_fan_resume_and_cancel_no_tail(self):
        r=self.r;r.body();r.block_gate(1);r.heat()
        r.interrupt(lambda n,d:n=='G1'and 'X'in d and float(d.get('E',0))>0,'PAUSE')
        self.assertEqual('paused',r.stats.state);self.assertEqual(.2,r.p['toolhead']['minimum_cruise_ratio'])
        self.assertAlmostEqual(1.07,r.p['gcode_move']['extrude_factor']);self.assertAlmostEqual(.033,r.p['extruder']['pressure_advance'])
        r.cmd('FLOW_SD_Z DZ=.025\nFLOW_SD_FAN PCT=75\nRESUME');r.block_gate(2);r.heat()
        r.interrupt(lambda n,d:n=='G1'and 'X'in d and float(d.get('E',0))>0,'CANCEL_PRINT\nCANCEL_PRINT')
        count=len(r.moves)
        if r.sd.current_file is not None:r.run()
        self.assertEqual(count,len(r.moves));self.assertEqual('cancelled',r.stats.state);self.assertFalse(r.f['active'])
        self.assertFalse(r.p['save_variables']['variables']['temp_sd_result'])
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 E=1 F=300')

    def test_cancel_at_bed_hotend_brim_and_cooling_gate_cannot_save_success(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for stage in ('bed','hotend','brim','cool'):
            with self.subTest(stage=stage):
                r=Rig(self.root);r.start(self.path)
                if stage=='bed':r.run()
                elif stage=='hotend':r.run();r.heat();r.run()
                elif stage=='cool':r.body();r.block_gate(2)
                else:r.body();r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0,'PAUSE')
                r.cmd('CANCEL_PRINT\nCANCEL_PRINT');self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target'])
                self.assertEqual(0,r.p['heater_bed']['target']);self.assertFalse(r.p['save_variables']['variables']['temp_sd_result'])
                count=len(r.moves)
                if r.sd.current_file is not None:r.run()
                self.assertEqual(count,len(r.moves))
                if r.sd.current_file is not None:r.sd.current_file.close()

    def test_timeout_or_external_target_change_aborts_gate(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for kind in ('timeout','target'):
            r=Rig(self.root);r.start(self.path);r.body();r.block_gate(2)
            if kind=='timeout':r.f['heat_ticks']=900
            else:r.p['extruder']['target']=230
            r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
            self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target']);self.assertFalse(r.p['save_variables']['variables']['temp_sd_result'])
            if r.sd.current_file is not None:r.sd.current_file.close()

    def test_missing_helper_changed_hardware_min_floor_or_error_hook_fail_before_heaters(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for kind in ('helper','nozzle','hook','min_temp'):
            r=Rig(self.root);r.start(self.path)
            if kind=='helper':del r.g.gcode_handlers['_TEMP_SD_BEGIN']
            elif kind=='nozzle':r.p['configfile']['settings']['extruder']['nozzle_diameter']=.6
            elif kind=='hook':r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
            else:r.p['configfile']['settings']['extruder']['min_extrude_temp']=180
            r.run();self.assertFalse(r.moves);self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target'])
            self.assertEqual(0,r.p['heater_bed']['target'])
            if r.sd.current_file is not None:r.sd.current_file.close()

    def test_manual_temp_and_live_pa_controls_cannot_change_frozen_test(self):
        r=self.r;r.body();r.block_gate(1);before=deepcopy(r.p['save_variables']['variables'])
        for cmd in ('SET_LIVE_HOTEND_TEMP T=240','SET_LIVE_BED_TEMP T=75','M104 S240','M109 S240','M140 S75','M190 S75','SET_LIVE_PRESSURE_ADVANCE VALUE=.1','TEMP_SD_RESULT BLOCK=1'):
            r.cmd(cmd);self.assertEqual(before,r.p['save_variables']['variables'])
            self.assertEqual(220,r.p['extruder']['target']);self.assertEqual(60,r.p['heater_bed']['target'])
        r.cmd('M104 S0');self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target'])

    def test_changed_print_temperature_rejects_positive_extrusion(self):
        r=self.r;r.body();r.block_gate(1);r.heat();r.cmd('_FLOW_SD_STAGE NAME=Druck')
        count=len(r.moves);r.p['extruder']['temperature']=210
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 Y=100 E=1 F=300')
        self.assertEqual(count,len(r.moves));r.run();self.assertEqual('error',r.stats.state);self.assertFalse(r.f['active'])

    def test_value_order_fraction_premature_finish_and_paused_result_are_guarded(self):
        r=self.r;r.body();before=deepcopy(r.p['save_variables']['variables'])
        for cmd in ('_TEMP_SD_VALUE TEMP=220 N=1.5','_TEMP_SD_VALUE TEMP=240 N=1','_TEMP_SD_VALUE TEMP=215 N=2','_TEMP_SD_FINISH'):
            with self.assertRaises(r.g.error):r.cmd(cmd)
        r.block_gate(1);r.cmd('TEMP_SD_RESULT BLOCK=1.5');self.assertEqual(before,r.p['save_variables']['variables'])
        r.cmd('CANCEL_PRINT\nCANCEL_PRINT')

    def test_mesh_or_restore_failure_cannot_commit_success(self):
        r=self.r;r.run();r.heat()
        def broken(c):raise r.g.error('simulated device failure')
        r.register('BED_MESH_CALIBRATE',broken,extended=True);r.run();self.assertEqual('error',r.stats.state)
        self.assertFalse(r.moves);self.assertFalse(r.f['active']);self.assertFalse(r.p['save_variables']['variables']['temp_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()
        r=Rig(self.root);r.start(self.path);r.body();r.register('RESTORE_GCODE_STATE',broken,extended=True);r.finish()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.p['save_variables']['variables']['temp_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()

    def test_retract_finish_regression_is_checked_with_real_nested_status(self):
        import r2_retract_sd as retract
        s,req=retract.parse_request(repr(dict(schema=5,machine=asdict(machine()),explicit=dict(blocks=2,block=1),saved={})))
        path,_=retract.publish(self.root,s,req)
        for bad in (False,True):
            r=Rig(self.root)
            if bad:r.cfg.set('gcode_macro _RETRACT_SD_FINISH','gcode',r.cfg.get('gcode_macro _RETRACT_SD_FINISH','gcode').replace('print_stats.info.current_layer','print_stats.current_layer'))
            r.start(path);r.body();r.run();self.assertEqual('error' if bad else 'complete',r.stats.state)
            self.assertEqual(not bad,bool(r.p['save_variables']['variables']['retract_sd_result']))
            if r.sd.current_file is not None:r.sd.current_file.close()

    def test_stats_fixture_matches_pinned_real_upstream_status_and_rejects_flat_counter(self):
        upstream=reference.load('print_stats');real=upstream.PrintStats.__new__(upstream.PrintStats)
        real.reset();real.info_total_layer=10;real.info_current_layer=3
        real.filename='test.gcode';real.state='paused'
        mock=reference.Stats();mock.total_layer=10;mock.current_layer=3;mock.filename='test.gcode';mock.state='paused'
        self.assertEqual(real.get_status(0),mock.get_status(0))
        self.assertNotIn('current_layer',real.get_status(0));self.assertEqual(3,real.get_status(0)['info']['current_layer'])
        r=self.r;r.cfg.set('gcode_macro _TEMP_SD_FINISH','gcode',r.cfg.get('gcode_macro _TEMP_SD_FINISH','gcode').replace('print_stats.info.current_layer','print_stats.current_layer'))
        r.body();r.finish();self.assertEqual('error',r.stats.state)
        self.assertFalse(r.p['save_variables']['variables']['temp_sd_result'])

    def test_pre_begin_watcher_window_and_lcd_two_click_start(self):
        r=self.r;r.stats.state='printing';r.sync();body=r.cfg.get('delayed_gcode _STATE_WATCHER','gcode')
        body='\n'.join(t.split('#',1)[0]for t in body.splitlines());output=reference.ENV.from_string(body).render(printer=deepcopy(r.p))
        for token in ('_LEGACY_DIALOG','_LEGACY_PREP','SET_HEATER_TEMPERATURE','VARIABLE=mode'):self.assertNotIn(token,output)
        self.assertIn('_LEGACY_DIALOG',reference.ENV.from_string(body.replace(",'Temp/Temp-V'",'')).render(printer=deepcopy(r.p)))
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        self.assertEqual('TEMP_PRINT_CREATE CONFIRM=1',cfg.get('menu __main __maint __tt __gen','gcode').strip())
        self.assertIn('TEMP_SD_RESULT',cfg.get('menu __main __maint __tt __best','gcode'))
        r=Rig(self.root);r.f.update(ready=True,file=str(self.path.relative_to(self.root)))
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNotNone(r.sd.current_file)
        if r.sd.current_file is not None:r.sd.current_file.close()


if __name__=='__main__':unittest.main()
