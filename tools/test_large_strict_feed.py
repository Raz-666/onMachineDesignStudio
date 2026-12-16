"""Large catalog sets feed independent plate jobs without blocking on one source."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box
import r2_catalog
import r2_catalog_service as service
import r2_queue_intake as intake
from r2_catalog import CatalogError
from r2_durable_queue import DurableQueue
from test_catalog_preparation_queue import SETTINGS
from test_release49_bricks_gcode import prism,source
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class LargeStrictFeed(unittest.TestCase):
    def env(self,root,db):
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        names=('_submit_large_strict_plan','_feed_large_strict','_submit_strict_source_plates','_durable_job')
        nodes=[copy.deepcopy(FUNCTIONS[n]) for n in names]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<large strict>','exec'),env)
        return state,reg,msg,env

    def run_one(self,state,reg,env,record,patches=None):
        jid,kind,payload=record;key='x'+jid
        env['_spawn_job']('Catalog',key,env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids'][key]
        with self.assertRaises(StopWorker):env['_job_worker']()
        return reg.get(rid)

    def test_large_set_feeds_frozen_plates_and_recovers_feeder_commit(self):
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='fixture',color='4',quantity=1001,data={'part_num':'fixture'})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='gcode',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'a'*32)
            db=DurableQueue(data);state,reg,msg,env=self.env(root,db)
            fake=source(prism(box(0,0,8,8)))
            with patch.object(r2_catalog,'HTTP',return_value=fake):
                parent=self.run_one(state,reg,env,db.queued()[0])
            self.assertEqual('succeeded',parent['state'],parent)
            plan=Path(parent['outputs'][0]);doc=json.loads(plan.read_text())
            self.assertEqual(1001,doc['requested_instances']);self.assertEqual(8,len(doc['pending_parts']))
            feeder=db.queued()[0];self.assertEqual('strictfeed',feeder[2]['action'])
            actual=db.transition
            def power(jid,src,dst,detail=''):
                if jid==feeder[0] and dst=='completed':raise OSError('power loss')
                return actual(jid,src,dst,detail)
            with patch.object(db,'transition',side_effect=power):self.run_one(state,reg,env,feeder)
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            queued=db.queued();self.assertEqual(8,len(queued))
            self.assertEqual({'gcode'},{p['action'] for _,_,p in queued})
            state,reg,msg,env=self.env(root,db)
            chunk=next(x for x in queued if x[2]['action']=='gcode')
            self.assertEqual(128,chunk[2]['rows'][0]['quantity'])
            with patch.object(r2_catalog,'HTTP',return_value=fake):result=self.run_one(state,reg,env,chunk)
            self.assertEqual('succeeded',result['state'],result)
            plates=[x for x in db.queued() if x[1]=='strictsource']
            self.assertEqual(128,len(plates));self.assertEqual(128,len({p['source_copy'] for _,_,p in plates}))
            doc=json.loads(plan.read_text());self.assertEqual('PLANNED',doc['pending_parts'][0]['status'])
            self.assertEqual(0,sum(x.get('finished_quantity',0) for x in doc['plates']))
            finished=self.run_one(state,reg,env,plates[0]);self.assertEqual('succeeded',finished['state'],finished)
            doc=json.loads(plan.read_text())
            self.assertEqual(1,sum(x['quantity'] for x in doc['pending_parts'][0]['finished_plates']))
            self.assertGreaterEqual(intake.cancel_saved(str(root))[0],128)
            doc=json.loads(plan.read_text())
            self.assertTrue(all(p['status']=='CANCELLED' for p in doc['pending_parts'][1:]))
            self.assertEqual(127,len(doc['pending_parts'][0]['failed_plates']))

    def test_feed_capacity_ignores_delayed_catalog_planners(self):
        with tempfile.TemporaryDirectory() as data:
            db=DurableQueue(data);self.addCleanup(db.close);db.MAX_PENDING=3
            jid=db.enqueue('shape',{});db.transition(jid,'queued','running')
            requests=[('a'*32,{'action':'gcode'}),('b'*32,{'action':'strictfeed'})]
            db.enqueue_plate_batch([],kind='strictsource',parent_id=jid,deferred=requests,feed_mode=True)
            db.transition(jid,'running','completed')
            db.transition('a'*32,'queued','running')
            db.enqueue_plate_batch([('c'*32,{}),('d'*32,{})],kind='strictsource',parent_id='a'*32,feed_mode=True)
            self.assertEqual(3,len(db.queued()))

    def test_unreachable_first_part_does_not_block_later_available_part(self):
        import r2_frozen_catalog as frozen
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='remote',color='2',quantity=1,data={'part_num':'remote'}),
                  dict(id='fixture',color='4',quantity=1000,data={'part_num':'fixture'})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='gcode',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'e'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            fake=source(prism(box(0,0,8,8)));actual=frozen.capture_part
            def capture(http,row,settings,tick):
                if row['id']=='remote':raise CatalogError('Catalogue network failed - old cache retained')
                return actual(http,row,settings,tick)
            with patch.object(r2_catalog,'HTTP',return_value=fake),patch.object(frozen,'capture_part',side_effect=capture):
                parent=self.run_one(state,reg,env,db.queued()[0]);plan=Path(parent['outputs'][0])
                self.run_one(state,reg,env,db.queued()[0])
                first=next(x for x in db.queued() if x[2]['action']=='gcode')
                retry=self.run_one(state,reg,env,first);self.assertEqual('retrying',retry['state'])
                next_part=next(x for x in db.queued() if x[2]['action']=='gcode')
                ready=self.run_one(state,reg,env,next_part)
            self.assertEqual('succeeded',ready['state'],ready)
            self.assertEqual(128,len([x for x in db.queued() if x[1]=='strictsource']))
            doc=json.loads(plan.read_text());self.assertEqual('WAITING',doc['pending_parts'][0]['status'])
            self.assertEqual('PLANNED',doc['pending_parts'][1]['status']);self.assertEqual(1,db.retry_waiting())

    def test_multiple_feed_pages_survive_restart_and_cancel_remaining_positions(self):
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='part%d'%i,color='1',quantity=1,data={'part_num':'part%d'%i}) for i in range(40)]
            rows.append(dict(id='bulk',color='1',quantity=1000,data={'part_num':'bulk'}))
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='gcode',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'9'*32)
            db=DurableQueue(data);state,reg,msg,env=self.env(root,db)
            parent=self.run_one(state,reg,env,db.queued()[0]);plan=Path(parent['outputs'][0])
            self.assertEqual((1040,0),db.unfed_parts())
            self.run_one(state,reg,env,db.queued()[0])
            self.assertEqual((1024,0),db.unfed_parts())
            queued=db.queued();first=[x for x in queued if x[2]['action']=='gcode']
            feeder=next(x for x in queued if x[2]['action']=='strictfeed')
            self.assertEqual(16,len(first));self.assertEqual(16,feeder[2]['cursor'])
            db.close();db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            self.run_one(state,reg,env,feeder)
            queued=db.queued();chunks=[x for x in queued if x[2]['action']=='gcode']
            self.assertEqual(32,len(chunks));self.assertEqual(32,len({x[0] for x in chunks}))
            feeder=next(x for x in queued if x[2]['action']=='strictfeed')
            self.assertEqual(32,feeder[2]['cursor'])
            self.assertEqual((1008,0),db.unfed_parts())
            intake.cancel_saved(str(root))
            self.assertEqual((0,0),db.unfed_parts())
            doc=json.loads(plan.read_text())
            self.assertTrue(all(x['status']=='CANCELLED' for x in doc['pending_parts']))
            self.assertEqual([],doc['missing_parts'])

    def test_small_basket_large_remote_row_keeps_deferred_copy(self):
        import r2_frozen_catalog as frozen
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            row=dict(id='remote',color='2',quantity=1,data={'part_num':'remote','metadata':'z'*80000})
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':[row]})
            intake.persist(str(root),'catalogplan',dict(action='gcode',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'7'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            with patch.object(frozen,'capture_part',side_effect=CatalogError('Catalogue network failed - old cache retained')):
                result=self.run_one(state,reg,env,db.queued()[0])
            self.assertEqual('succeeded',result['state'],result)
            with db._connect() as conn:
                jid,text=conn.execute("SELECT id,payload FROM jobs WHERE kind='catalogplan' AND state='queued'").fetchone()
            payload=json.loads(text)['data'];saved=Path(intake.resolve_snapshot(str(root),payload['rows_source']['ref']))
            self.assertEqual([row],intake.load_catalog_rows(str(root),payload['rows_source'],jid))
            intake.cancel_saved(str(root));self.assertFalse(saved.exists())
