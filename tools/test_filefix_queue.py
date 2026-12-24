"""Queue all FIX_FILE tools with owned sources; no original mutation."""
import ast,copy,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class FileFixQueueTests(unittest.TestCase):
    def test_eight_fixes_are_separate_in_held_dialog_after_source_replacement(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'sub').mkdir();source=root/'sub'/'part.gcode'
            original='G90\nM83\nG0 X0 Y0 Z.2 F5000\n;TYPE:Wall outer\nG1 X10 Y0 E.5 F1000\nG0 X20 Y10 F5000\nG1 E-1 F2400\nG1 E1 F2400\nG1 X32 Y10 E.1 F1000\nPRINT_END\n'
            source.write_text(original)
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True);rig.register('NOTIFY',lambda c:None,extended=True);rig.register('_SOUND_LIB',lambda c:None,extended=True)
            sv=rig.p['save_variables']['variables'];sv['preview_file']='sub/part.gcode';rig.p['gcode_macro _STATE']['mode']='waiting'
            commands=['RETRACT','VOL','FLOWCAP CAP=0.5','TRAVEL SPEED=120 ACCEL=8000','TRAVELACC ACCEL=5000','SEGMENTS','QUALITY','SPEED']
            for c in commands:rig.cmd('FIX_FILE WHAT='+c)
            reqs=[q.pending.get_nowait() for _ in commands]
            self.assertEqual(['RETRACT','VOL','FLOWCAP','TRAVEL','TRAVELACC','SEGMENTS','QUALITY','SPEED'],[r[2]['filefix_what'] for r in reqs])
            for req in reqs:intake.persist(*req)
            source.write_text('replacement');db=DurableQueue(data)
            for jid,_,snapshot in db.queued():db.upgrade_intake(jid,'filefix',pp._intake_payload('filefix',snapshot,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('Fix',str(i),env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][str(i)])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            self.assertEqual('replacement',source.read_text())
            self.assertEqual(8,len({r['outputs'][0] for r in records}))
            ret=Path(records[0]['outputs'][0]).read_text()
            capped=Path(records[2]['outputs'][0]).read_text()
            self.assertIn('G10',ret);self.assertIn('G11',ret)
            self.assertIn('R2-FLOWCAP',capped)
            self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in records))
            self.assertEqual(8,sum('_SELECT_FILE FILE=' in m for m in msg))
            self.assertFalse(list(root.rglob('.r2fix-*')))
            self.assertEqual('sub/part.gcode',sv['preview_file'])

    def test_chain_filefix_feeds_next_tool_without_intermediate_publication(self):
        import toolchain_steps
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();source=root/'part.gcode'
            source.write_text('G90\nM83\nG0 X0 Y0 Z.2 F5000\nG1 X10 Y0 E.5 F1000\nG1 E-1 F2400\nG1 E1 F2400\nG1 X20 Y10 E.5 F1000\nPRINT_END\n')
            r,q=IntakeTests().rig(root);r.register('_PACE',lambda c:None,extended=True)
            r.p['save_variables']['variables'].update(preview_file=source.name,toolchain_chain='filefix:what=RETRACT,cap=12,speed=0,accel=8000|twist:deg=15')
            r.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait());source.unlink()
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snapshot=db.queued()[0];payload=pp._intake_payload('toolchain',snapshot,str(root));db.upgrade_intake(jid,'toolchain',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('Toolchain','chain',env['_durable_job']('toolchain',payload),replay_id=jid);rid=state['job_ids']['chain']
            original=pp._meta_finalize;seen=[]
            def trace(path,*a,**kw):seen.append(str(path));return original(path,*a,**kw)
            with patch.object(pp,'_meta_finalize',side_effect=trace):
                with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(rid);self.assertEqual('succeeded',record['state'],record)
            self.assertEqual(1,len(seen));self.assertEqual(1,sum('_SELECT_FILE FILE=' in m for m in msg))
            result=Path(record['outputs'][0]).read_text();self.assertIn('G10',result);self.assertIn('G11',result)
            self.assertFalse(list(root.rglob('.r2chain-*')))

if __name__=='__main__':unittest.main()
