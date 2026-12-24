"""Durable botanical requests through actual macro, journal and worker."""
import ast,copy,tempfile,unittest,json
from pathlib import Path
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class BotanicalsQueueTests(unittest.TestCase):
    def test_two_native_requests_survive_restart_without_autoselect(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();r,q=IntakeTests().rig(root)
            r.cmd('GEN_BOTANICALS MODE=NATIVE PLANT=rose QTY=1')
            r.cmd('GEN_BOTANICALS MODE=NATIVE PLANT=tulpe QTY=2')
            requests=[q.pending.get_nowait() for _ in range(2)]
            self.assertEqual(['rose','tulpe'],[x[2]['botanical_plant'] for x in requests])
            for req in requests:intake.persist(*req)
            db=DurableQueue(data)
            for jid,_,snap in db.queued():db.upgrade_intake(jid,'botanicals',pp._intake_payload('botanicals',snap,str(root)))
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('Botanicals',str(i),env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][str(i)])
            with self.assertRaises(StopWorker):env['_job_worker']()
            results=[reg.get(jid) for jid in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in results),results)
            kits=[json.loads(Path(r['outputs'][0]).read_text()) for r in results]
            self.assertEqual(['rose','tulpe'],[k['plant'] for k in kits])
            self.assertTrue(all(not k['print_ready'] for k in kits))
            self.assertFalse(any('_SELECT_FILE' in m for m in msg))
            self.assertTrue(all(Path(p).is_file() for r in results for p in r['outputs']))

if __name__=='__main__':unittest.main()

class FrozenBotanicalIntake(unittest.TestCase):
    def test_repeated_acceptance_retains_original_bom_after_catalogue_update(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            values={'botanical_plant':'rose','botanical_posture':'gerade','botanical_quantity':1,'botanical_export_mode':'PARTS'}
            ident='f'*32
            intake.persist(str(root),'botanicals',values,ident)
            with patch.object(intake,'_freeze_botanical_bom',side_effect=AssertionError('catalogue must not be read again')):
                self.assertEqual(ident,intake.persist(str(root),'botanicals',values,ident))
                with self.assertRaises(ValueError):intake.persist(str(root),'botanicals',dict(values,botanical_quantity=2),ident)
            db=DurableQueue(d);self.addCleanup(db.close)
            self.assertIn('botanical_bom_json',db.queued()[0][2]['values'])
