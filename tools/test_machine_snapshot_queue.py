"""A queued job retains the machine bed and nozzle selected at intake."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from r2_queue_intake import snapshot_machine
import r2_postproc as pp
from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS,StopWorker

class MachineSnapshotTests(unittest.TestCase):
    def test_command_accepts_snapshot_at_request_time(self):
        import queue
        from r2_queue_intake import QueueIntake
        class Status:
            def __init__(self,data):self.data=data
            def get_status(self,now):return self.data
        config={'settings':{'extruder':{'nozzle_diameter':.4}}}
        bed={'bed_min_x':0,'bed_min_y':0,'bed_max_x':200,'bed_max_y':190}
        objects={'configfile':Status(config),'gcode_macro _R2_CONFIG':Status(bed),
                 'save_variables':Status({'variables':{'shape_kind':'CYLINDER'}})}
        class Printer:
            def lookup_object(self,name,default=None):return objects.get(name,default)
        class Cmd:
            def get(self,name,default=None):return 'shape' if name=='KIND' else default
            def respond_info(self,message):pass
        q=object.__new__(QueueIntake);q.root='/tmp/gcodes';q.pending=queue.Queue();q.printer=Printer()
        q.reactor=SimpleNamespace(monotonic=lambda:0)
        q.cmd_submit(Cmd());_,_,values,_=q.pending.get_nowait()
        config['settings']['extruder']['nozzle_diameter']=.8;bed['bed_max_x']=100
        self.assertEqual({'bed':[0.,0.,200.,190.],'nozzle':.4},json.loads(values['r2_machine_snapshot']))

    def test_arc_resolution_is_frozen_and_validated(self):
        class Status:
            def __init__(self,data):self.data=data
            def get_status(self,now):return self.data
        cfg={'settings':{'extruder':{'nozzle_diameter':.4},'gcode_arcs':{'resolution':.25}}}
        bed={'bed_min_x':0,'bed_min_y':0,'bed_max_x':200,'bed_max_y':200}
        objects={'configfile':Status(cfg),'gcode_macro _R2_CONFIG':Status(bed)}
        class Printer:
            def lookup_object(self,name,default=None):return objects.get(name,default)
        frozen=snapshot_machine(Printer(),0)
        cfg['settings']['gcode_arcs']['resolution']=2
        with tempfile.TemporaryDirectory() as d:
            snap={'values':{'r2_machine_snapshot':frozen,'shape_kind':'CYLINDER'},'source':'','revision':None}
            self.assertEqual(.25,pp._intake_payload('shape',snap,d)['machine']['arc_resolution'])
            data=json.loads(frozen);data['arc_resolution']=0
            snap['values']['r2_machine_snapshot']=json.dumps(data)
            with self.assertRaises(ValueError):pp._intake_payload('shape',snap,d)

    def test_machine_capture_and_shape_worker(self):
        class Status:
            def __init__(self,data):self.data=data
            def get_status(self,now):return self.data
        config={'settings':{'extruder':{'nozzle_diameter':.4}}}
        hw={'bed_min_x':10,'bed_min_y':-2,'bed_max_x':180,'bed_max_y':190}
        objects={'configfile':Status(config),'gcode_macro _R2_CONFIG':Status(hw)}
        class Printer:
            def lookup_object(self,name,default=None):return objects.get(name,default)
        frozen=snapshot_machine(Printer(),0)
        config['settings']['extruder']['nozzle_diameter']=.8;hw['bed_max_x']=100
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            snap={'values':{'r2_machine_snapshot':frozen,'shape_kind':'CYLINDER','shape_height':3},'source':'','revision':None}
            payload=pp._intake_payload('shape',snap,str(root))
            self.assertEqual({'nozzle':.4,'bed':[10.,-2.,180.,190.]},payload['machine'])
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<worker>','exec'),env)
            observed={};actual=env['make_shape']
            def make_shape(*args,**kwargs):
                observed.update(bed=kwargs['bed'],nozzle=kwargs['nozzle'])
                return actual(*args,**kwargs)
            env['make_shape']=make_shape
            env['_spawn_job']('Shape','shape',env['_durable_job']('shape',payload));jid=state['job_ids']['shape']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(jid)['state'],reg.get(jid))
            self.assertEqual((10.,-2.,180.,190.),observed['bed']);self.assertEqual(.4,observed['nozzle'])
