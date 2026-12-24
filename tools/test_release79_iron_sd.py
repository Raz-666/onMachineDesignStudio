#!/usr/bin/env python3
"""Iron SD: independent legacy stripe oracle, support and pinned VirtualSD tests.

Heaters, motors and heat transfer simulated. Not physical print acceptance.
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
from shapely.geometry import LineString, box
from shapely.ops import unary_union
import r2_iron_sd as iron
import r2_flow_service as service
import r2_postproc as stable
import r2_postproc_next as next_engine
import test_release43_flow_sd as reference
from test_release78_temp_sd import Rig
from test_release41_flow_plan import machine
from test_calibration_and_pause_guards import CalibrationGuardTests,load_macro,render_gcode

ROOT=Path(__file__).resolve().parents[1]


def request(**explicit):return repr(dict(schema=7,machine=asdict(machine()),explicit=explicit,saved={}))
def artifact(**explicit):
    s,req=iron.parse_request(request(**explicit));raw=iron.build(s,req)
    return s,req,raw,iron.verify(raw)[1]
def moves(body):
    x=y=z=None;n=0;layer=0
    for text in body.splitlines():
        if text.startswith('_IRON_SD_VALUE '):n=int(text.split(' N=')[1].split()[0])
        if text.startswith('_FLOW_SD_LAYER '):layer=int(text.split('N=')[1])
        if not text.startswith('_FLOW_SD_MOVE '):continue
        d={k:float(v)for k,v in re.findall(r'\b([XYZEF])=(-?[0-9.]+)',text)}
        previous=(x,y);x=d.get('X',x);y=d.get('Y',y);z=d.get('Z',z)
        yield dict(x=x,y=y,z=z,e=d.get('E',0),feed=d['F'],xy='X'in d,previous=previous,n=n,layer=layer)


class GeometryAndQueue(unittest.TestCase):
    def test_legacy_stripe_oracle_xy_e_decimal_feed_layout_and_quantized_y(self):
        for case in ({},{'cards':6,'base':2},{'cards':1,'layer':.16,'depth':17.3,'s1':37.333,'f1':12.345}, {'cards':4,'length':61.2}):
            with self.subTest(case=case):
                s,_,_,body=artifact(**case);p=CalibrationGuardTests()._printer()
                params=dict(TEMP=s.hotend,BED=s.bed,CARDS=s.cards,START_LAYER=s.base,LAYER=s.layer,LEN=s.length,WID=s.depth,WIDTH=s.width,PSPEED=s.print_speed,
                            **{k.upper():getattr(s,k)for k in ('f1','f2','f3','f4','f5','f6','s1','s2','s3','s4','s5','s6')})
                old=render_gcode(load_macro('macros/12_maintenance.cfg','gcode_macro IRONING_CAL'),p,params)
                legacy=[];x=y=z=None
                for text in old:
                    if not text.startswith(('G0 ','G1 ')):continue
                    d={k:float(v)for k,v in re.findall(r'\b([XYZEF])(-?[0-9.]+)',text)}
                    previous=(x,y);x=d.get('X',x);y=d.get('Y',y);z=d.get('Z',z)
                    if text.startswith('G1 X')and z==round(s.layers*s.layer,2):legacy.append((tuple(round(v,5)for v in previous),round(x,5),round(y,5),z,d['E'],d['F']))
                actual=[(r['previous'],r['x'],r['y'],r['z'],r['e'],r['feed'])for r in moves(body)if r['n']and r['xy']and r['e']>0]
                self.assertEqual(legacy,actual);self.assertEqual(s.cards*s.stripe_rows,len(actual))
                self.assertLess(max(r[2]for r in actual),10+s.depth/2)
                receipt,_=iron.verify(iron.build(s,iron.parse_request(request(**case))[1]));self.assertFalse(receipt['hardware_acceptance'])
                self.assertIn('NOT full-card',receipt['measuring_pattern'])

    def test_dense_full_bases_layer_major_support_every_stripe_and_contact_brims(self):
        for nozzle in (.3,.4,.6,.8):
            s,req=iron.parse_request(repr(dict(schema=7,machine=asdict(machine(nozzle=nozzle)),explicit=dict(cards=3,base=2),saved={})))
            rows=list(moves(iron.verify(iron.build(s,req))[1]));shapes={1:[],2:[]};tests=[]
            self.assertEqual(sorted(r['layer']for r in rows),[r['layer']for r in rows])
            for r in rows:
                if not r['xy']or r['e']<=0:continue
                bead=LineString([r['previous'],(r['x'],r['y'])]).buffer(s.width/2)
                if r['n']:tests.append(bead)
                else:
                    shapes[r['layer']].append(bead);self.assertEqual(s.print_speed*(30 if r['layer']==1 else 60),r['feed'])
            for layer in (1,2):
                support=unary_union(shapes[layer]);self.assertEqual(3,len(getattr(support,'geoms',[support])))
                for a,b,c,d in s.bounds:self.assertLess(box(a,b,c,d).difference(support).area,1e-7)
                for bead in tests:self.assertLess(bead.difference(support).area,1e-7)
            self.assertAlmostEqual(s.bases[0][0]-2-s.width/2,unary_union(shapes[1]).bounds[0],places=5)

    def test_balanced_retractions_hops_no_prime_debt_and_no_z_reset(self):
        s,_,_,body=artifact(cards=6,base=3,retract=1.37);debt=0;last_z=0
        for r in moves(body):
            if r['e']<0:debt-=r['e']
            elif r['e']>0:
                if r['xy']:
                    self.assertAlmostEqual(0,debt);self.assertGreaterEqual(r['z'],last_z);last_z=r['z']
                debt=max(0,debt-r['e'])
        self.assertAlmostEqual(s.retract,debt);self.assertNotIn('G28',body);self.assertNotIn('TEMPERATURE_WAIT',body)

    def test_invalid_types_ranges_geometry_precision_and_budgets_rejected(self):
        cases=[dict(cards=0),dict(cards=7),dict(cards=1.5),dict(cards=True),dict(base=0),dict(base=31),dict(base=1.5),
               dict(layer=.333),dict(layer=.7),dict(length=61.234),dict(length=0),dict(depth=0),dict(width=2),dict(width=-1),
               dict(f1=0),dict(f6=101),dict(f1=12.3456),dict(s1=301),dict(s1='20'),dict(s1=float('inf')),
               dict(hotend=170),dict(bed=120),dict(min_extrude=220),dict(velocity=15),dict(accel=1234.5),
               dict(flow=301),dict(pa=.3),dict(smooth=0),dict(retract=-1),dict(mcr=1.1)]
        for values in cases:
            with self.subTest(values=values),self.assertRaises(service.FlowPlanError):iron.parse_request(request(**values))
        for m in (machine(x_min=9),machine(x_max=100),machine(y_max=20),machine(z_max=2)):
            with self.assertRaises(service.FlowPlanError):iron.parse_request(repr(dict(schema=7,machine=asdict(m),explicit={},saved={})))
        with self.assertRaises(service.FlowPlanError):iron.parse_request(request(cards=6,base=30,depth=60))
        with self.assertRaises(service.FlowPlanError):iron.parse_request(repr(dict(schema=7,machine=asdict(machine()),explicit=dict(s1=20),saved=dict(iron_cal_s1='bad'))))
        self.assertFalse(iron.is_request('x'*8193));self.assertFalse(iron.is_request(request().replace("'schema': 7","'schema': True")))

    def test_explicit_saved_hardware_and_legacy_default_provenance(self):
        s,_=iron.parse_request(repr(dict(schema=7,machine=asdict(machine(nozzle=.3,max_velocity=200)),explicit=dict(f1=13),saved=dict(iron_cal_f1=11,iron_cal_cards=4))))
        self.assertEqual((13,4,.345,200,.2),(s.f1,s.cards,s.width,s.velocity,s.layer))
        self.assertEqual(['explicit','saved','hardware','legacy-default'],[json.loads(s.provenance_json)[k]for k in ('f1','cards','velocity','layer')])

    def test_atomic_versions_cancel_symlinks_seals_and_both_engines_preserve_bytes(self):
        s,req,raw,_=artifact()
        with tempfile.TemporaryDirectory()as d:
            with ThreadPoolExecutor(max_workers=3)as pool:paths=list(pool.map(lambda _:iron.publish(d,s,req)[0],range(3)))
            self.assertEqual(3,len(set(paths)));before={p:p.read_bytes()for p in paths}
            def stop():raise InterruptedError('cancelled')
            with self.assertRaises(InterruptedError):iron.publish(d,s,req,stop)
            with patch.object(service.os,'link',side_effect=OSError('link failed')):
                with self.assertRaises(OSError):iron.publish(d,s,req)
            self.assertEqual(before,{p:p.read_bytes()for p in paths});self.assertFalse(list(Path(d).rglob('*.tmp')))
            for p in paths:
                for engine in (stable,next_engine):
                    self.assertTrue(engine.process(str(p),retract_rewrite=True,verify_tagged=True)['skipped'])
                    self.assertEqual('foreign',engine._meta_finalize(str(p),force=True));self.assertEqual(raw,p.read_bytes())
        with tempfile.TemporaryDirectory()as d:
            (Path(d)/'Iron').symlink_to(Path(d)/'outside')
            with self.assertRaises(service.FlowPlanError):iron.publish(d,s,req)
        for bad in (raw.replace(b'F=300',b'F=301',1),raw.replace(b'"brim_mm":2',b'"brim_mm":3',1),raw.replace(b'"moves":724',b'"moves":725',1)):
            with self.assertRaises(service.FlowPlanError):iron.verify(bad)

    def test_fifo_double_confirmation_frozen_snapshot_no_start_and_no_replay(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True;sv=r.p['save_variables']['variables']
            r.cmd('IRON_PRINT_CREATE CONFIRM=1 CARDS=2');self.assertNotIn('flow_plan_request',sv)
            r.cmd('IRON_PRINT_CREATE CONFIRM=1 CARDS=3');self.assertNotIn('flow_plan_request',sv)
            r.cmd('IRON_PRINT_CREATE CONFIRM=1 CARDS=3');self.assertEqual(7,sv['flow_plan_request']['schema'])
            values={k:str(v)for k,v in sv.items()};jobs=[];push=[]
            service.poll(dict(started=True,nonce=None),values,d,lambda *a,**kw:jobs.append((a,kw))or True,push.append)
            self.assertEqual('IronSD',jobs[0][0][0]);self.assertEqual(dict(ram_min=60),jobs[0][1])
            sv['iron_cal_cards']=6;paths=jobs[0][0][2]();receipt,_=iron.verify(Path(paths[0]).read_bytes());self.assertEqual(3,receipt['parameters']['cards'])
            self.assertEqual(170,receipt['parameters']['min_extrude']);self.assertFalse(r.moves);self.assertIsNone(r.sd.current_file)
            self.assertNotIn('SDCARD_PRINT_FILE','\n'.join(push));service.poll({},values,d,lambda *a,**kw:self.fail('restart replay'),push.append)

    def test_producer_motion_overrides_frozen_and_unknowns_rejected(self):
        with tempfile.TemporaryDirectory()as d:
            r=Rig(d);r.p['gcode_macro _FLOW_PLAN_UI']['service_ready']=True;sv=r.p['save_variables']['variables']
            for cmd in ('IRON_PRINT_CREATE UNKNOWN=1','IRON_PRINT_CREATE F1=nan','IRON_PRINT_CREATE CARDS=oops'):
                r.cmd(cmd);self.assertNotIn('flow_plan_request',sv)
            sv.update(ov_velocity_on=True,ov_velocity=180,ov_flow_on=True,ov_flow=107,ov_square_corner_on=True,ov_square_corner=7,ov_min_cruise_on=True,ov_min_cruise=.2,ov_retract_len_on=True,ov_retract_len=1.2,ov_retract_speed_on=True,ov_retract_speed=28)
            r.cmd('IRON_PRINT_CREATE');s,_=iron.parse_request(repr(sv['flow_plan_request']))
            self.assertEqual((180,107,7,.2,.077,.06,1.2,28),(s.velocity,s.flow,s.scv,s.mcr,s.pa,s.smooth,s.retract,s.retract_speed))


class ActualStream(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.spec,req,_,_=artifact(cards=2,base=2,depth=2,length=12,flow=107,scv=7,mcr=.2,pa=.033,smooth=.05)
        self.path,_=iron.publish(self.root,self.spec,req);self.r=Rig(self.root)
        self.r.p['save_variables']['variables']['material']='PLA'
        self.r.p['configfile']['settings']['extruder']['rotation_distance']=33.5
        self.r.start(self.path)
    def tearDown(self):
        if self.r.sd.current_file is not None:self.r.sd.current_file.close()
        self.tmp.cleanup()

    def test_success_completed_snapshot_report_only_and_cleanup(self):
        r=self.r;r.body();r.finish();self.assertEqual('complete',r.stats.state)
        self.assertEqual((False,2,3),(r.f['active'],r.f['test_line'],r.stats.current_layer))
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertAlmostEqual(.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(.06,r.p['extruder']['smooth_time'])
        self.assertEqual(5,r.p['toolhead']['square_corner_velocity']);self.assertEqual(.37,r.p['toolhead']['minimum_cruise_ratio'])
        sv=r.p['save_variables']['variables'];sv.update(iron_cal_f2=99,iron_cal_s2=170);before=deepcopy(sv)
        self.assertEqual([15,30],sv['iron_sd_result']['values'][1]);r.cmd('IRON_SD_RESULT CARD=2');self.assertEqual(before,sv)
        self.assertTrue(any(n=='RESPOND' and 'flow 15.0% of full line, speed 30.0mm/s' in d.get('MSG','') for n,d in r.events))

    def test_pause_measurement_z_fan_resume_then_cancel_no_tail_or_success(self):
        r=self.r;r.body()
        r.interrupt(lambda n,d:n=='G1'and 'X'in d and float(d.get('E',0))>0 and r.f['test_line']==1,'PAUSE')
        self.assertEqual('paused',r.stats.state);self.assertEqual(.2,r.p['toolhead']['minimum_cruise_ratio'])
        self.assertAlmostEqual(1.07,r.p['gcode_move']['extrude_factor']);self.assertAlmostEqual(.033,r.p['extruder']['pressure_advance'])
        r.cmd('FLOW_SD_Z DZ=.025\nFLOW_SD_FAN PCT=75\nRESUME')
        self.assertAlmostEqual(.025,r.p['gcode_move']['homing_origin']['z'])
        r.interrupt(lambda n,d:n=='G1'and 'X'in d and float(d.get('E',0))>0 and r.f['test_line']==2,'CANCEL_PRINT\nCANCEL_PRINT')
        count=len(r.moves)
        if r.sd.current_file is not None:r.run()
        self.assertEqual(count,len(r.moves));self.assertEqual('cancelled',r.stats.state);self.assertFalse(r.f['active'])
        self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 E=1 F=300')

    def test_cancel_bed_hotend_brim_base_and_measurement_no_result(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for stage in ('bed','hotend','brim','base','stripe'):
            with self.subTest(stage=stage):
                r=Rig(self.root);r.start(self.path)
                if stage=='bed':r.run()
                elif stage=='hotend':r.run();r.heat();r.run()
                else:
                    r.body()
                    def reached(n,d):
                        return n=='G1'and float(d.get('E',0))>0 and (r.f['test_line']==1 if stage=='stripe'else stage=='brim'or r.stats.current_layer==2)
                    r.interrupt(reached,'PAUSE')
                r.cmd('CANCEL_PRINT\nCANCEL_PRINT');self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target'])
                self.assertEqual(0,r.p['heater_bed']['target']);self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])
                count=len(r.moves)
                if r.sd.current_file is not None:r.run()
                self.assertEqual(count,len(r.moves))
                if r.sd.current_file is not None:r.sd.current_file.close()

    def test_reheat_gate_user_pause_and_timeout(self):
        r=self.r;r.run();r.cmd('PAUSE');r.heat();self.assertTrue(r.f['user_pause']);self.assertEqual('paused',r.stats.state)
        r.cmd('RESUME');r.heat();r.run();self.assertTrue(r.f['auto_wait']);r.f['heat_ticks']=900
        r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode');self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target'])
        self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])

    def test_helpers_hardware_floor_hook_and_bad_snapshot_fail_before_heat(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for kind in ('helper','nozzle','hook','min_temp','snapshot'):
            r=Rig(self.root);path=self.path
            if kind=='snapshot':
                path=self.path.with_name('bad.gcode');path.write_text(self.path.read_text().replace('F1=10','F1=101',1))
            r.start(path)
            if kind=='helper':del r.g.gcode_handlers['_IRON_SD_BEGIN']
            elif kind=='nozzle':r.p['configfile']['settings']['extruder']['nozzle_diameter']=.6
            elif kind=='hook':r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
            elif kind=='min_temp':r.p['configfile']['settings']['extruder']['min_extrude_temp']=190
            r.run();self.assertEqual('error',r.stats.state);self.assertFalse(r.moves);self.assertEqual(0,r.p['extruder']['target'])
            if r.sd.current_file is not None:r.sd.current_file.close()

    def test_frozen_temp_and_pa_controls_and_s0_cancel(self):
        r=self.r;r.body();r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0,'PAUSE');before=deepcopy(r.p['save_variables']['variables'])
        for cmd in ('SET_LIVE_HOTEND_TEMP T=240','SET_LIVE_BED_TEMP T=75','M104 S240','M109 S240','M140 S75','M190 S75','SET_LIVE_PRESSURE_ADVANCE VALUE=.1','IRON_SD_RESULT CARD=1'):
            r.cmd(cmd);self.assertEqual(before,r.p['save_variables']['variables']);self.assertEqual(200,r.p['extruder']['target'])
        r.cmd('M104 S0');self.assertFalse(r.f['active']);self.assertEqual(0,r.p['extruder']['target'])

    def test_changed_temperature_rejects_positive_extrusion_and_errors_stream(self):
        r=self.r;r.body();count=len(r.moves);r.p['extruder']['temperature']=190
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=100 Y=100 E=1 F=300')
        self.assertEqual(count,len(r.moves));r.run();self.assertEqual('error',r.stats.state);self.assertFalse(r.f['active'])
        self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])

    def test_order_fraction_wrong_pair_premature_finish_and_active_result_guarded(self):
        r=self.r;r.body();before=deepcopy(r.p['save_variables']['variables'])
        for cmd in ('_IRON_SD_VALUE FLOW=10 SPEED=20 N=1.5','_IRON_SD_VALUE FLOW=11 SPEED=20 N=1','_IRON_SD_VALUE FLOW=15 SPEED=30 N=2','_IRON_SD_FINISH'):
            with self.assertRaises(r.g.error):r.cmd(cmd)
        r.cmd('IRON_SD_RESULT CARD=1');self.assertEqual(before,r.p['save_variables']['variables']);r.interrupt(lambda n,d:n=='G1'and float(d.get('E',0))>0,'CANCEL_PRINT\nCANCEL_PRINT')

    def test_mesh_or_restore_failure_does_not_publish_success(self):
        r=self.r;r.run();r.heat()
        def broken(c):raise r.g.error('simulated device failure')
        r.register('BED_MESH_CALIBRATE',broken,extended=True);r.run();self.assertEqual('error',r.stats.state)
        self.assertFalse(r.moves);self.assertFalse(r.f['active']);self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()
        r=Rig(self.root);r.start(self.path);r.body();r.register('RESTORE_GCODE_STATE',broken,extended=True);r.finish()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])
        if r.sd.current_file is not None:r.sd.current_file.close()

    def test_nested_layer_status_mutations_fail_value_and_finish(self):
        self.r.sd.current_file.close();self.r.sd.current_file=None
        for macro in ('_IRON_SD_VALUE','_IRON_SD_FINISH'):
            r=Rig(self.root);r.cfg.set('gcode_macro '+macro,'gcode',r.cfg.get('gcode_macro '+macro,'gcode').replace('print_stats.info.current_layer','print_stats.current_layer'))
            r.start(self.path);r.body();r.finish();self.assertEqual('error',r.stats.state)
            self.assertFalse(r.p['save_variables']['variables']['iron_sd_result'])
            if r.sd.current_file is not None:r.sd.current_file.close()

    def test_prebegin_watcher_and_lcd_separate_two_click_start(self):
        r=self.r;r.stats.state='printing';r.sync();body=r.cfg.get('delayed_gcode _STATE_WATCHER','gcode')
        body='\n'.join(t.split('#',1)[0]for t in body.splitlines());output=reference.ENV.from_string(body).render(printer=deepcopy(r.p))
        for token in ('_LEGACY_DIALOG','_LEGACY_PREP','SET_HEATER_TEMPERATURE','VARIABLE=mode'):self.assertNotIn(token,output)
        self.assertIn('_LEGACY_DIALOG',reference.ENV.from_string(body.replace(",'Iron/Iron-V'",'')).render(printer=deepcopy(r.p)))
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        self.assertEqual('IRON_PRINT_CREATE CONFIRM=1',cfg.get('menu __main __maint __iron __go','gcode').strip())
        self.assertIn('IRON_SD_RESULT',cfg.get('menu __main __maint __iron __best','gcode'))
        r=Rig(self.root);r.f.update(ready=True,file=str(self.path.relative_to(self.root)))
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNotNone(r.sd.current_file)
        if r.sd.current_file is not None:r.sd.current_file.close()


if __name__=='__main__':unittest.main()
