#!/usr/bin/env python3
"""Offline queued preflight contracts, not a Virtual-SD/physical printer proof."""
import ast
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

import r2_flow_service as service
from r2_flow_plan import canonical, manifest, plan
from test_release41_flow_plan import machine
from test_calibration_and_pause_guards import load_macro, render_gcode
import test_override_flow_regressions as overrides
from test_override_flow_regressions import Obj
import r2_postproc as pp

ROOT = Path(__file__).resolve().parents[1]


def request(**explicit):
    return repr(dict(schema=1,machine=asdict(machine()),explicit=explicit,
                     saved={'flow_t_flow':125.0,'flow_t_height':2.0}))


def printer():
    return {'save_variables':{'variables':{}},
            'gcode_macro _STATE':{'mode':'idle','gen_arm':''},
            'gcode_macro _FLOW_PLAN_UI':{'service_ready':True,'pending':False,'arm':{},'ack_nonce':0,'request_nonce':0},
            'gcode_macro _R2_CONFIG':dict(bed_min_x=0,bed_max_x=230,bed_min_y=0,bed_max_y=230,bed_max_z=250),
            'print_stats':{'state':'standby'},'virtual_sdcard':{'is_active':False},
            'toolhead':dict(axis_minimum=dict(x=-6,y=-3,z=0),axis_maximum=dict(x=235,y=235,z=250),max_velocity=300,max_accel=5000),
            'configfile':{'settings':{'extruder':dict(nozzle_diameter=0.4,filament_diameter=1.75,max_temp=285),
                                    'heater_bed':dict(max_temp=120),
                                    'printer':dict(max_velocity=300,max_accel=5000)}}}


