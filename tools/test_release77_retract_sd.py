#!/usr/bin/env python3
"""Frozen Retract geometry/oracle, FIFO and pinned actual VirtualSD integration.

Simulated devices, not a physical print/adhesion/MCU acceptance certificate.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
import configparser
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from shapely.geometry import LineString
from shapely.ops import unary_union
import r2_retract_sd as rt
import r2_flow_service as service
import r2_postproc as stable
import r2_postproc_next as next_engine
import test_release43_flow_sd as reference
from test_release76_pa_sd import Rig
from test_release41_flow_plan import machine
from test_calibration_and_pause_guards import CalibrationGuardTests,load_macro,render_gcode

ROOT=Path(__file__).resolve().parents[1]


def request(**explicit):return repr(dict(schema=5,machine=asdict(machine()),explicit=explicit,saved={}))
def artifact(**explicit):
    spec,req=rt.parse_request(request(**explicit));raw=rt.build(spec,req)
    return spec,req,raw,rt.verify(raw)[1]
def moves(body):
    x=y=z=None;n=0;layer=0
    for text in body.splitlines():
        if text.startswith('_RETRACT_SD_VALUE '):n=int(text.split(' N=')[1])
        if text.startswith('_FLOW_SD_LAYER '):layer=int(text.split('N=')[1])
        if not text.startswith('_FLOW_SD_MOVE '):continue
        d={k:float(v)for k,v in re.findall(r'\b([XYZEF])=(-?[0-9.]+)',text)}
        previous=(x,y);x=d.get('X',x);y=d.get('Y',y);z=d.get('Z',z)
        yield dict(x=x,y=y,z=z,e=d.get('E',0),feed=d['F'],xy='X'in d,previous=previous,n=n,layer=layer)


class GeometryAndQueue(unittest.TestCase):
    def test_shipped_legacy_xy_e_feeds_blocks_and_actual_heights_are_preserved(self):
        for case in ({'blocks':2,'block':1},{'blocks':3,'block':1.1,'layer':.16,'tower':8.2,'distance':33.4,'speed':37.33,'retract_speed':32.7},{}):
            with self.subTest(case=case):
                s,_,_,body=artifact(**case);p=CalibrationGuardTests()._printer()
                params=dict(START=s.start,STEP=s.step,BLOCK=s.block,BLOCKS=s.blocks,DIST=s.distance,TOWER=s.tower,
                    RETRACT_SPEED=s.retract_speed,LAYER=s.layer,SPEED=s.speed,TRAVEL_SPEED=s.travel_speed,WIDTH=s.width,
                    CENTER_X=s.center_x,CENTER_Y=s.center_y)
                rendered=render_gcode(load_macro('macros/12_maintenance.cfg','gcode_macro RETRACT_TOWER'),p,params)
                begin=next(i for i,t in enumerate(rendered)if t.startswith('RESPOND MSG="Retract block'))
                legacy=[];z=None
                for text in rendered[begin:]:
                    if not text.startswith('G1 '):continue
                    d={k:float(v)for k,v in re.findall(r'\b([XYZEF])(-?[0-9.]+)',text)}
                    z=d.get('Z',z)
                    if 'X'in d and d.get('E',0)>0:legacy.append((d['X'],d['Y'],z,d['E'],round(d['F'],5)))
                actual=[(r['x'],r['y'],r['z'],r['e'],r['feed']*(2 if r['layer']==1 else 1))for r in moves(body)if r['n']and r['xy']and r['e']>0]
                self.assertEqual(legacy,actual);self.assertEqual(8*s.layers,len(actual))
                values=[float(v)for v in re.findall(r'^_RETRACT_SD_VALUE LENGTH=([0-9.]+)',body,re.M)]
                self.assertEqual([round(s.start+i*s.step,2)for i in range(int(s.blocks))],values)
                receipt,_=rt.verify(rt.build(s,rt.parse_request(request(**case))[1]))
                self.assertEqual(int(s.block/s.layer),receipt['layers_per_block'])
                self.assertAlmostEqual(int(s.block/s.layer)*s.layer,receipt['actual_block_height'])

    def test_manual_retract_travel_hop_unretract_sequence_matches_legacy_for_every_layer(self):
        s,_,_,body=artifact(blocks=3,block=.8,start=0,step=.37,retract_speed=32.7,travel_speed=111.7)
        measured=list(moves(body));measured=measured[next(i for i,r in enumerate(measured)if r['n']):]
        # Each layer: Z, 4 left edges, retract, cross, unretract, 4 right
        # edges, retract, Z+0.4 hop, cross back, unretract (16 moves).
        for i in range(s.layers):
            rows=measured[i*16:(i+1)*16];v=round(s.start+(i//s.layers_per_block)*s.step,2)
            self.assertEqual(16,len(rows));self.assertEqual(-v,rows[5]['e']);self.assertEqual(v,rows[7]['e'])
            self.assertEqual(-v,rows[12]['e']);self.assertEqual(v,rows[15]['e'])
            self.assertAlmostEqual(s.retract_speed*60,rows[5]['feed'])
            self.assertAlmostEqual(s.travel_speed*60,rows[6]['feed'])
            self.assertAlmostEqual(round((i+1)*s.layer+.4,2),rows[13]['z'])
            self.assertEqual(s.masts[1][:2],(rows[6]['x'],rows[6]['y']))
            self.assertEqual(s.masts[0][:2],(rows[14]['x'],rows[14]['y']))

    def test_brims_contact_both_masts_no_double_perimeter_and_first_layer_half_speed(self):
        for nozzle in (.3,.4,.6,.8):
            s,req=rt.parse_request(repr(dict(schema=5,machine=asdict(machine(nozzle=nozzle)),explicit=dict(blocks=2,block=1),saved={})))
            rows=list(moves(rt.verify(rt.build(s,req))[1]));brim=[];walls=[]
            for r in rows:
                if not r['xy']or r['e']<=0:continue
                line=LineString([r['previous'],(r['x'],r['y'])])
                if not r['n']:brim.append(line.buffer(s.width/2))
                elif r['layer']==1:walls.append(line.buffer(s.width/2))
                if r['layer']==1:self.assertEqual(s.speed*60/2,r['feed'])
            shape=unary_union(brim+walls)
            self.assertEqual(2,len(shape.geoms))
            for a,b,c,d in s.masts:
                self.assertTrue(any(abs(g.bounds[0]-(a-2-s.width/2))<1e-5 for g in shape.geoms))
            self.assertEqual(8,len(walls))
            self.assertTrue(all(r['z']==s.layer for r in rows if r['xy']and r['e']>0 and not r['n']))

    def test_no_residual_prime_retraction_debt_before_any_extruding_xy_move(self):
        for start in (0,.5,2.33):
            s,_,_,body=artifact(blocks=2,block=1,start=start,step=.25);debt=0
            for r in moves(body):
                if r['e']<0:debt-=r['e']
                elif r['e']>0:
                    if r['xy']:self.assertAlmostEqual(0,debt)
                    debt=max(0,debt-r['e'])
            self.assertAlmostEqual(s.start,debt)
            self.assertNotIn('G28',body);self.assertNotIn('TEMPERATURE_WAIT',body)

    def test_invalid_ranges_types_precision_or_hardware_fail_without_clamping(self):
        cases=[dict(block=.5),dict(blocks=1),dict(blocks=2.5),dict(blocks=True),dict(blocks=16),
            dict(start=9,step=1),dict(step=-1),dict(start=.123),dict(layer=.001),dict(layer=.333),
            dict(layer=.7),dict(block=30,blocks=15),dict(tower=40,distance=41),dict(width=-1),
            dict(width=2),dict(center_x=5),dict(center_y=235),dict(distance=180,tower=40),dict(speed=0),
            dict(retract_speed=101),dict(accel=1234.5),dict(hotend=281),dict(flow=301),dict(velocity=100),
            dict(pa=.3),dict(smooth=0),dict(scv=21),dict(mcr=1.1),dict(speed='50'),dict(step=float('inf'))]
        for case in cases:
            with self.subTest(case=case),self.assertRaises(service.FlowPlanError):rt.parse_request(request(**case))
        self.assertFalse(rt.is_request('x'*8193))
        with self.assertRaises(service.FlowPlanError):rt.parse_request(repr(dict(schema=5,machine=asdict(machine()),explicit=dict(speed=20),saved=dict(rt_speed='bad'))))

    def test_explicit_saved_hardware_defaults_have_frozen_provenance(self):
        s,_=rt.parse_request(repr(dict(schema=5,machine=asdict(machine(nozzle=.3,max_velocity=200)),explicit=dict(speed=37),saved=dict(rt_nb=3,rt_speed=25))))
        self.assertEqual((37,3,.345,200,.2),(s.speed,s.blocks,s.width,s.velocity,s.layer))
        origins=json.loads(s.provenance_json);self.assertEqual(['explicit','saved','hardware','legacy-default'],[origins[k]for k in ('speed','blocks','velocity','layer')])

    def test_atomic_versions_cancel_failures_seals_and_postprocessors(self):
        s,req,raw,_=artifact(blocks=2,block=1)
        with tempfile.TemporaryDirectory()as d:
            with ThreadPoolExecutor(max_workers=3)as pool:paths=list(pool.map(lambda _:rt.publish(d,s,req)[0],range(3)))
            self.assertEqual(3,len(set(paths)));before={p:p.read_bytes()for p in paths}
            def stop():raise InterruptedError('cancelled')
            with self.assertRaises(InterruptedError):rt.publish(d,s,req,stop)
            with patch.object(service.os,'link',side_effect=OSError('link failure')):
                with self.assertRaises(OSError):rt.publish(d,s,req)
            self.assertEqual(before,{p:p.read_bytes()for p in paths});self.assertFalse(list(Path(d).rglob('*.tmp')))
            for p in paths:
                for engine in (stable,next_engine):
                    self.assertTrue(engine.process(str(p),retract_rewrite=True,verify_tagged=True)['skipped'])
                    self.assertEqual('foreign',engine._meta_finalize(str(p),force=True));self.assertEqual(raw,p.read_bytes())
        with tempfile.TemporaryDirectory()as d:
            (Path(d)/'Retract').symlink_to(Path(d)/'outside')
            with self.assertRaises(service.FlowPlanError):rt.publish(d,s,req)
        for bad in (raw.replace(b'F=300',b'F=301',1),raw.replace(b'"brim_mm":2',b'"brim_mm":3',1)):
            with self.assertRaises(service.FlowPlanError):rt.verify(bad)

    def test_producer_fifo_complete_snapshot_confirmation_and_no_replay_or_autostart(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True;sv=r.p['save_variables']['variables']
            for count in (2,3):
                r.cmd('RETRACT_PRINT_CREATE CONFIRM=1 BLOCKS=%d BLOCK=1'%count);self.assertNotIn('flow_plan_request',sv)
            r.cmd('RETRACT_PRINT_CREATE CONFIRM=1 BLOCKS=3 BLOCK=1');self.assertEqual(5,sv['flow_plan_request']['schema'])
            values={k:str(v)for k,v in sv.items()};jobs=[];push=[]
            service.poll(dict(started=True,nonce=None),values,d,lambda *a,**kw:jobs.append((a,kw))or True,push.append)
            self.assertEqual('RetractSD',jobs[0][0][0]);self.assertEqual(dict(ram_min=60),jobs[0][1])
            sv['rt_nb']=15;paths=jobs[0][0][2]();receipt,_=rt.verify(Path(paths[0]).read_bytes())
            self.assertEqual(3,receipt['parameters']['blocks']);self.assertFalse(r.moves);self.assertIsNone(r.sd.current_file)
            self.assertNotIn('SDCARD_PRINT_FILE','\n'.join(push))
            service.poll({},values,d,lambda *a,**kw:self.fail('restart replay'),push.append)

    def test_producer_inherits_motion_pa_flow_and_rejects_unknown_or_invalid_strings(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True;sv=r.p['save_variables']['variables']
            for command in ('RETRACT_PRINT_CREATE UNKNOWN=1','RETRACT_PRINT_CREATE START=nan','RETRACT_PRINT_CREATE BLOCK=oops'):
                r.cmd(command);self.assertNotIn('flow_plan_request',sv)
            sv.update(ov_velocity_on=True,ov_velocity=180,ov_flow_on=True,ov_flow=107,ov_square_corner_on=True,ov_square_corner=7,ov_min_cruise_on=True,ov_min_cruise=.2)
            r.cmd('RETRACT_PRINT_CREATE BLOCKS=2 BLOCK=1');s,_=rt.parse_request(repr(sv['flow_plan_request']))
            self.assertEqual((180,107,7,.2,.077,.06),(s.velocity,s.flow,s.scv,s.mcr,s.pa,s.smooth))


class ActualStream(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.spec,req,_,_=artifact(blocks=2,block=1,flow=107,scv=7,mcr=.2,pa=.033,smooth=.05)
        self.path,_=rt.publish(self.root,self.spec,req);self.r=Rig(self.root)
        from test_release97_material_profiles import context
        context(self.r)
        self.r.p['save_variables']['variables']['material']='PLA'
        self.r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
        self.r.start(self.path)
    def tearDown(self):
        if self.r.sd.current_file is not None:self.r.sd.current_file.close()
        self.tmp.cleanup()

    def test_success_complete_result_frozen_math_and_cleanup(self):
        r=self.r;r.body();r.run();self.assertEqual('complete',r.stats.state)
        self.assertEqual((False,2,10),(r.f['active'],r.f['test_line'],r.stats.current_layer))
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertAlmostEqual(.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.06,r.p['extruder']['smooth_time'])
        self.assertEqual(5,r.p['toolhead']['square_corner_velocity']);self.assertEqual(.37,r.p['toolhead']['minimum_cruise_ratio'])
        sv=r.p['save_variables']['variables'];sv.update(rt_start=5,rt_step=2,rt_nb=15)
        # .92: this explicit result edit must not arm/store without native
        # firmware_retraction. Only this positive path installs the actual
        # pinned module; other minimal/no-module fixtures stay unchanged.
        r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertNotIn('ov_retract_len',sv)
        self.assertTrue(any(n=='RESPOND' and 'firmware_retraction fehlt' in p.get('MSG','') for n,p in r.events))
        from test_release88_unretract_extra import install
        fr=install(r)
        r.cmd('RETRACT_SD_RESULT BLOCK=2');self.assertEqual(1,sv['ov_retract_len']);self.assertTrue(sv['ov_retract_len_on'])
        self.assertEqual((1.,35.,40.,.08),(fr.retract_length,fr.retract_speed,fr.unretract_speed,fr.unretract_extra_length))

    def test_pause_live_z_fan_frozen_motion_resume_cancel_no_tail_or_result(self):
        r=self.r;r.body();r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and r.f['test_line']==1,'PAUSE')
        self.assertEqual('paused',r.stats.state);self.assertEqual(.2,r.p['toolhead']['minimum_cruise_ratio'])
        self.assertEqual(7,r.p['toolhead']['square_corner_velocity']);self.assertAlmostEqual(1.07,r.p['gcode_move']['extrude_factor'])
        self.assertAlmostEqual(.033,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.05,r.p['extruder']['smooth_time'])
        r.cmd('FLOW_SD_Z DZ=0.025\nFLOW_SD_FAN PCT=75');self.assertAlmostEqual(.025,r.p['gcode_move']['homing_origin']['z'])
        self.assertAlmostEqual(.75,r.p['fan']['speed'],places=2)
        r.cmd('RESUME');r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and r.f['test_line']==2,'CANCEL_PRINT\nCANCEL_PRINT')
        count=len(r.moves)
        if r.sd.current_file is not None:r.run()
        self.assertEqual(count,len(r.moves));self.assertFalse(r.f['active']);self.assertEqual('cancelled',r.stats.state)
        self.assertFalse(r.p['save_variables']['variables']['retract_sd_result']);self.assertEqual(.37,r.p['toolhead']['minimum_cruise_ratio'])
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 E=1 F=300')

    def test_cancel_during_bed_hotend_brim_or_measurement_invalidates_success(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for stage in ('bed','hotend','brim','measurement'):
            with self.subTest(stage=stage):
                r=Rig(self.root);r.start(self.path)
                if stage=='bed':r.run();r.cmd('CANCEL_PRINT\nCANCEL_PRINT')
                elif stage=='hotend':r.run();r.heat();r.run();r.cmd('CANCEL_PRINT\nCANCEL_PRINT')
                else:r.body();r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0 and bool(r.f['test_line'])==(stage=='measurement'),'CANCEL_PRINT\nCANCEL_PRINT')
                self.assertFalse(r.f['active']);self.assertFalse(r.p['save_variables']['variables']['retract_sd_result'])
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                before=len(r.moves)
                if r.sd.current_file is not None:r.run()
                self.assertEqual(before,len(r.moves))
                if r.sd.current_file is not None:r.sd.current_file.close()

    def test_missing_firmware_changed_hardware_or_min_temp_fail_before_heaters_and_moves(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for kind in ('helper','nozzle','hook','min_temp'):
            with self.subTest(kind=kind):
                r=Rig(self.root);r.start(self.path)
                if kind=='helper':del r.g.gcode_handlers['_RETRACT_SD_BEGIN']
                elif kind=='nozzle':r.p['configfile']['settings']['extruder']['nozzle_diameter']=.6
                elif kind=='hook':r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
                else:r.p['configfile']['settings']['extruder']['min_extrude_temp']=230
                r.run();self.assertFalse(r.moves);self.assertFalse(r.f['active'])
                self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
                if r.sd.current_file is not None:r.sd.current_file.close()

    def test_watcher_window_does_not_inject_legacy_start(self):
        r=self.r;r.stats.state='printing';r.sync();body=r.cfg.get('delayed_gcode _STATE_WATCHER','gcode')
        body='\n'.join(t.split('#',1)[0]for t in body.splitlines())
        output=reference.ENV.from_string(body).render(printer=deepcopy(r.p))
        for token in ('_LEGACY_DIALOG','_LEGACY_PREP','SET_HEATER_TEMPERATURE','VARIABLE=mode'):self.assertNotIn(token,output)
        self.assertIn('_LEGACY_DIALOG',reference.ENV.from_string(body.replace(",'Retract/Retract-V'",'')).render(printer=deepcopy(r.p)))

    def test_value_and_result_guards_reject_wrong_order_fraction_or_active_print(self):
        r=self.r;r.body();before=deepcopy(r.p['save_variables']['variables'])
        for command in ('RETRACT_SD_RESULT BLOCK=1','RETRACT_SD_RESULT BLOCK=1.5','SET_LIVE_PRESSURE_ADVANCE VALUE=.1'):
            r.cmd(command);self.assertEqual(before,r.p['save_variables']['variables'])
        for command in ('_RETRACT_SD_VALUE LENGTH=.5 N=1.5','_RETRACT_SD_VALUE LENGTH=9 N=1','_RETRACT_SD_VALUE LENGTH=1 N=2','_RETRACT_SD_FINISH'):
            with self.assertRaises(r.g.error):r.cmd(command)
        r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0,'PAUSE')
        with self.assertRaises(r.g.error):r.cmd('_RETRACT_SD_VALUE LENGTH=.5 N=1')
        r.cmd('RETRACT_SD_RESULT BLOCK=1');self.assertEqual(before,r.p['save_variables']['variables']);r.cmd('CANCEL_PRINT\nCANCEL_PRINT')

    def test_mesh_or_restore_failure_cannot_persist_completed_result(self):
        r=self.r;r.run();r.heat()
        def broken(c):raise r.g.error('simulated device failure')
        r.register('BED_MESH_CALIBRATE',broken,extended=True);r.run()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.moves);self.assertFalse(r.f['active'])
        self.assertFalse(r.p['save_variables']['variables']['retract_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()
        r=Rig(self.root);r.start(self.path);r.body();r.register('RESTORE_GCODE_STATE',broken,extended=True);r.run()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.p['save_variables']['variables']['retract_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()

    def test_lcd_uses_new_producer_frozen_result_and_two_click_start(self):
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        self.assertEqual('RETRACT_PRINT_CREATE CONFIRM=1',cfg.get('menu __main __maint __rt __go','gcode').strip())
        self.assertIn('RETRACT_SD_RESULT',cfg.get('menu __main __maint __rt __best','gcode'))
        r=Rig(self.root);r.f.update(ready=True,file=str(self.path.relative_to(self.root)))
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNotNone(r.sd.current_file)
        if r.sd.current_file is not None:r.sd.current_file.close()


class Evidence(unittest.TestCase):
    def test_lossless_historical_inventory_preserves_original_hash_and_contents(self):
        root=ROOT/'docs-notes/verification-26.69';name='6614217-1-complete-original-inventory-proof.json'
        raw=gzip.decompress((root/(name+'.gz')).read_bytes())
        hashes=json.loads((root/'proof-file-hashes.json').read_text())
        self.assertEqual(hashes[name],hashlib.sha256(raw).hexdigest());self.assertIsInstance(json.loads(raw),dict)


if __name__=='__main__':unittest.main()
