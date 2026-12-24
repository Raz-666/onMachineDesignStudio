#!/usr/bin/env python3
"""Offline integration with pinned *actual* Klipper dispatch/VirtualSD/PauseResume.

Only printer devices, configuration/status plumbing, clock/timer scheduling and
motion completion are doubles. Actual upstream file read/line dispatch/pause/
cancel state machines and actual shipped macro bodies run. Not a physical
motion/adhesion certification and not an installed-firmware version assertion.
"""
import ast
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import configparser
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import jinja2
import r2_flow_sd as flow
import r2_flow_service as service
import r2_postproc as pp
import test_override_flow_regressions as overrides
from test_release41_flow_plan import machine, legacy
from r2_flow_plan import freeze, plan
from test_release42_flow_queue import printer as producer_printer, macro as producer_macro

ROOT=Path(__file__).resolve().parents[1]
ENV=jinja2.Environment(variable_start_string='{',variable_end_string='}')


def load(name):
    path=ROOT/'analyse/klipper-referenz'/(name+'.py')
    hashes={'print_stats':'dee95b70bf02b671368a3b2a6b068582b45dcdab9c071f931e34e7854d1a33e1',
            'virtual_sdcard':'df21babd834915f06063d3bb6d27ee8d0cfe8dfc15b861409c151ebe7a7626d1',
            'pause_resume':'366d623aadbf50575e8a4659683cf4fcecce833f414a75c54ad279facc8e1998',
            'gcode':overrides.REF_HASH}
    assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[name], 'reference hash mismatch'
    spec=importlib.util.spec_from_file_location('flow_reference_'+name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def raw_request(**kw):
    return repr(dict(schema=2,machine=asdict(machine()),explicit=dict(height=2,**kw),saved={}))


def obj(value):
    if isinstance(value,dict):return overrides.Obj({k:obj(v) for k,v in value.items()})
    return value


class Stats:
    def __init__(self):self.state='standby';self.filename='';self.current_layer=0;self.total_layer=0;self.total_duration=0
    def set_current_file(self,name):self.filename=name
    def reset(self):self.state='standby';self.filename=''
    def note_start(self):self.state='printing'
    def note_pause(self):self.state='paused'
    def note_cancel(self):self.state='cancelled'
    def note_complete(self):self.state='complete'
    def note_error(self,message):self.state='error';self.message=message
    def get_status(self,eventtime):
        # Match the pinned real PrintStats.get_status API, not our test-only
        # counter attributes. Layer information is nested, NEVER top-level.
        return dict(filename=self.filename,total_duration=self.total_duration,
                    print_duration=0.,filament_used=0.,state=self.state,
                    message=getattr(self,'message',''),
                    info=dict(total_layer=self.total_layer,current_layer=self.current_layer))


class Mutex:
    def __init__(self):self.lock=threading.RLock();self.waiting=threading.Event();self.worker=None;self.depth=0
    def __enter__(self):
        if threading.get_ident()!=self.worker:self.waiting.set()
        self.lock.acquire();self.depth+=1
        return self
    def __exit__(self,*exc):
        self.depth-=1;self.lock.release()
        if threading.get_ident()!=self.worker:self.waiting.clear()
    def test(self):return self.waiting.is_set()


class Reactor:
    NOW=0.;NEVER=1e30
    def register_timer(self,*args):return object()
    def unregister_timer(self,*args):pass
    def monotonic(self):return time.monotonic()
    def pause(self,*args):time.sleep(0.0001)


class Rig:
    """Real SD worker thread plus external command thread and actual parser.

    Device waits may signal the test, then wait for the external request to
    queue on the real run_script mutex. VirtualSD itself yields to that mutex
    before dispatching the next file line. No pause/cancel logic is reimplemented.
    """
    def __init__(self,root):
        self.root=Path(root);self.events=[];self.moves=[];self.timers={};self.states={}
        self.trip=None;self.reached=threading.Event();self.release=threading.Event();self.thread=None
        self.cfg=configparser.RawConfigParser(interpolation=None,strict=False)
        self.cfg.read(sorted((ROOT/'macros').glob('*.cfg')))
        self.p=obj(producer_printer())
        for sec in self.cfg.sections():
            if sec.startswith('gcode_macro '):
                defaults={}
                for k,v in self.cfg.items(sec):
                    if k.startswith('variable_'):
                        try:defaults[k[9:]]=ast.literal_eval(v.split('#')[0].strip())
                        except (ValueError,SyntaxError):pass
                self.p[sec]=obj(defaults)
        self.p['gcode_macro _R2_CONFIG']=obj(dict(bed_min_x=0,bed_max_x=235,bed_min_y=0,bed_max_y=235,bed_max_z=250))
        self.p['toolhead'].update(axis_minimum=obj(dict(x=0,y=0,z=0)),max_accel=5000,max_velocity=300,square_corner_velocity=5,minimum_cruise_ratio=.5,homed_axes='xyz')
        self.p['configfile']['settings']['extruder']['min_extrude_temp']=170
        self.p['configfile']['settings']['virtual_sdcard']=obj(dict(on_error_gcode='TURN_OFF_HEATERS\n_FLOW_SD_ERROR'))
        self.p['configfile']['settings']['bed_mesh']=obj({})
        self.p['extruder']=obj(dict(target=0,temperature=20,can_extrude=False,pressure_advance=0.077,smooth_time=0.06))
        self.p['heater_bed']=obj(dict(target=0,temperature=20))
        self.p['bed_mesh']=obj(dict(mesh_matrix=[],profile_name=''))
        self.p['gcode_move']=obj(dict(homing_origin=obj(dict(x=0,y=0,z=0.1)),speed_factor=0.85,extrude_factor=1.1,gcode_position=obj(dict(x=0,y=0,z=10,e=0))))
        self.p['fan']=obj(dict(speed=0))
        self.p['idle_timeout']=obj(dict(idle_timeout=3600,state='Idle'))
        self.stats=Stats();self.p['print_stats']=self.stats
        self.mutex=Mutex();self.reactor=Reactor()
        ref=load('gcode');rig=self
        class Dispatch(ref.GCodeDispatch):
            def __init__(self):
                self.gcode_handlers={};self.mutex=rig.mutex;self.events=rig.events
                self.printer=SimpleNamespace(send_event=lambda *a:None,invoke_shutdown=lambda *a:None)
            def respond_info(self,*a,**k):pass
            def respond_raw(self,*a,**k):pass
            def _respond_error(self,message):pass # original dispatcher re-raises CommandError to VirtualSD
            def cmd_default(self,gcmd):
                # Screen messages beginning with punctuation can be parsed as
                # e.g. 'M117 [!]'; record/display them in this UI-only double.
                # This is not proof that every installed firmware accepts them.
                if gcmd.get_command().startswith('M117 '):
                    rig.events.append(('M117', {'raw':gcmd.get_commandline()}))
                    return
                if gcmd.get_command():raise self.error('Unmodelled command '+gcmd.get_command())
        self.g=Dispatch()
        vs=load('virtual_sdcard');self.sd=vs.VirtualSD.__new__(vs.VirtualSD)
        self.sd.sdcard_dirname=str(self.root);self.sd.current_file=None
        self.sd.file_position=self.sd.file_size=self.sd.next_file_position=0
        self.sd.must_pause_work=self.sd.cmd_from_sd=False;self.sd.work_timer=None
        self.sd.print_stats=self.stats;self.sd.reactor=self.reactor;self.sd.gcode=self.g
        self.sd.printer=SimpleNamespace(send_event=lambda *a:None)
        self.sd.executor=SimpleNamespace(submit=lambda fn,*a,**k:fn(*a,**k),wrap_obj=lambda x:x)
        self.sd.on_error_gcode=SimpleNamespace(render=lambda:ENV.from_string(self.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']).render(printer=self.p))
        pr=load('pause_resume');self.pause=pr.PauseResume.__new__(pr.PauseResume)
        self.pause.gcode=self.g;self.pause.v_sd=self.sd
        self.pause.is_paused=self.pause.sd_paused=self.pause.pause_command_sent=False
        self.pause.recover_velocity=50
        self.p['virtual_sdcard']=SimpleNamespace() # refreshed before EACH real template render
        for sec in self.cfg.sections():
            if sec.startswith('gcode_macro '):
                name=sec.split(' ',1)[1]
                self.register(name,lambda c,n=name:self.render(n,c),extended=not self.g.is_traditional_gcode(name))
        native={'BASE_SDCARD_PRINT_FILE':self.sd.cmd_SDCARD_PRINT_FILE,'M9924':self.sd.cmd_M24,
                'M25':self.sd.cmd_M25,'PAUSE_BASE':self.pause.cmd_PAUSE,'CANCEL_PRINT_BASE':self.pause.cmd_CANCEL_PRINT,
                'CLEAR_PAUSE':self.pause.cmd_CLEAR_PAUSE,'SDCARD_RESET_FILE':self.sd.cmd_SDCARD_RESET_FILE}
        for name,handler in native.items():self.register(name,handler,extended=not self.g.is_traditional_gcode(name))
        for name in ('SET_GCODE_VARIABLE','SAVE_VARIABLE','SET_HEATER_TEMPERATURE','TURN_OFF_HEATERS',
                     'SET_GCODE_OFFSET','SET_PRINT_STATS_INFO','UPDATE_DELAYED_GCODE','SAVE_GCODE_STATE',
                     'RESTORE_GCODE_STATE','SET_PRESSURE_ADVANCE_BASE','SET_VELOCITY_LIMIT','SET_IDLE_TIMEOUT','RESPOND'):
            self.register(name,lambda c,n=name:self.device(n,c),extended=True)
        # Klipper's renamed native command; keep the ordinary command double
        # for unrelated tests, which may explicitly install the R2 wrapper.
        self.register('BASE_SET_VELOCITY_LIMIT', lambda c:self.device('SET_VELOCITY_LIMIT',c), extended=True)
        for name in ('G1','G90','M83','G92','M400','M99220','M99221','M99204','M99106','M99110'):
            self.register(name,lambda c,n=name:self.device(n,c))
        self.register('M117',lambda c:None)
        self.register('_UI_SOUND',lambda c:None,extended=True)
        for name in ('BED_MESH_CLEAR','BED_MESH_CALIBRATE'):
            self.register(name,lambda c,n=name:self.device(n,c),extended=True)
    @property
    def f(self):return self.p['gcode_macro _FLOW_SD']
    def register(self,name,fn,extended=False):
        self.g.gcode_handlers[name]=(lambda c:fn(self.g._get_extended_params(c))) if extended else fn
    def sync(self):
        self.p['virtual_sdcard']=obj(self.sd.get_status(0))
        self.p['pause_resume']=obj(self.pause.get_status(0))
        self.p['print_stats']=obj(self.stats.get_status(0))
    def render(self,name,gcmd=None,kind='gcode_macro'):
        self.sync();body=self.cfg.get(kind+' '+name,'gcode')
        cleaned='\n'.join(x.split('#',1)[0].split(';',1)[0] for x in body.splitlines())
        def fail(message):raise self.g.error(message)
        # Klipper snapshots status on template evaluation, before executing output.
        output=ENV.from_string(cleaned).render(printer=deepcopy(self.p),params=(gcmd.get_command_parameters() if gcmd else {}),
                      rawparams=gcmd.get_raw_command_parameters() if gcmd else '',action_raise_error=fail)
        self.g.run_script_from_command(output)
    def device(self,name,c):
        d=c.get_command_parameters();self.events.append((name,dict(d)))
        if name=='SET_GCODE_VARIABLE':self.p['gcode_macro '+d['MACRO']][d['VARIABLE']]=obj(ast.literal_eval(d['VALUE']))
        elif name=='SAVE_VARIABLE':self.p['save_variables']['variables'][d['VARIABLE']]=ast.literal_eval(d['VALUE'])
        elif name=='SET_HEATER_TEMPERATURE':self.p[d['HEATER']]['target']=float(d['TARGET'])
        elif name=='TURN_OFF_HEATERS':
            self.p['extruder']['target']=0;self.p['heater_bed']['target']=0
        elif name=='M99106':self.p['fan']['speed']=float(d['S'])/255
        elif name=='M99220':self.p['gcode_move']['speed_factor']=float(d['S'])/100
        elif name=='M99221':self.p['gcode_move']['extrude_factor']=float(d['S'])/100
        elif name=='M99204':self.p['toolhead']['max_accel']=float(d['S'])
        elif name=='SET_PRESSURE_ADVANCE_BASE':
            if 'ADVANCE' in d:self.p['extruder']['pressure_advance']=float(d['ADVANCE'])
            if 'SMOOTH_TIME' in d:self.p['extruder']['smooth_time']=float(d['SMOOTH_TIME'])
        elif name=='SET_VELOCITY_LIMIT':
            for a,b in [('ACCEL','max_accel'),('VELOCITY','max_velocity'),('SQUARE_CORNER_VELOCITY','square_corner_velocity'),('MINIMUM_CRUISE_RATIO','minimum_cruise_ratio')]:
                if a in d:self.p['toolhead'][b]=float(d[a])
        elif name=='SAVE_GCODE_STATE':self.states[d['NAME']]=deepcopy(self.p['gcode_move'])
        elif name=='RESTORE_GCODE_STATE':self.p['gcode_move']=deepcopy(self.states[d['NAME']])
        elif name=='SET_GCODE_OFFSET':
            pos=self.p['gcode_move']['homing_origin']
            for axis in 'XYZ':
                if axis in d:pos[axis.lower()]=float(d[axis])
                if axis+'_ADJUST' in d:pos[axis.lower()]+=float(d[axis+'_ADJUST'])
        elif name=='SET_PRINT_STATS_INFO':
            if 'TOTAL_LAYER' in d:self.stats.total_layer=int(d['TOTAL_LAYER'])
            if 'CURRENT_LAYER' in d:self.stats.current_layer=int(d['CURRENT_LAYER'])
        elif name=='UPDATE_DELAYED_GCODE':self.timers[d['ID']]=float(d['DURATION'])
        elif name=='BED_MESH_CLEAR':self.p['bed_mesh']['mesh_matrix']=[]
        elif name=='BED_MESH_CALIBRATE':self.p['bed_mesh']['mesh_matrix']=[[0.,0.],[0.,0.]]
        elif name=='G1':
            self.moves.append(dict(d,z_offset=self.p['gcode_move']['homing_origin']['z'],fan=self.p['fan']['speed']))
            for axis in 'XYZE':
                if axis in d:self.p['gcode_move']['gcode_position'][axis.lower()]=float(d[axis])
        # Device completion is the ONLY test scheduling boundary injected here.
        if self.trip and self.trip(name,d):
            self.trip=None;self.reached.set()
            if not self.release.wait(30):raise AssertionError('test device release timed out')
    def cmd(self,text):self.g.run_script(text)
    def start(self,path):self.cmd('BASE_SDCARD_PRINT_FILE FILENAME="'+str(path.relative_to(self.root))+'"')
    def work(self):
        def run():
            self.mutex.worker=threading.get_ident()
            self.sd.work_handler(0)
        self.thread=threading.Thread(target=run);self.thread.start()
    def join(self):
        # Bounded test scheduling budget, NOT a hardware stop-time promise.
        # Faithful status snapshots + concurrent PDF/CI load can exceed 5s;
        # never abandon a live reader and let it race the next fixture.
        self.thread.join(30)
        if self.thread.is_alive():raise AssertionError('SD worker did not stop within 30 seconds')
    def run(self):self.work();self.join()
    def heat(self):
        self.p['heater_bed']['temperature']=self.f['bed'];self.p['extruder']['temperature']=self.f['hot'];self.p['extruder']['can_extrude']=True
        self.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
    def body(self):
        self.run();assert self.f['heat_stage']=='bed';self.heat()
        self.run();assert self.f['heat_stage']=='hotend';self.heat()
    def interrupt(self,predicate,commands):
        # Same bounded 30s scheduling budget as join: full template snapshots
        # can exceed 5s before the requested device under concurrent CI load.
        # This is not a firmware/MCU stop-time guarantee.
        self.trip=predicate;self.reached.clear();self.release.clear();self.work()
        if not self.reached.wait(30):raise AssertionError('test never reached device')
        errors=[]
        def external():
            try:self.cmd(commands)
            except BaseException as e:errors.append(e)
        t=threading.Thread(target=external);t.start()
        if not self.mutex.waiting.wait(30):raise AssertionError('no pending external request')
        self.release.set();t.join(30);self.join()
        if t.is_alive():raise AssertionError('external command blocked')
        if errors:raise errors[0]


class FileTests(unittest.TestCase):
    def test_executable_file_manifest_and_geometry_match_legacy_oracle(self):
        for size,flowvalue in ((10,50),(30,100),(60,180)):
            spec,request=flow.parse_print_request(raw_request(size=size,flow=flowvalue))
            raw=flow.build(spec,request);receipt,body=flow.verify(raw)
            self.assertFalse(receipt['hardware_acceptance']);self.assertEqual(2,receipt['request']['schema'])
            moves=[];z=None
            for line in body.splitlines():
                if not line.startswith('_FLOW_SD_MOVE '):continue
                d=dict(re.findall(r'([XYZEF])=?(-?[0-9.]+)',line))
                if 'Z' in d:z=float(d['Z'])
                if float(d.get('E',0))>0:moves.append(tuple(float(d[a]) for a in ('X','Y','E','F'))+(z,))
            first=[move for move in moves if move[4]==round(spec.layer,2)]
            self.assertTrue(first);self.assertTrue(all(move[3]<=spec.speed*30 for move in first))
            outer=[move for move in first[:-4]]
            self.assertAlmostEqual(spec.size+4,max(m[0] for m in outer)-min(m[0] for m in outer))
            offsets=sorted(set(round(abs(m[0]-spec.center_x)-spec.size/2,5) for m in outer))
            self.assertAlmostEqual(2,offsets[-1]);self.assertLessEqual(offsets[0],spec.width)
            self.assertTrue(all(b-a<=spec.width+1e-5 for a,b in zip(offsets,offsets[1:])))
            wall=moves[-spec.layers*4:]
            old=[tuple(map(float,v)) for v in re.findall(r'G1 X([\d.]+) Y([\d.]+) E([\d.]+) F([\d.]+)',legacy(spec))]
            self.assertEqual(len(old),len(wall))
            for n,(a,b) in enumerate(zip(old,wall)):
                self.assertEqual(a[:3],b[:3]);self.assertEqual(a[3]*(0.5 if n<4 else 1),b[3])
            self.assertEqual(0.5,receipt['first_layer_speed_factor'])
            with self.assertRaises(service.FlowPlanError):flow.verify(raw.replace(b'G1',b'G0',1)) if b'G1' in raw else flow.verify(raw.replace(b'F=300',b'F=301',1))
    def test_atomic_versions_concurrency_cancel_symlink_and_engine_rewrite_protection(self):
        spec,request=flow.parse_print_request(raw_request())
        with tempfile.TemporaryDirectory() as d:
            with ThreadPoolExecutor(max_workers=4) as pool:paths=list(pool.map(lambda _:flow.publish(d,spec,request)[0],range(4)))
            self.assertEqual(4,len(set(paths)))
            before={p:p.read_bytes() for p in paths}
            for p in paths:
                self.assertTrue(pp.process(str(p),retract_rewrite=True,verify_tagged=True)['skipped'])
                self.assertEqual('foreign',pp._meta_finalize(str(p),force=True));self.assertEqual(before[p],p.read_bytes())
            class _JobCancelled(Exception):pass
            def cancel():raise _JobCancelled()
            with self.assertRaises(_JobCancelled):flow.publish(d,spec,request,cancel)
            self.assertEqual(4,len(list(Path(d).rglob('*.gcode'))));self.assertFalse(list(Path(d).rglob('*.tmp')))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'target').mkdir();(p/'Flow').symlink_to(p/'target',target_is_directory=True)
            with self.assertRaises(service.FlowPlanError):flow.publish(d,spec,request)
    def test_lcd_and_embedded_web_export_show_actual_nonzero_z_coordinate(self):
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        expression=cfg.get('menu __main __flowprint __zval','name')
        status={'gcode_move':{'homing_origin':[0,0,0.125,0]}}
        self.assertEqual('Z 0.125mm',ENV.from_string(expression).render(printer=status))
        html=(ROOT/'web/index.html').read_text()
        embedded=json.loads(re.search(r'^const EMBEDDED_MENU_JSON = (.*);$',html,re.M)[1])
        self.assertEqual(json.loads((ROOT/'web/menu_structure.json').read_text()),embedded)
        start=html.index('// ==== R201 live evaluator');end=html.index('// ==== end R201 live evaluator ====')
        js=html[start:end]+'\nif(evalName('+json.dumps(expression)+','+json.dumps(status)+')!=="Z 0.125mm")throw new Error("wrong Z");'
        result=subprocess.run(['node','-'],input=js,text=True,capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_missing_new_firmware_helpers_cannot_dispatch_raw_motion_or_heat(self):
        spec,request=flow.parse_print_request(raw_request())
        _,body=flow.verify(flow.build(spec,request))
        # Klipper may only WARN for unknown macros. Removing every new helper
        # must therefore leave NO native homing/probing/heating/test move in
        # the file (rather than relying on unknown-command being fatal).
        remaining=[line for line in body.splitlines() if not line.startswith(('_FLOW_SD_',';'))]
        forbidden=('G0 ','G1 ','G28','BED_MESH_','M104','M109','M140','M190','SET_HEATER_TEMPERATURE')
        self.assertFalse([line for line in remaining if line.startswith(forbidden)])

    def test_lcd_controls_have_visible_top_level_parent_during_entire_flow(self):
        cfg=configparser.RawConfigParser(interpolation=None);cfg.read(ROOT/'menus/lcd_menues.cfg')
        for mode in ('printing','paused','homing','starting'):
            status={'gcode_macro _STATE':{'mode':mode},'gcode_macro _FLOW_SD':{'active':True}}
            self.assertEqual('True',ENV.from_string(cfg.get('menu __main __flowprint','enable')).render(printer=status))
            self.assertEqual('False',ENV.from_string(cfg.get('menu __main __maint','enable')).render(printer=status))
        for action in ('zplus','zminus','fan','pause','resume','cancel'):
            self.assertIn('menu __main __flowprint __'+action,cfg.sections())

    def test_all_precommit_cancel_points_and_hardlink_failure_preserve_old_files(self):
        spec,request=flow.parse_print_request(raw_request())
        class _JobCancelled(Exception):pass
        with tempfile.TemporaryDirectory() as d:
            count=[0]
            path,_=flow.publish(d,spec,request,lambda:count.__setitem__(0,count[0]+1));old=path.read_bytes()
            for position in range(1,count[0]+1):
                n=[0]
                def tick():
                    n[0]+=1
                    if n[0]==position:raise _JobCancelled()
                with self.assertRaises(_JobCancelled):flow.publish(d,spec,request,tick)
                self.assertEqual([path],list(Path(d).rglob('*.gcode')));self.assertEqual(old,path.read_bytes())
                self.assertFalse(list(Path(d).rglob('*.tmp')))
            with patch.object(service.os,'link',side_effect=OSError('no hardlinks')):
                with self.assertRaises(OSError):flow.publish(d,spec,request)
            self.assertEqual(old,path.read_bytes());self.assertFalse(list(Path(d).rglob('*.tmp')))

    def test_actual_producer_parser_and_fifo_to_file_no_autostart_or_replay(self):
        overrides.ParserDispatchTests.setUpClass();p=producer_printer()
        sv=overrides.Obj();dispatch=overrides.ParserDispatchTests().dispatcher(sv)
        dispatch.execute(producer_macro(p,dict(OUTPUT='PRINT',SIZE='20',HEIGHT='2')))
        self.assertEqual(2,sv['flow_plan_request']['schema'])
        with tempfile.TemporaryDirectory() as d:
            jobs=[];push=[];state=dict(started=True,nonce=None)
            vals={k:str(v) for k,v in sv.items()}
            service.poll(state,vals,d,lambda *a,**k:jobs.append((a,k)) or True,push.append)
            self.assertEqual(1,len(jobs));self.assertEqual('FlowSD',jobs[0][0][0]);self.assertEqual({'ram_min':60},jobs[0][1])
            result=jobs[0][0][2]();flow.verify(Path(result[0]).read_bytes())
            self.assertIn('ready VALUE=True','\n'.join(push));self.assertNotIn('SDCARD_PRINT_FILE','\n'.join(push))
            service.poll({},vals,d,lambda *a,**k:self.fail('boot replay'),push.append)


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        spec,request=flow.parse_print_request(raw_request());self.path,_=flow.publish(self.root,spec,request)
        self.r=Rig(self.root);self.r.start(self.path)
    def tearDown(self):
        if self.r.sd.current_file is not None:self.r.sd.current_file.close()
        self.tmp.cleanup()
    def test_reader_pre_begin_yield_cannot_trigger_legacy_dialog_or_preheat(self):
        r=self.r;r.stats.state='printing';r.sync()
        self.assertFalse(r.f['active']);self.assertEqual('idle',r.p['gcode_macro _STATE']['mode'])
        source=r.cfg.get('delayed_gcode _STATE_WATCHER','gcode')
        cleaned='\n'.join(line.split('#',1)[0] for line in source.splitlines())
        def render(text):return ENV.from_string(text).render(printer=deepcopy(r.p))
        output=render(cleaned)
        self.assertNotIn('_LEGACY_DIALOG',output);self.assertNotIn('_LEGACY_PREP',output)
        self.assertNotIn('VARIABLE=mode',output);self.assertNotIn('SET_HEATER_TEMPERATURE',output)
        # Negative mutation: deleting ONLY the FLOW pre-BEGIN reservation
        # reproduces the old race, independently of the active flag branch.
        start=cleaned.index("{% elif st == 'printing' and (printer.print_stats.filename")
        end=cleaned.index("{% elif st == 'printing' and s.mode",start)
        bad=render(cleaned[:start]+cleaned[end:]);self.assertIn('_LEGACY_DIALOG',bad)

    def test_real_sd_pause_babystep_fan_resume_cancel_no_later_moves(self):
        r=self.r;r.body()
        r.interrupt(lambda n,d:n=='G1' and float(d.get('E',0))>0,'PAUSE')
        self.assertEqual('paused',r.stats.state);count=len(r.moves)
        r.cmd('FLOW_SD_Z DZ=0.025\nFLOW_SD_FAN PCT=75')
        z=r.p['gcode_move']['homing_origin']['z'];r.cmd('RESUME')
        r.interrupt(lambda n,d:n=='G1' and float(d.get('E',0))>0,'CANCEL_PRINT')
        self.assertTrue(r.f['cancel_arm']);self.assertEqual('paused',r.stats.state)
        self.assertEqual(z,r.moves[-1]['z_offset']);self.assertAlmostEqual(191/255,r.moves[-1]['fan'])
        self.assertGreater(len(r.moves),count);last=len(r.moves)
        r.cmd('CANCEL_PRINT');self.assertEqual('cancelled',r.stats.state);self.assertFalse(r.f['active'])
        self.assertIsNone(r.sd.current_file);self.assertEqual(last,len(r.moves))
        self.assertEqual(0,r.p['extruder']['target']);self.assertEqual(0,r.p['heater_bed']['target'])
        self.assertAlmostEqual(0.077,r.p['extruder']['pressure_advance']);self.assertAlmostEqual(0.85,r.p['gcode_move']['speed_factor'])
        with self.assertRaises(r.g.error):r.cmd('_FLOW_SD_MOVE X=5 E=1 F=300')
        self.assertEqual(last,len(r.moves))
    def test_heat_cancel_and_user_pause_never_autoresume(self):
        r=self.r;r.run();self.assertEqual('paused',r.stats.state);self.assertEqual([],r.moves)
        r.cmd('PAUSE');r.heat();self.assertEqual('paused',r.stats.state)
        r.cmd('CANCEL_PRINT\nCANCEL_PRINT');r.heat()
        self.assertIsNone(r.sd.current_file);self.assertEqual([],r.moves);self.assertFalse(r.f['active'])
    def test_success_restores_state_and_real_print_stats_complete(self):
        r=self.r;r.body();r.run()
        self.assertEqual('complete',r.stats.state);self.assertFalse(r.f['active']);self.assertEqual('Fertig',r.f['stage'])
        self.assertEqual(10,r.stats.current_layer);self.assertEqual(10,r.stats.total_layer)
        self.assertEqual('idle',r.p['gcode_macro _STATE']['mode']);self.assertEqual(0,r.p['fan']['speed'])
        self.assertAlmostEqual(0.1,r.p['gcode_move']['homing_origin']['z'])
    def test_missing_error_hook_or_changed_hardware_blocks_before_heat_or_motion(self):
        for change in ('hook','nozzle','bed','min_temp'):
            with self.subTest(change=change):
                r=Rig(self.root);r.start(self.path)
                if change=='hook':r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
                elif change=='nozzle':r.p['configfile']['settings']['extruder']['nozzle_diameter']=0.6
                elif change=='bed':r.p['gcode_macro _R2_CONFIG']['bed_max_x']=220
                else:r.p['configfile']['settings']['extruder']['min_extrude_temp']=230
                r.run();self.assertEqual([],r.moves);self.assertEqual('error',r.stats.state)
                self.assertEqual(0,r.p['heater_bed']['target'])
                if change!='hook':self.assertIsNone(r.sd.current_file)
                else:
                    r.cmd('M9924');r.run();self.assertEqual([],r.moves)
                    r.sd.current_file.close()
    def test_homing_and_mesh_cancel_at_next_command_boundary(self):
        for name in ('M99110','BED_MESH_CALIBRATE'):
            with self.subTest(name=name):
                r=Rig(self.root);r.start(self.path);r.run();r.heat()
                r.interrupt(lambda n,d:n==name,'CANCEL_PRINT\nCANCEL_PRINT')
                self.assertIsNone(r.sd.current_file);self.assertEqual([],r.moves);self.assertEqual(0,r.p['heater_bed']['target'])
    def test_device_error_uses_real_upstream_on_error_and_no_resume_tail(self):
        r=self.r;r.run();r.heat()
        def broken(c):raise r.g.error('probe failed')
        r.register('BED_MESH_CALIBRATE',broken,extended=True);r.run()
        self.assertEqual('error',r.stats.state);self.assertFalse(r.f['active']);self.assertIsNone(r.sd.current_file)
        self.assertFalse(r.moves);self.assertEqual('Fehler',r.f['stage'])
    def test_lcd_start_requires_double_click_same_file_empty_queue_and_error_hook(self):
        r=Rig(self.root);r.f.update(ready=True,file=str(self.path.relative_to(self.root)))
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        self.assertEqual(r.f['file'],r.f['start_arm'])
        r.p['gcode_macro _STATE']['gen_arm']='flow_sd_start'
        r.p['save_variables']['variables']['gen_queue_cnt']=1
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.p['save_variables']['variables']['gen_queue_cnt']=0
        r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='TURN_OFF_HEATERS'
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNone(r.sd.current_file)
        r.p['configfile']['settings']['virtual_sdcard']['on_error_gcode']='_FLOW_SD_ERROR'
        # _GEN_GO handles timer/sound output outside the print/control contract.
        r.register('_GEN_GO',lambda c:None,extended=True)
        r.cmd('FLOW_SD_START CONFIRM=1');self.assertIsNotNone(r.sd.current_file)
        r.sd.current_file.close()
    def test_frozen_speed_flow_accel_ignore_stale_global_and_first_layer_overrides(self):
        r=self.r
        r.p['save_variables']['variables'].update(ov_flow_on=True,ov_flow=220,first_layer_speed=10)
        r.p['gcode_macro _STATE'].update(global_flow=210,live_velocity=140,live_accel=6000)
        r.body()
        before=deepcopy(r.p['gcode_move']);accel=r.p['toolhead']['max_accel']
        r.cmd('M220 S180\nM221 S250\nM204 S4500')
        self.assertEqual(before,r.p['gcode_move']);self.assertEqual(accel,r.p['toolhead']['max_accel'])
        self.assertEqual(1,r.p['gcode_move']['speed_factor']);self.assertEqual(1,r.p['gcode_move']['extrude_factor'])
        self.assertEqual(0,r.p['extruder']['pressure_advance'])
        r.run()
        first=[m for m in r.moves if float(m.get('E',0))>0 and float(m.get('Z',0))==0] # Z held modally
        self.assertTrue(first)
        self.assertEqual(1800,float(first[0]['F']))
    def test_timeout_or_external_heat_target_change_cancels_without_movement(self):
        for reason in ('timeout','target'):
            r=Rig(self.root);r.start(self.path);r.run()
            if reason=='timeout':r.f['heat_ticks']=900
            else:r.p['heater_bed']['target']=0
            r.render('_FLOW_SD_HEAT_TICK',kind='delayed_gcode')
            self.assertIsNone(r.sd.current_file);self.assertFalse(r.moves)
            self.assertFalse(r.f['active']);self.assertEqual(0,r.p['heater_bed']['target'])
    def test_resume_disarms_cancel_and_keeps_paused_babystep_and_fan(self):
        r=self.r;r.body()
        r.interrupt(lambda n,d:n=='G1' and float(d.get('E',0))>0,'CANCEL_PRINT')
        self.assertTrue(r.f['cancel_arm'])
        r.cmd('FLOW_SD_Z DZ=-0.025\nFLOW_SD_FAN PCT=0\nRESUME')
        self.assertFalse(r.f['cancel_arm']);r.run();self.assertEqual('complete',r.stats.state)
    def test_z_and_fan_bounds_and_cleanup_are_idempotent_no_extra_moves(self):
        r=self.r;r.body()
        r.interrupt(lambda n,d:n=='G1','PAUSE')
        z=r.p['gcode_move']['homing_origin']['z'];fan=r.p['fan']['speed']
        r.cmd('FLOW_SD_Z DZ=0.2\nFLOW_SD_FAN PCT=101')
        self.assertEqual(z,r.p['gcode_move']['homing_origin']['z']);self.assertEqual(fan,r.p['fan']['speed'])
        r.cmd('CANCEL_PRINT\nCANCEL_PRINT');before=len(r.moves)
        r.cmd('_FLOW_SD_CLEANUP RESULT=Fehler\n_FLOW_SD_FINISH')
        self.assertEqual(before,len(r.moves));self.assertFalse(r.f['active'])

    def test_old_giant_macro_mutation_fails_control_boundary_oracle(self):
        r=self.r;r.body()
        # Mutate the actual artifact into the historical failure mode: all
        # remaining moves nested in ONE macro. The upstream worker cannot
        # yield to a pending external command until that macro has drained.
        r.cmd('_FLOW_SD_STAGE NAME=Druck')
        giant='\n'.join('_FLOW_SD_MOVE X=100 Y=100 E=1 F=600' for _ in range(30))
        r.register('GIANT',lambda c:r.g.run_script_from_command(giant),extended=True)
        # The open real file is replaced only in this negative-control rig.
        r.sd.current_file.close();mutant=self.root/'negative.gcode';mutant.write_text('GIANT\n_FLOW_SD_FINISH\n')
        r.sd.current_file=mutant.open();r.sd.file_position=0;r.sd.file_size=mutant.stat().st_size
        before=len(r.moves);r.interrupt(lambda n,d:n=='G1','CANCEL_PRINT\nCANCEL_PRINT')
        with self.assertRaises(AssertionError):self.assertLessEqual(len(r.moves)-before,1)
        self.assertEqual(30,len(r.moves)-before)


if __name__=='__main__':unittest.main(verbosity=2)