def macro(p,params=None,name='FLOW_PLAN_CREATE'):
    return '\n'.join(render_gcode(load_macro('macros/12_maintenance.cfg','gcode_macro '+name),p,params or {}))


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.pushes=[];self.jobs=[]
    def tearDown(self):self.tmp.cleanup()
    def enqueue(self,*args,**kwargs):
        self.jobs.append((args,kwargs));return True
    def consume(self,raw=None):
        state={'started':True,'nonce':'1'}
        vals={'flow_plan_nonce':'2','flow_plan_request':raw or request(size=20)}
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        return state,vals
    def test_prime_and_repeat_never_replay_generation(self):
        state={};vals={'flow_plan_nonce':'2','flow_plan_request':request()}
        for _ in range(3):service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        self.assertEqual([],self.jobs)
        vals['flow_plan_nonce']='3'
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        self.assertEqual(1,len(self.jobs))
        self.assertEqual('flow-plan:3',self.jobs[0][0][1])
        self.assertEqual({'ram_min':60},self.jobs[0][1])
    def test_missing_new_macro_blocks_generation_until_handshake_and_boot_ack(self):
        state={'started':True,'nonce':'7'}
        vals={'flow_plan_nonce':'7','flow_plan_request':request()}
        def fail(script):raise OSError('old firmware object missing')
        service.poll(state,vals,self.root,self.enqueue,fail)
        self.assertFalse(self.jobs);self.assertNotIn('hello_sent',state)
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        self.assertFalse(self.jobs);self.assertIn('ack_nonce VALUE=7',''.join(self.pushes))
        vals['flow_plan_nonce']='8'
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        self.assertEqual(1,len(self.jobs))
    def test_real_adapter_false_return_does_not_fake_handshake_or_ack(self):
        state={'started':True,'nonce':'1'}
        vals={'flow_plan_nonce':'2','flow_plan_request':request()}
        service.poll(state,vals,self.root,self.enqueue,lambda s:False)
        self.assertFalse(self.jobs);self.assertNotIn('hello_sent',state)
        state['hello_sent']=True
        def send(s):return False if 'ack_nonce' in s else True
        service.poll(state,vals,self.root,self.enqueue,send)
        self.assertEqual(1,len(self.jobs));self.assertEqual('2',state['ack_wait'])
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        self.assertNotIn('ack_wait',state);self.assertEqual(1,len(self.jobs))
    def test_klipper_restart_hello_recovery_does_not_replay_old_plan(self):
        state={'started':True,'nonce':'7','hello_sent':True,'hello_nonce':None}
        vals={'flow_plan_nonce':'7','flow_plan_hello_nonce':'1','flow_plan_request':request()}
        service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
        self.assertFalse(self.jobs)
        self.assertIn('service_ready VALUE=True',''.join(self.pushes))
        self.assertIn('ack_nonce VALUE=7',''.join(self.pushes))
    def test_request_frozen_before_worker_execution(self):
        state,vals=self.consume()
        vals['flow_plan_request']=request(size=100,flow=250)
        outputs=self.jobs[0][0][2]()
        with zipfile.ZipFile(outputs[0]) as z:m=json.loads(z.read('manifest.json'))
        self.assertEqual(20,m['parameters']['size']);self.assertEqual(125,m['parameters']['flow'])
        self.assertEqual('saved',m['parameters']['provenance']['flow'])
        self.assertEqual('explicit',m['parameters']['provenance']['size'])
        self.assertEqual('BLOCKED_INTEGRATION',m['status'])
        self.assertFalse(m['queue_contract']['print_ready'])
        self.assertEqual('Plan bereit - KEIN Druck',self.pushes[-1].split('VALUE=\'"')[1].split('"')[0])
        self.assertEqual(1,len(self.jobs));self.assertNotIn('M23 ',''.join(self.pushes))
        self.assertNotIn('SDCARD_PRINT_FILE',''.join(self.pushes))
    def test_bundle_payload_is_verified_and_deterministic(self):
        spec,raw=service.parse_request(request(size=20))
        first=service.make_bundle(spec,raw);second=service.make_bundle(spec,raw)
        self.assertEqual(first,second)
        with zipfile.ZipFile(io.BytesIO(first)) as z:
            self.assertEqual({'preview.txt','manifest.json'},set(z.namelist()))
            self.assertIsNone(z.testzip())
            self.assertTrue(all(line.startswith(';') for line in z.read('preview.txt').decode().splitlines()))
            m=json.loads(z.read('manifest.json'));sha=m.pop('bundle_manifest_sha256')
            self.assertEqual(sha,hashlib.sha256(canonical(m).encode()).hexdigest())
            q=m.pop('queue_contract');geometry_sha=m.pop('sha256')
            self.assertEqual(geometry_sha,hashlib.sha256(canonical(m).encode()).hexdigest())
            self.assertEqual(q['immutable_request_sha256'],hashlib.sha256(canonical(q['request']).encode()).hexdigest())
    def test_every_layer_and_brim_survives_actual_bundle(self):
        spec,raw=service.parse_request(request(size=20,height=4,flow=100))
        with zipfile.ZipFile(io.BytesIO(service.make_bundle(spec,raw))) as z:
            items=[json.loads(line[2:]) for line in z.read('preview.txt').decode().splitlines()[2:]]
        self.assertEqual([asdict(s) for s in plan(spec)],items)
        self.assertEqual(80,len([s for s in items if s['kind']=='wall']))
        self.assertTrue(any(s['kind']=='brim' for s in items))
        self.assertTrue(all(s['feed']<=spec.speed*30 for s in items if s['layer']==1 and s['e']>0))
    def test_invalid_requests_fail_once_without_enqueue(self):
        bad=['__import__("os").system("false")',request(size=500),request(hotend=999),
             request()+'x','x'*8193,repr(dict(schema=True,machine=asdict(machine()),explicit={},saved={})),
             request().replace("'flow_t_flow': 125.0","'unknown': 125.0"),
             request().replace("'flow_t_flow': 125.0","'flow_t_flow': 'x'"),
             request().replace("'flow_t_flow': 125.0","'flow_t_flow': True")]
        for raw in bad:
            self.jobs.clear();self.pushes.clear()
            with self.subTest(raw=raw[:100]):
                state,vals=self.consume(raw)
                service.poll(state,vals,self.root,self.enqueue,self.pushes.append)
                self.assertFalse(self.jobs)
                self.assertIn('pending VALUE=False',''.join(self.pushes))
    def test_lcd_validation_categories_explain_no_file_without_raw_errors(self):
        for params,status in ((dict(height=80,layer=0.08),'Layerzahl 1..400'),
                              (dict(center_x=1),'Brim ausser Bett'),
                              (dict(hotend=999),'Temperaturlimit'),
                              (dict(speed=999),'Bewegungslimit'),
                              (dict(flow=400),'Flow 50..300')):
            self.pushes.clear()
            self.consume(request(**params))
            self.assertIn(status,''.join(self.pushes))
            self.assertFalse(self.jobs)
    def test_rejected_queue_releases_pending_without_retry(self):
        state={ 'started':True,'nonce':'1'};vals={'flow_plan_nonce':'2','flow_plan_request':request()}
        rejected=lambda *a,**k:False
        service.poll(state,vals,self.root,rejected,self.pushes.append)
        self.assertIn('Queue hat Plan abgelehnt',''.join(self.pushes))
        self.assertIn('pending VALUE=False',''.join(self.pushes))
    def test_ack_after_enqueue_and_retry_does_not_rebuild(self):
        events=[];state={'started':True,'nonce':'1'}
        def push(cmd):
            events.append(('push',cmd))
            if 'ack_nonce VALUE=2' in cmd:raise OSError('temporary outage')
        def enqueue(*a,**k):events.append(('enqueue',None));return True
        vals={'flow_plan_nonce':'2','flow_plan_request':request()}
        service.poll(state,vals,self.root,enqueue,push)
        self.assertEqual('2',state['ack_wait'])
        first_ack=next(i for i,x in enumerate(events) if 'ack_nonce VALUE=2' in str(x))
        self.assertLess(next(i for i,x in enumerate(events) if x[0]=='enqueue'),first_ack)
        service.poll(state,vals,self.root,enqueue,self.pushes.append)
        self.assertNotIn('ack_wait',state)
        self.assertEqual(1,sum(x[0]=='enqueue' for x in events))
    def test_successful_publication_survives_presentation_failure(self):
        spec,raw=service.parse_request(request())
        def push(cmd):
            if 'Plan bereit' in cmd:raise OSError('UI offline')
        result=service.run(spec,raw,self.root,push,lambda:None)
        self.assertTrue(Path(result[0]).is_file())
    def test_versions_preserve_all_old_bytes_and_use_tool_first_names(self):
        spec,raw=service.parse_request(request())
        first,v1=service.publish(self.root,spec,raw);blob=first.read_bytes()
        second,v2=service.publish(self.root,spec,raw)
        self.assertEqual((1,2),(v1,v2));self.assertNotEqual(first,second)
        self.assertTrue(service.NAME.fullmatch(first.name));self.assertEqual(blob,first.read_bytes())
        self.assertFalse(list(self.root.rglob('*.tmp')))
    def test_concurrent_writers_get_distinct_versions_even_with_other_parameters(self):
        def write(i):
            spec,raw=service.parse_request(request(flow=100+i))
            return service.publish(self.root,spec,raw)[1]
        with ThreadPoolExecutor(max_workers=4) as pool:versions=list(pool.map(write,range(4)))
        self.assertEqual([1,2,3,4],sorted(versions))
        self.assertEqual(4,len(list(self.root.rglob('*.plan.zip'))))
    def test_symlink_output_refused(self):
        outside=self.root/'outside';outside.mkdir();(self.root/'FlowPlan').symlink_to(outside,target_is_directory=True)
        spec,raw=service.parse_request(request())
        with self.assertRaises(service.FlowPlanError):service.publish(self.root,spec,raw)
        self.assertEqual([],list(outside.iterdir()))
    def test_cancel_at_every_prepublication_safepoint_leaves_no_bundle(self):
        spec,raw=service.parse_request(request())
        count=[0]
        service.publish(self.root,spec,raw,lambda:count.__setitem__(0,count[0]+1))
        old={p:p.read_bytes() for p in self.root.rglob('*.plan.zip')}
        class _JobCancelled(Exception):pass
        for position in range(1,count[0]+1):
            n=[0]
            def tick():
                n[0]+=1
                if n[0]==position:raise _JobCancelled('stop')
            with self.subTest(position=position),self.assertRaises(_JobCancelled):
                service.run(spec,raw,self.root,self.pushes.append,tick)
            self.assertEqual(old,{p:p.read_bytes() for p in self.root.rglob('*.plan.zip')})
            self.assertFalse(list(self.root.rglob('*.tmp')))
    def test_hardlink_failure_no_fallback_overwrite(self):
        spec,raw=service.parse_request(request())
        with patch.object(service.os,'link',side_effect=OSError('unsupported')):
            with self.assertRaises(service.FlowPlanError):service.run(spec,raw,self.root,self.pushes.append,lambda:None)
        self.assertFalse(list(self.root.rglob('*.plan.zip')));self.assertFalse(list(self.root.rglob('*.tmp')))
    def test_unsupported_filesystem_error_does_not_leak_gcode(self):
        spec,raw=service.parse_request(request())
        with patch.object(service,'publish',side_effect=OSError('bad"\nG28')):
            with self.assertRaises(service.FlowPlanError) as caught:service.run(spec,raw,self.root,self.pushes.append,lambda:None)
        self.assertNotIn('G28',str(caught.exception));self.assertNotIn('G28',''.join(self.pushes))


