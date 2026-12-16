"""Large parts lists are frozen per job rather than rejected at 64 KiB."""
import ast,copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_catalog_service as service
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_catalog_preparation_queue import SETTINGS
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS


class LargeCatalogSnapshot(unittest.TestCase):
    def basket(self,n=1500):
        return [dict(id='part%d'%i,color=str(i%8),quantity=1,data={'part_num':'part%d'%i,'label':'x'*40}) for i in range(n)]

    def accept(self,root,cat,jid,action='gcode'):
        rows=self.basket();token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
        values=dict(action=action,snapshot=token,count=1,settings=json.dumps(SETTINGS))
        intake.persist(str(root),'catalogplan',values,jid)
        return rows,token,values

    def test_large_basket_is_owned_and_survives_source_change_and_restart(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'catalog')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'catalog';cat.mkdir();jid='a'*32
            rows,token,values=self.accept(root,cat,jid)
            db=DurableQueue(data);self.addCleanup(db.close)
            payload=db.queued()[0][2];self.assertNotIn('rows',payload)
            saved=Path(intake.resolve_snapshot(str(root),payload['rows_source']['ref']))
            self.assertNotEqual(saved.stat().st_ino,(cat/'snapshots'/(token+'.json')).stat().st_ino)
            # Same request ID and bytes are safe to repeat before dispatch.
            intake.persist(str(root),'catalogplan',values,jid)
            (cat/'snapshots'/(token+'.json')).write_text('changed after acceptance')
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            jid,kind,payload=db.queued()[0]
            self.assertEqual(rows,intake.load_catalog_rows(str(root),payload['rows_source'],jid))
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<large catalog>','exec'),env)
            output=root/'plan.json';seen=[]
            def plan(request,settings,tick):
                seen.extend(request);output.write_text('{}');return [str(output)]
            env['_submit_large_strict_plan']=plan
            env['_spawn_job']('Catalog','one',env['_durable_job'](kind,payload),replay_id=jid)
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual(rows,seen);self.assertFalse(saved.exists());self.assertEqual([],db.queued())

    def test_large_practical_basket_is_frozen_and_cancel_cleans_only_its_copy(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'catalog')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'catalog';cat.mkdir()
            rows,token,_=self.accept(root,cat,'b'*32,'practical')
            db=DurableQueue(data);self.addCleanup(db.close);jid,_,payload=db.queued()[0]
            saved=Path(intake.resolve_snapshot(str(root),payload['rows_source']['ref']))
            self.assertEqual(rows,intake.load_catalog_rows(str(root),payload['rows_source'],jid))
            db.transition(jid,'queued','cancelled')
            self.assertFalse(saved.exists());self.assertTrue((cat/'snapshots'/(token+'.json')).is_file())

    def test_tampered_or_other_job_snapshot_never_used(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'catalog')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'catalog';cat.mkdir()
            self.accept(root,cat,'c'*32);db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,payload=db.queued()[0]
            with self.assertRaisesRegex(ValueError,'another job'):
                intake.load_catalog_rows(str(root),payload['rows_source'],'d'*32)
            Path(intake.resolve_snapshot(str(root),payload['rows_source']['ref'])).write_text('changed')
            with self.assertRaisesRegex(ValueError,'changed'):
                intake.load_catalog_rows(str(root),payload['rows_source'],jid)

    def test_rejection_cleans_new_snapshot_but_not_existing_job(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'catalog')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'catalog';cat.mkdir()
            q=DurableQueue(data);self.addCleanup(q.close)
            with patch.object(intake,'MAX_PENDING',0):
                with self.assertRaisesRegex(ValueError,'queue full'):self.accept(root,cat,'e'*32)
            self.assertFalse((Path(data)/'.r2-queue-inputs'/('e'*32)).exists())
            rows,token,values=self.accept(root,cat,'f'*32)
            other=service.put_token(cat,'snapshots',{'domain':'bricks','parts':self.basket(1600)})
            with self.assertRaises(ValueError):intake.persist(str(root),'catalogplan',dict(values,snapshot=other),'f'*32)
            saved=q.queued()[0][2]['rows_source']
            self.assertEqual(rows,intake.load_catalog_rows(str(root),saved,'f'*32))
