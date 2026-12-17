"""Calibration sheet queues immutable settings and survives a restart."""
import ast
import copy
from pathlib import Path
import tempfile
import unittest
from r2_queue_intake import persist
from r2_durable_queue import DurableQueue
from r2_preview_data import is_preview
import r2_postproc as pp
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


class CalibrationQueue(unittest.TestCase):
    def test_restart_preserves_modes_and_publishes_each_pair(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            for i, mode in enumerate((0,1)):
                persist(str(root),'plotcal',{'plot_extrude':mode,'plot_speed':20+i*10},str(i)*32)
            db=DurableQueue(data)
            for jid,kind,snap in db.queued():
                payload=pp._intake_payload('plotcal',snap,str(root));db.upgrade_intake(jid,'plotcal',payload)
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<cal worker>','exec'),env)
            rows=db.queued()
            ids={}
            for jid,kind,payload in rows:
                env['_spawn_job']('Plotcal',jid,env['_durable_job'](kind,payload),replay_id=jid)
                ids[jid]=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            files=[]
            for i,(jid,_,_) in enumerate(rows):
                result=reg.get(ids[jid]);self.assertEqual('succeeded',result['state'],result)
                path=Path(result['outputs'][0]);files.append(path)
                text=path.read_text();self.assertIn('_PLOT_START EXTRUDE=%d'%i,text)
                self.assertIn('F%d'%((20+i*10)*60),text)
                self.assertTrue(is_preview(str(path)+'.png.gcode'))
            self.assertNotEqual(files[0],files[1]);self.assertTrue(files[1].name.endswith('PlotB.gcode'))
            self.assertEqual([],db.queued())

    def test_command_freezes_settings_each_time(self):
        import queue
        from types import SimpleNamespace
        from r2_queue_intake import QueueIntake
        class Obj:
            def __init__(self, data): self.data=data
            def get_status(self, now): return self.data
        variables={'plot_extrude':0,'plot_speed':15}
        objects={'save_variables':Obj({'variables':variables})}
        class Printer:
            def lookup_object(self,name,default=None): return objects.get(name,default)
        class Cmd:
            def get(self,name,default=None): return 'plotcal' if name=='KIND' else default
            def respond_info(self,message): pass
        intake=object.__new__(QueueIntake);intake.root='/tmp/gcodes';intake.printer=Printer()
        intake.pending=queue.Queue();intake.reactor=SimpleNamespace(monotonic=lambda:0)
        intake.cmd_submit(Cmd()); variables.update(plot_extrude=1,plot_speed=35);intake.cmd_submit(Cmd())
        one=intake.pending.get_nowait();two=intake.pending.get_nowait()
        self.assertNotEqual(one[3],two[3])
        self.assertEqual((0,15),(one[2]['plot_extrude'],one[2]['plot_speed']))
        self.assertEqual((1,35),(two[2]['plot_extrude'],two[2]['plot_speed']))

    def test_bad_settings_refused(self):
        with tempfile.TemporaryDirectory() as d:
            snap={'values':{'plot_speed':'nan'},'source':'','revision':[]}
            with self.assertRaisesRegex(ValueError,'plot_speed'):pp._intake_payload('plotcal',snap,d)

if __name__=='__main__':unittest.main()
