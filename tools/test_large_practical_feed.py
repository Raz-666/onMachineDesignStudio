"""Large practical/Botanical-style baskets progress as independent jobs."""
import ast,copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_catalog
import r2_catalog_service as service
import r2_practical as practical
import r2_queue_intake as intake
from r2_catalog import CatalogError
from r2_durable_queue import DurableQueue
from test_bricks_plate_jobs import mesh
from test_catalog_preparation_queue import SETTINGS
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS


class LargePracticalFeed(unittest.TestCase):
    def env(self,root,db):
        state,reg,msg,env=QueueLifecycle().make_queue(root)
        state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        names=('_submit_large_strict_plan','_feed_large_strict','_submit_brick_plates','_durable_job')
        nodes=[copy.deepcopy(FUNCTIONS[n]) for n in names]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<practical feed>','exec'),env)
        return state,reg,msg,env

    def run_one(self,state,reg,env,record):
        jid,kind,payload=record;key='x'+jid
        env['_spawn_job']('Catalog',key,env['_durable_job'](kind,payload),replay_id=jid)
        rid=state['job_ids'][key]
        with self.assertRaises(StopWorker):env['_job_worker']()
        return reg.get(rid)

    def test_unreachable_part_does_not_block_later_available_practical_plates(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='remote',color='2',quantity=1,data={'part_num':'remote'}),
                  dict(id='fixture',color='4',quantity=1000,data={'part_num':'fixture'})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='practical',snapshot=token,count=1,settings=json.dumps(SETTINGS),ram_mb=300),'e'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            def load(http,row,tick):
                if row['id']=='remote':raise CatalogError('Catalogue network failed - old cache retained')
                return mesh(),{'kind':'fixture'}
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',side_effect=load):
                parent=self.run_one(state,reg,env,db.queued()[0]);self.assertEqual('succeeded',parent['state'],parent)
                plan=Path(parent['outputs'][0]);self.assertEqual('BricksPractical',plan.parent.parent.name)
                feeder=db.queued()[0];self.assertEqual('practicalfeed',feeder[2]['action'])
                original=db.transition
                def power(jid,src,dst,detail=''):
                    if jid==feeder[0] and dst=='completed':raise OSError('power loss')
                    return original(jid,src,dst,detail)
                with patch.object(db,'transition',side_effect=power):self.run_one(state,reg,env,feeder)
                db.close();db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
                first=next(x for x in db.queued() if x[2]['action']=='practical')
                retry=self.run_one(state,reg,env,first);self.assertEqual('retrying',retry['state'])
                next_feed=next(x for x in db.queued() if x[2]['action']=='practicalfeed')
                self.run_one(state,reg,env,next_feed)
                available=next(x for x in db.queued() if x[2]['action']=='practical')
                result=self.run_one(state,reg,env,available)
            self.assertEqual('succeeded',result['state'],result)
            plates=[x for x in db.queued() if x[1]=='bricksplate']
            self.assertGreater(len(plates),1)
            self.assertTrue(all(x[2]['ram_min_mb']==300 for x in plates))
            doc=json.loads(plan.read_text());self.assertEqual('WAITING',doc['pending_parts'][0]['status'])
            self.assertEqual('PLANNED',doc['pending_parts'][1]['status']);self.assertEqual([],doc['missing_parts'])
            self.assertEqual(1,db.retry_waiting())
            def emit(src,payload,directory,tick):
                dest=root/'BricksPractical'/('Batch-'+payload['batch'])/(payload['plate_name']+'.gcode')
                dest.write_text('G90\nM83\nG1 X1 Y1 E0.1\n');return [str(dest)],{}
            with patch.object(practical,'build_plate',side_effect=emit):
                finished=self.run_one(state,reg,env,plates[0])
            self.assertEqual('succeeded',finished['state'],finished)
            doc=json.loads(plan.read_text())
            self.assertEqual(len(plates[0][2]['instances']),sum(x['quantity'] for x in doc['pending_parts'][1]['finished_plates']))
            intake.cancel_saved(str(root))
            doc=json.loads(plan.read_text())
            self.assertEqual('CANCELLED',doc['pending_parts'][0]['status'])
            self.assertTrue(all(x['status']=='CANCELLED' for x in doc['pending_parts'][2:]))
            self.assertEqual([],doc['missing_parts'])

    def test_feed_rejects_wrong_mode_and_unsafe_folder(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=self.env(root,db)
            with self.assertRaises(ValueError):env['_feed_large_strict'](dict(action='practicalfeed',plan='Teileplan-'+'a'*32,cursor=0,feed_sha256='a'*64),lambda:None)

class FeedCapacity(unittest.TestCase):
    def test_feeders_do_not_consume_normal_quota_but_normal_quota_remains_bounded(self):
        import time
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            feed=json.dumps({'schema':1,'data':{'action':'practicalfeed','cursor':0}})
            with db._connect() as conn:
                conn.executemany("INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?, 'catalogplan', ?, 'queued', ?, ?)",
                    [(format(i,'032x'),feed,time.time(),time.time()) for i in range(1100)])
                self.assertEqual(0,intake.normal_pending_count(conn))
            db.enqueue('scale',{})
            with db._connect() as conn:
                normal=json.dumps({'schema':1,'data':{'action':'practical'}})
                conn.executemany("INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?, 'catalogplan', ?, 'queued', ?, ?)",
                    [(format(i+2000,'032x'),normal,time.time(),time.time()) for i in range(999)])
                self.assertEqual(1000,intake.normal_pending_count(conn))
            with self.assertRaises(ValueError):db.enqueue('scale',{})
            with self.assertRaises(ValueError):db.enqueue_plate_batch([('f'*32,{})])
