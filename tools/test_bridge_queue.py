"""Bridge requests own their settings and resume from the durable queue."""
import ast
import copy
import json
import queue
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from r2_queue_intake import persist, QueueIntake
from r2_durable_queue import DurableQueue
from r2_preview_data import is_preview
import r2_postproc as pp
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


def values(fan, speed):
    return {'bridge_h_long':15,'bridge_h_short':3,'bridge_speed':speed,'bridge_fan':fan,
            'material':'PLA','r2_machine_snapshot':json.dumps({'bed':[0,0,220,220],'nozzle':.4})}

class BridgeQueue(unittest.TestCase):
    def test_restart_independent_settings_zero_fan_and_previews(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            persist(str(root),'bridge',values(0,20),'a'*32)
            persist(str(root),'bridge',values(180,35),'b'*32)
            db=DurableQueue(data)
            for jid,_,snap in db.queued():
                payload=pp._intake_payload('bridge',snap,str(root));db.upgrade_intake(jid,'bridge',payload)
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<bridge worker>','exec'),env)
            rows=db.queued();ids={}
            for jid,kind,payload in rows:
                env['_spawn_job']('Bridge',jid,env['_durable_job'](kind,payload),replay_id=jid)
                ids[jid]=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            files=[]
            for i,(jid,_,_) in enumerate(rows):
                result=reg.get(ids[jid]);self.assertEqual('succeeded',result['state'],result)
                path=Path(result['outputs'][0]);files.append(path)
                text=path.read_text();self.assertIn('M106 S%d   ; R2-BRIDGE: bridge fan'%([0,180][i]),text)
                self.assertIn('; nozzle_diameter = 0.4',text)
                self.assertTrue(is_preview(str(path)+'.png.gcode'))
            self.assertTrue(files[1].name.endswith('BridgeB.gcode'))
            self.assertEqual([],db.queued())

    def test_spool_is_disk_backed_and_closed_when_postprocessing_fails(self):
        import tempfile as tf
        from unittest.mock import patch
        original=tf.TemporaryFile;used=[]
        def create(*args,**kwargs):
            f=original(*args,**kwargs);used.append(f);return f
        with tempfile.TemporaryDirectory() as d, patch('tempfile.TemporaryFile',side_effect=create):
            with patch.object(pp,'process',side_effect=OSError('simulated failure')):
                with self.assertRaisesRegex(OSError,'simulated failure'):
                    pp.make_bridge(out_dir=d,h_long=15,h_short=3,preview=False)
            self.assertTrue(used);self.assertTrue(all(f.closed for f in used))
            self.assertEqual([],list(Path(d).iterdir()))

    def test_spooled_micro_travel_caps_feed_without_altering_geometry(self):
        import io
        stream=io.StringIO();spool=pp._BridgeLineSpool(stream)
        spool.append('G0 X1.000 Y1.000 F9000')
        spool.append('G0 X1.050 Y1.000 F9000')
        first,second=stream.getvalue().splitlines()
        self.assertEqual('G0 X1.000 Y1.000 F9000',first)
        self.assertTrue(second.startswith('G0 X1.050 Y1.000 F'))
        self.assertLessEqual(int(second.rsplit('F',1)[1]),900)

    def test_low_height_adjusted_to_preserve_ten_mm_gap(self):
        with tempfile.TemporaryDirectory() as d:
            _,info=pp.make_bridge(out_dir=d,h_long=1,h_short=1,preview=False)
            self.assertGreaterEqual(info['h_long']-info['h_short'],10)

    def test_invalid_or_nonfinite_setting_is_reported(self):
        with tempfile.TemporaryDirectory() as d:
            for setting,value in [('bridge_fan',-1),('bridge_speed',float('nan')),('bridge_h_long',500)]:
                v=values(0,20);v[setting]=value
                with self.subTest(setting=setting),self.assertRaises(ValueError):
                    pp._intake_payload('bridge',{'values':v,'source':'','revision':[]},d)

    def test_text_plot_can_be_saved_while_machine_busy(self):
        from test_queue_intake import IntakeTests
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'notes.txt').write_text('hello')
            rig,intake=IntakeTests().rig(root)
            rig.p['gcode_macro _STATE']['mode']='printing'
            rig.cmd('PLOT_TEXT FILE=notes.txt')
            request=intake.pending.get_nowait()
            self.assertEqual('plot',request[1]);self.assertEqual('notes.txt',request[2]['plot_src'])
            persist(*request)
            db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual('intake:plot',db.queued()[0][1])

    def test_command_snapshots_each_request(self):
        class Obj:
            def __init__(self,data):self.data=data
            def get_status(self,now):return self.data
        variables={'bridge_fan':0,'bridge_len':160,'material':'PLA'}
        config={'settings':{'extruder':{'nozzle_diameter':.4}}}
        objects={'save_variables':Obj({'variables':variables}),'configfile':Obj(config)}
        class Printer:
            def lookup_object(self,name,default=None):return objects.get(name,default)
        class Cmd:
            def get(self,name,default=None):return 'bridge' if name=='KIND' else default
            def respond_info(self,msg):pass
        q=object.__new__(QueueIntake);q.root='/tmp/gcodes';q.pending=queue.Queue();q.printer=Printer();q.reactor=SimpleNamespace(monotonic=lambda:0)
        q.cmd_submit(Cmd());variables['bridge_fan']=255;q.cmd_submit(Cmd())
        one=q.pending.get_nowait();two=q.pending.get_nowait()
        self.assertNotEqual(one[3],two[3]);self.assertEqual((0,255),(one[2]['bridge_fan'],two[2]['bridge_fan']))

if __name__=='__main__':unittest.main()
