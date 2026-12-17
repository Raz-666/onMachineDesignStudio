"""A status page is an independent, restartable snapshot job."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import r2_postproc as pp
from r2_queue_intake import persist, snapshot_plot_status
from r2_durable_queue import DurableQueue
from r2_preview_data import is_preview
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


class StatusQueue(unittest.TestCase):
    def test_snapshot_and_restart_preserve_values_and_publish_preview(self):
        class Obj:
            def __init__(self, data): self.data=data
            def get_status(self, now): return self.data
        class Printer:
            def lookup_object(self, name, default=None):
                data={'extruder': {'temperature': 211.0},
                      'gcode_macro _STATE': {'mode': 'printing', 'version': 'test-version'}}
                return Obj(data[name]) if name in data else default
        settings={'material':'PETG', 'plot_speed':23, 'plot_text_size':8}
        raw=snapshot_plot_status(Printer(), 0, settings)
        settings['plot_speed']=99
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            persist(str(root),'statusplot',{'statusplot_snapshot':raw},'a'*32)
            db=DurableQueue(data);jid,kind,snap=db.queued()[0]
            self.assertEqual(kind,'intake:statusplot')
            payload=pp._intake_payload('statusplot',snap,str(root))
            self.assertEqual(payload['snapshot']['values']['plot_speed'],23)
            self.assertEqual(payload['snapshot']['status']['extruder']['temperature'],211)
            db.upgrade_intake(jid,'statusplot',payload);db.close()
            db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<status worker>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('Status',jid,env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids'][jid]
            with patch.object(pp,'_moonraker_status',side_effect=AssertionError('live status must not be read')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            path=Path(result['outputs'][0]);self.assertIn('_PLOT_END',path.read_text())
            self.assertTrue(is_preview(str(path)+'.png.gcode'))
            self.assertEqual([],db.queued())

    def test_command_queues_independent_snapshots_without_idle_restriction(self):
        import queue
        from types import SimpleNamespace
        from r2_queue_intake import QueueIntake
        class Obj:
            def __init__(self,data): self.data=data
            def get_status(self,now): return self.data
        variables={'material':'PLA','plot_speed':21}
        readings={'mode':'printing','version':'v1'}
        objects={'save_variables':Obj({'variables':variables}), 'gcode_macro _STATE':Obj(readings)}
        class Printer:
            def lookup_object(self,name,default=None): return objects.get(name,default)
        class Cmd:
            def get(self,name,default=None): return 'statusplot' if name=='KIND' else default
            def respond_info(self,message): pass
        intake=object.__new__(QueueIntake);intake.root='/tmp/gcodes';intake.printer=Printer()
        intake.pending=queue.Queue();intake.reactor=SimpleNamespace(monotonic=lambda:0)
        intake.cmd_submit(Cmd()); variables['plot_speed']=31;readings['mode']='idle'
        intake.cmd_submit(Cmd())
        one=intake.pending.get_nowait();two=intake.pending.get_nowait()
        self.assertNotEqual(one[3],two[3])
        a=json.loads(one[2]['statusplot_snapshot']);b=json.loads(two[2]['statusplot_snapshot'])
        self.assertEqual((a['values']['plot_speed'],b['values']['plot_speed']),(21,31))
        self.assertEqual((a['status']['gcode_macro _STATE']['mode'],b['status']['gcode_macro _STATE']['mode']),('printing','idle'))

    def test_bad_snapshot_rejected(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            snapshot={'values':{'statusplot_snapshot': json.dumps({'status':{},'values':{},'timestamp':'bad','version':'v'})},'source':'','revision':[]}
            with self.assertRaisesRegex(ValueError,'timestamp'):
                pp._intake_payload('statusplot',snapshot,str(root))

if __name__=='__main__':unittest.main()
