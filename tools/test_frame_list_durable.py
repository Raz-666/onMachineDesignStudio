"""Frame-list plate captures its list and resumes through the durable worker."""
import ast, copy, json, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_queue_intake as intake
import r2_frame_plate as frame
import r2_postproc as pp
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class DurableFrameList(unittest.TestCase):
    def job(self,width=30):
        return frame.snapshot(dict(frame_w=width,frame_h=40,frame_depth=3,frame_border=5,frame_hang='OFF',frame_ironing=False),.4)
    def test_frozen_intake_restart_and_collision(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();cfg=Path(data)/'config';cfg.mkdir()
            (cfg/'printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            listfile=root/'.r2-frame-jobs.json'
            listfile.write_text(json.dumps({'schema':'r2-frame-jobs/1','jobs':[self.job(30)]}))
            r,q=IntakeTests().rig(root);q.gcode=r
            machine=json.dumps({'bed':[0,0,180,130],'nozzle':.4})
            with patch.object(intake,'snapshot_machine',return_value=machine),patch.object(r,'run_script_from_command',create=True) as pending:
                r.cmd('FRAME_LIST ACTION=build')
                pending.assert_called_once_with('SET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=pending VALUE=True')
            request=q.pending.get_nowait();self.assertEqual('framelist',request[1]);intake.persist(*request)
            listfile.write_text(json.dumps({'schema':'r2-frame-jobs/1','jobs':[self.job(70)]}))
            intake.persist(*request) # retry remains idempotent despite subsequent edits
            db=DurableQueue(data);jid,kind,snap=db.queued()[0];self.assertEqual('intake:framelist',kind)
            payload=pp._intake_payload('framelist',snap,str(root));self.assertEqual(30,payload['jobs'][0]['width'])
            db.upgrade_intake(jid,'framelist',payload);db.close();listfile.unlink()
            db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<frame list>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('Frame plate','saved',env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids']['saved']
            with self.assertRaises(StopWorker):env['_job_worker']()
            rec=reg.get(rid);self.assertEqual('succeeded',rec['state'],rec)
            output=Path(rec['outputs'][0]);self.assertTrue(output.is_file())
            self.assertIn('"width": 30.0',output.read_text());self.assertTrue(any('_SELECT_FILE' in m for m in messages))
            self.assertFalse(list(root.rglob('.r2framelist-*')))
    def test_published_receipt_is_recovered_without_regeneration(self):
        import r2_durable_output as output
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            payload={'source':'','revision':[],'jobs':[self.job()],
                     'machine':{'bed':[0,0,180,130],'nozzle':.4}}
            jid=db.enqueue('framelist',payload)
            stage=Path(data)/'staged';stage.write_text('G90\n');target=root/'ready.gcode'
            output.publish(str(root),jid,[(str(stage),str(target))]);stage.unlink()
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<recovery>','exec'),env)
            env['_spawn_job']('Frame plate','resume',env['_durable_job']('framelist',payload),replay_id=jid)
            rid=state['job_ids']['resume']
            with patch('r2_frame_plate.build',side_effect=AssertionError('must not regenerate')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertTrue(target.is_file());self.assertTrue(any('wiedergefunden' in x for x in msg))

    def test_two_plates_are_independent_and_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(Path(data)/'config').mkdir()
            (root/'.r2-frame-jobs.json').write_text(json.dumps({'schema':'r2-frame-jobs/1','jobs':[self.job()]}))
            values={'r2_machine_snapshot':json.dumps({'bed':[0,0,180,130],'nozzle':.4})}
            for jid in ('a'*32,'b'*32):intake.persist(str(root),'framelist',values,jid)
            db=DurableQueue(data);self.addCleanup(db.close)
            for jid,_,snapshot in db.queued():db.upgrade_intake(jid,'framelist',pp._intake_payload('framelist',snapshot,str(root)))
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<frames>','exec'),env)
            ids=[]
            for jid,kind,payload in db.queued():
                env['_spawn_job']('Frame plate',jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            results=[reg.get(i) for i in ids];self.assertTrue(all(x['state']=='succeeded' for x in results),results)
            paths=[Path(x['outputs'][0]) for x in results]
            self.assertEqual(2,len(set(paths)));self.assertTrue(all(p.is_file() for p in paths))
            self.assertIn('B.gcode',paths[1].name)
            from r2_preview_data import is_preview
            for path in paths:
                image=Path(str(path)+'.png.gcode')
                self.assertTrue(image.exists(),image);self.assertTrue(is_preview(image))
                self.assertIn('; thumbnail begin 128x128',path.read_text())
                from gcode_meta import finalize
                self.assertEqual('same',finalize(str(path),force_generated=True))
            self.assertTrue(all(len(x['outputs'])==1 for x in results))
            self.assertFalse(any('.png.gcode' in message and '_SELECT_FILE' in message for message in msg))

    def test_clearing_queue_cancels_saved_frame_plate(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            (root/'.r2-frame-jobs.json').write_text(json.dumps({'schema':'r2-frame-jobs/1','jobs':[self.job()]}))
            intake.persist(str(root),'framelist',{'r2_machine_snapshot':json.dumps({'bed':[0,0,180,130],'nozzle':.4})},'c'*32)
            count,_=intake.cancel_saved(str(root));self.assertEqual(1,count)
            db=DurableQueue(data);self.addCleanup(db.close);self.assertFalse(db.queued());self.assertFalse(list(root.rglob('*.gcode')))

    def test_bad_missing_and_symlink_are_not_accepted(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();jid='a'*32
            values={'r2_machine_snapshot':json.dumps({'bed':[0,0,180,130],'nozzle':.4})}
            with self.assertRaisesRegex(ValueError,'empty'):intake.persist(str(root),'framelist',values,jid)
            foreign=root/'foreign';foreign.write_text('{}');(root/'.r2-frame-jobs.json').symlink_to(foreign)
            with self.assertRaises(OSError):intake.persist(str(root),'framelist',values,jid)
            db=DurableQueue(data);self.addCleanup(db.close);self.assertEqual([],db.queued())
