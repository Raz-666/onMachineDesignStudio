"""Independent frozen resonance axes, previews, and restart recovery."""
import ast
import copy
import json
import queue
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import r2_postproc as pp
from r2_queue_intake import persist, QueueIntake
from r2_durable_queue import DurableQueue
from r2_preview_data import is_preview
from test_calibration_generator_output import make_csv
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


def settings(folder,axis,mode='PRINT'):
    return {'reso_axis':axis,'reso_mode':mode,'reso_scv':5.,'reso_save_path':str(folder),
            'material':'PLA','plot_extrude':0,'plot_speed':27,
            'r2_machine_snapshot':json.dumps({'bed':[0,-1,220,220],'nozzle':.4})}

class ResonanceQueue(unittest.TestCase):
    def test_two_axes_have_separate_frozen_sources_and_survive_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();measure=Path(data)/'measure';measure.mkdir();make_csv(measure)
            x=next(measure.glob('*.csv'));y=measure/x.name.replace('_x_','_y_');y.write_bytes(x.read_bytes())
            persist(str(root),'resonance',settings(measure,'X'),'a'*32)
            persist(str(root),'resonance',settings(measure,'Y','PLOT'),'b'*32)
            db=DurableQueue(data)
            for jid,kind,snap in db.queued():
                payload=pp._intake_payload('resonance',snap,str(root));db.upgrade_intake(jid,'resonance',payload)
            db.close();x.unlink();y.unlink();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<resonance>','exec'),env)
            rows=db.queued(); ids={}; sent=[]
            for jid,kind,payload in rows:
                env['_spawn_job']('Resonance',jid,env['_durable_job'](kind,payload),replay_id=jid)
                ids[jid]=state['job_ids'][jid]
            with patch.object(pp,'_moonraker_gcode',side_effect=lambda script,**kw:sent.append(script) or True):
                with self.assertRaises(StopWorker):env['_job_worker']()
            for jid,_,payload in rows:
                result=reg.get(ids[jid]);self.assertEqual('succeeded',result['state'],result)
                path=Path(result['outputs'][0]);self.assertTrue(is_preview(str(path)+'.png.gcode'))
                self.assertIn('R2-RESONANCE-REPORT',path.read_text())
                self.assertTrue(any('shaper_best_'+payload['axis'] in script for script in sent))
            self.assertEqual([],db.queued())

    def test_result_receipt_recovers_and_retries_shaper_save(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();measure=Path(data)/'measure';measure.mkdir();make_csv(measure)
            persist(str(root),'resonance',settings(measure,'X'),'a'*32)
            db=DurableQueue(data);jid,_,snap=db.queued()[0]
            payload=pp._intake_payload('resonance',snap,str(root));db.upgrade_intake(jid,'resonance',payload)
            def run(fail):
                state,reg,msg,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_durable_job'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<resonance>','exec'),env)
                jid,kind,payload=db.queued()[0]
                env['_spawn_job']('Resonance',jid,env['_durable_job'](kind,payload),replay_id=jid)
                rid=state['job_ids'][jid];sent=[]
                with patch.object(pp,'_moonraker_gcode',side_effect=lambda script,**kw:sent.append(script) or not fail):
                    with self.assertRaises(StopWorker):env['_job_worker']()
                return reg.get(rid),sent
            first,_=run(True);self.assertEqual('retrying',first['state'],first)
            outputs=list((root/'Towers').glob('*-Resonance.gcode'));self.assertEqual(1,len(outputs))
            before=outputs[0].read_bytes()
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            with db._connect() as conn:conn.execute('UPDATE job_retries SET due=0 WHERE job_id=?',(jid,))
            with patch.object(pp,'make_resonance',side_effect=AssertionError('must recover receipt, not regenerate')):
                second,sent=run(False)
            self.assertEqual('succeeded',second['state'],second)
            self.assertTrue(any('shaper_best_x' in script for script in sent))
            self.assertEqual(before,outputs[0].read_bytes())
            self.assertEqual(1,len(list((root/'Towers').glob('*-Resonance.gcode'))))
            self.assertEqual([],db.queued())

    def test_snapshot_retry_keeps_copy_after_original_removed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();measure=Path(d)/'measurement';measure.mkdir();make_csv(measure)
            vals=settings(measure,'X');persist(str(root),'resonance',vals,'a'*32)
            next(measure.glob('*.csv')).unlink()
            persist(str(root),'resonance',vals,'a'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            self.assertEqual(1,len(db.queued()))

    def test_nonfinite_psd_and_invalid_frequency_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);make_csv(root);csv=next(root.glob('*.csv'))
            lines=csv.read_text().splitlines();parts=lines[2].split(',');parts[4]='nan';lines[2]=','.join(parts)
            csv.write_text('\n'.join(lines)+'\n')
            with self.assertRaisesRegex(ValueError,'invalid resonance frequency or PSD'):
                pp.make_resonance(axes=['x'],csv_dirs=[d],out_dir=d)

    def test_corrupted_frozen_source_fails_before_generation(self):
        from r2_queue_intake import resolve_snapshot
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();measure=Path(d)/'measure';measure.mkdir();make_csv(measure)
            persist(str(root),'resonance',settings(measure,'X'),'a'*32)
            db=DurableQueue(d);self.addCleanup(db.close);_,_,snap=db.queued()[0]
            ref=json.loads(snap['values']['reso_sources_json'])['axes']['x']['ref']
            Path(resolve_snapshot(str(root),ref)).write_text('broken')
            with self.assertRaisesRegex(ValueError,'saved resonance CSV changed'):
                pp._intake_payload('resonance',snap,str(root))

    def test_missing_axis_is_explicit(self):
        with tempfile.TemporaryDirectory() as d, patch('r2_queue_intake._find_resonance_source',return_value=None):
            root=Path(d)/'gcodes';root.mkdir()
            with self.assertRaisesRegex(ValueError,'no Y resonance CSV'):
                persist(str(root),'resonance',settings(d,'Y'),'a'*32)

    def test_real_macro_dispatches_both_axes_as_separate_queued_requests(self):
        from test_queue_intake import IntakeTests
        class Obj:
            def __init__(self, getter): self.getter = getter
            def get_status(self, now): return self.getter()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'gcodes'; root.mkdir()
            rig, intake = IntakeTests().rig(root)
            config = {'settings': {'printer': {'square_corner_velocity': 4},
                                   'extruder': {'nozzle_diameter': .4},
                                   'resonance_tester': {'save_path': d}}}
            class Printer:
                def lookup_object(self, name, default=None):
                    if name == 'configfile': return Obj(lambda: config)
                    if name == 'save_variables':
                        return Obj(lambda: {'variables': rig.p['save_variables']['variables']})
                    return default
            intake.printer = Printer()
            rig.cmd('RESONANCE_DIAGRAM AXIS=BOTH MODE=PLOT OUT=PREVIEW')
            self.assertEqual(2, intake.pending.qsize())
            requests = [intake.pending.get_nowait() for _ in range(2)]
            self.assertEqual(['resonance', 'resonance'], [r[1] for r in requests])
            self.assertEqual(['X', 'Y'], [r[2]['reso_axis'] for r in requests])
            self.assertEqual(['PLOT', 'PLOT'], [r[2]['reso_mode'] for r in requests])
            self.assertNotEqual(requests[0][3], requests[1][3])
            self.assertEqual(0, rig.p['save_variables']['variables']['gen_out'])

    def test_command_captures_live_settings(self):
        class Obj:
            def __init__(self,data):self.data=data
            def get_status(self,now):return self.data
        vars={'material':'PETG','plot_speed':25};config={'settings':{'printer':{'square_corner_velocity':4},'extruder':{'nozzle_diameter':.4},'resonance_tester':{'save_path':'/tmp'}}}
        objects={'save_variables':Obj({'variables':vars}),'configfile':Obj(config)}
        class Printer:
            def lookup_object(self,name,default=None):return objects.get(name,default)
        class Cmd:
            def get(self,name,default=None):return {'KIND':'resonance','AXIS':'X','MODE':'PLOT'}.get(name,default)
            def respond_info(self,msg):pass
        q=object.__new__(QueueIntake);q.root='/tmp/gcodes';q.pending=queue.Queue();q.printer=Printer();q.reactor=SimpleNamespace(monotonic=lambda:0)
        q.cmd_submit(Cmd());_,kind,value,_=q.pending.get_nowait()
        self.assertEqual('resonance',kind);self.assertEqual(4.,value['reso_scv']);self.assertEqual('PETG',value['material'])
        self.assertEqual(.4,json.loads(value['r2_machine_snapshot'])['nozzle'])

if __name__=='__main__':unittest.main()