class WorkerIntegrationTests(unittest.TestCase):
    def run_worker(self, mode, remove_wait_guard=False):
        # Execute the actual nested spawn/worker functions with only clock,
        # printer/RAM probes and outbound G-code replaced. Real threads, FIFO,
        # registry lifecycle, service, bundle writer and output validator run.
        from r2_job_service import JobRegistry
        tree=ast.parse((ROOT/'tools/r2_postproc.py').read_text())
        watch=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='watch')
        nodes=[n for n in watch.body if isinstance(n,ast.FunctionDef) and n.name in ('_spawn_job','_job_worker')]
        if remove_wait_guard:
            guard=next(n for n in ast.walk(nodes[0]) if isinstance(n,ast.If)
                       and '_ram162' in ast.unparse(n.test) and '_printer_busy()' in ast.unparse(n.test))
            guard.test=ast.Constant(False)

        state=dict(queue=[],keys=set(),busy=False,lock=threading.Lock(),thread=None,zombie=None,
                   zombie_notice=0,kill=None,job_ids={})
        registry=JobRegistry();messages=[];notifications=[];waits=[]
        probe={'busy':mode=='busy','ram':20 if mode=='ram' else 200}
        class StopWorker(BaseException):pass
        with tempfile.TemporaryDirectory() as d:
            def sleep(seconds):
                if seconds==0.4:raise StopWorker()
                self.assertEqual(5.,seconds)
                self.assertFalse(list(Path(d).rglob('*.plan.zip')))
                waits.append((probe.copy(),len(state['queue'])))
                probe.update(busy=False,ram=200)
            env=dict(vars(pp),_JOB_STATE=state,_JOB_YIELD={'on':False,'n':0},directory=d,
                     _spin148={'win':False},_genq_push=lambda:None,
                     _get_job_registry=lambda:registry,_moonraker_gcode=messages.append,
                     _printer_busy=lambda:probe['busy'],_mem_available_mb=lambda:probe['ram'],
                     _job_led=lambda *a,**k:None,_job_led_done=lambda:None,
                     _moonraker_filelist_notify=notifications.append,threading=threading,
                     time=SimpleNamespace(monotonic=time.monotonic,sleep=sleep))
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<real queue functions>','exec'),env)
            counter=[0]
            def tick():
                counter[0]+=1
                if mode=='cancel' and counter[0]==3:raise pp._JobCancelled('STOP')
            service.poll({'started':True,'nonce':'1'},dict(flow_plan_nonce='2',flow_plan_request=request()),
                         d,env['_spawn_job'],messages.append,tick)
            self.assertEqual(1,len(state['queue']))
            self.assertFalse(env['_spawn_job']('FlowPlan','flow-plan:2',lambda:None))
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual([],state['queue']);self.assertFalse(state['keys']);self.assertFalse(state['busy'])
            records=list(registry._jobs.values());self.assertEqual(1,len(records))
            if mode=='cancel':
                self.assertEqual('cancelled',records[0]['state'])
                self.assertFalse(list(Path(d).rglob('*.plan.zip')))
                self.assertFalse(notifications)
            else:
                self.assertEqual('succeeded',records[0]['state'])
                self.assertEqual(1,len(records[0]['outputs']))
                self.assertTrue(records[0]['validation'][0]['ok'])
                self.assertEqual('other',records[0]['validation'][0]['kind'])
                self.assertEqual(1,len(notifications))
                self.assertEqual(1,len(waits))
            self.assertNotIn('SDCARD_PRINT_FILE',''.join(messages))
            self.assertNotIn('M23 ',''.join(messages))
    def test_real_worker_waits_for_idle_then_validates_bundle(self):self.run_worker('busy')
    def test_real_worker_waits_for_ram_headroom(self):self.run_worker('ram')
    def test_real_worker_stop_cancels_publication_and_registry(self):self.run_worker('cancel')
    def test_negative_mutation_cannot_bypass_actual_idle_or_ram_gate(self):
        for mode in ('busy','ram'):
            with self.subTest(mode=mode),self.assertRaises(AssertionError):
                self.run_worker(mode,remove_wait_guard=True)



class MacroTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):overrides.ParserDispatchTests.setUpClass()
    def saved_request(self,text):
        sv=Obj();dispatcher=overrides.ParserDispatchTests().dispatcher(sv);dispatcher.execute(text)
        # Klipper's actual parser has already round-tripped the dict and nonce.
        self.assertIn('flow_plan_request',sv);self.assertIn('flow_plan_nonce',sv)
        return sv
    def test_real_parser_macro_to_disk_to_queue_to_actual_bundle(self):
        p=printer();p['save_variables']['variables']={'flow_t_flow':140,'flow_t_height':2}
        text=macro(p,dict(SIZE='20',FLOW='110',CENTER_X='105',EXTRUDER='215'))
        sv=self.saved_request(text)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'vars.cfg';f.write_text('[variables]\n'+''.join('%s = %r\n'%(k,v) for k,v in sv.items()))
            values=pp._read_vars(f);jobs=[];pushes=[]
            service.poll({'started':True,'nonce':None},values,d,lambda *a,**kw:jobs.append(a) or True,pushes.append)
            self.assertEqual(1,len(jobs))
            outputs=jobs[0][2]()
            with zipfile.ZipFile(outputs[0]) as z:m=json.loads(z.read('manifest.json'))
            self.assertEqual((20,110,105,215),(m['parameters']['size'],m['parameters']['flow'],m['parameters']['center_x'],m['parameters']['hotend']))
            self.assertEqual(230,m['parameters']['machine']['x_max'])
    def test_missing_capability_only_requests_hello_not_generation(self):
        p=printer();p['gcode_macro _FLOW_PLAN_UI']['service_ready']=False
        text=macro(p,{'CONFIRM':'1'})
        self.assertIn('VARIABLE=flow_plan_hello_nonce',text)
        self.assertNotIn('VARIABLE=flow_plan_nonce ',text)
        self.assertNotIn('VARIABLE=flow_plan_request ',text)
        self.assertNotIn('_GEN_ARM',text)
    def test_first_click_only_arms_second_uses_same_snapshot(self):
        p=printer();first=macro(p,{'CONFIRM':'1'})
        self.assertIn('_GEN_ARM KEY=flow_plan',first);self.assertNotIn('SAVE_VARIABLE',first)
        line=next(s.strip() for s in first.splitlines() if 'VARIABLE=arm VALUE=' in s)
        # Same quoting contract is parsed independently with shlex via the pinned parser above.
        arm=ast.literal_eval(line.split('VALUE="',1)[1][:-1])
        p['gcode_macro _FLOW_PLAN_UI']['arm']=arm;p['gcode_macro _STATE']['gen_arm']='flow_plan'
        second=macro(p,{'CONFIRM':'1'})
        self.assertIn('_GEN_GO KEY=flow_plan',second);self.saved_request(second)
        p['save_variables']['variables']['flow_t_flow']=150
        changed=macro(p,{'CONFIRM':'1'});self.assertIn('_GEN_ARM',changed);self.assertNotIn('SAVE_VARIABLE',changed)
        # Hardware changes invalidate the same double-click too.
        p['save_variables']['variables'].clear();p['gcode_macro _R2_CONFIG']['bed_max_x']=220
        self.assertIn('_GEN_ARM',macro(p,{'CONFIRM':'1'}))
    def test_missing_hardware_busy_pending_and_non_numeric_refused(self):
        cases=[]
        p=printer();p['gcode_macro _STATE']['mode']='printing';cases.append((p,{}))
        p=printer();p['virtual_sdcard']['is_active']=True;cases.append((p,{}))
        p=printer();p['gcode_macro _FLOW_PLAN_UI']['pending']=True;cases.append((p,{}))
        p=printer();del p['gcode_macro _R2_CONFIG'];cases.append((p,{}))
        p=printer();p['gcode_macro _R2_CONFIG']['bed_min_x']='not-a-number';cases.append((p,{}))
        for val in ('oops','nan','inf','1e200','" G28'):
            cases.append((printer(),{'BED':val}))
        cases.append((printer(),{'UNSUPPORTED':'1'}))
        for p,params in cases:
            with self.subTest(params=params):
                self.assertNotIn('SAVE_VARIABLE',macro(p,params))
    def test_unlock_requires_consumed_request_and_empty_idle_global_queue(self):
        p=printer();ui=p['gcode_macro _FLOW_PLAN_UI'];ui.update(pending=True,request_nonce=2,ack_nonce=1)
        self.assertNotIn('pending VALUE=False',macro(p,name='FLOW_PLAN_UNLOCK'))
        ui['ack_nonce']=2
        self.assertIn('pending VALUE=False',macro(p,name='FLOW_PLAN_UNLOCK'))
        p['save_variables']['variables']['gen_queue_cnt']=1
        self.assertNotIn('pending VALUE=False',macro(p,name='FLOW_PLAN_UNLOCK'))
        p['save_variables']['variables'].clear();p['gcode_macro _STATE']['mode']='homing'
        self.assertNotIn('pending VALUE=False',macro(p,name='FLOW_PLAN_UNLOCK'))
    def test_new_lcd_action_never_calls_direct_body_or_print_start(self):
        text=load_macro('menus/lcd_menues.cfg','menu __main __maint __flow __go')
        self.assertIn('FLOW_PLAN_CREATE CONFIRM=1',text)
        self.assertNotIn('FLOW_TEST',text)
        for command in ('PRINT_START','SDCARD_PRINT_FILE','M23 ','M24','G28','SET_HEATER_TEMPERATURE'):
            self.assertNotIn(command,macro(printer()))
    def test_both_engines_register_prime_freeze_and_dispatch_same_channel(self):
        active=(ROOT/'tools/r2_postproc.py').read_bytes()
        self.assertIn('R2_POSTPROC_COMPAT_SHIM = 1', (ROOT/'tools/r2_postproc_next.py').read_text())
        text=active.decode();self.assertIn('flow_plan_nonce',pp.NONCE_KEYS)
        freeze_block=text[text.index('_freeze133 = ('):text.index('# R61: layer-range excerpt request')]
        self.assertIn("'flow_plan_nonce'",freeze_block)
        self.assertIn("flow_plan_state.update(started=True, nonce=_np.get('flow_plan_nonce'))",text)
        self.assertIn('_flow_plan_poll(flow_plan_state, rv, directory, _spawn_job,',text)


if __name__=='__main__':unittest.main(verbosity=2)
