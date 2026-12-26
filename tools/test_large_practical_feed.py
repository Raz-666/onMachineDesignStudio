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
                available=next(x for x in db.queued() if x[2]['action']=='practical')
                result=self.run_one(state,reg,env,available)
            self.assertEqual('succeeded',result['state'],result)
            plates=[x for x in db.queued() if x[1]=='bricksplate']
            self.assertGreater(len(plates),1)
            self.assertTrue(all(x[2]['ram_min_mb']==300 for x in plates))
            doc=json.loads(plan.read_text());self.assertEqual('WAITING',doc['pending_parts'][0]['status'])
            self.assertEqual('PLANNED',doc['pending_parts'][1]['status']);self.assertEqual([],doc['missing_parts'])
            self.assertEqual(1,db.retry_waiting())
            def emit(src,payload,directory,tick,**kwargs):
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

    def test_all_missing_large_feed_finishes_one_empty_job(self):
        from r2_catalog import CatalogSourceMissing
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='missing',color='4',quantity=1000,data={'part_num':'missing'})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='practical',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'e'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            with patch.object(practical,'source_mesh',side_effect=CatalogSourceMissing('source absent')):
                parent=self.run_one(state,reg,env,db.queued()[0]);self.assertEqual('succeeded',parent['state'],parent)
                plan=Path(parent['outputs'][0]);self.assertFalse(list(plan.parent.glob('*.gcode')))
                feeder=self.run_one(state,reg,env,db.queued()[0]);self.assertEqual('succeeded',feeder['state'],feeder)
                for child in list(db.queued()):
                    result=self.run_one(state,reg,env,child);self.assertEqual('succeeded',result['state'],result)
            doc=json.loads(plan.read_text())
            self.assertEqual(1000,sum(item['quantity'] for item in doc['missing_parts']))
            self.assertTrue(all(item['status']=='MISSING' for item in doc['pending_parts']))
            self.assertTrue(doc['empty_job']);self.assertFalse(doc['autostart'])
            self.assertEqual([plan.parent/'Bricks-Empty.gcode'],list(plan.parent.glob('*.gcode')))
            self.assertFalse(db.queued())

    def test_large_unknown_inventory_counts_sets_not_known_parts(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            marker=dict(id='SET-11515-1',color='0',quantity=1000,data=dict(part_num='SET-11515-1',source_set='11515-1',inventory_unavailable=True))
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':[marker]})
            intake.persist(str(root),'catalogplan',dict(action='practical',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'e'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            parent=self.run_one(state,reg,env,db.queued()[0]);self.assertEqual('succeeded',parent['state'],parent)
            plan=Path(parent['outputs'][0]);doc=json.loads(plan.read_text())
            self.assertEqual(1000,doc['unknown_inventory_sets']);self.assertTrue(doc['requested_count_is_mixed_units'])
            self.assertEqual('succeeded',self.run_one(state,reg,env,db.queued()[0])['state'])
            for child in list(db.queued()):
                result=self.run_one(state,reg,env,child);self.assertEqual('succeeded',result['state'],result)
                self.assertEqual(1000,json.loads(plan.read_text())['unknown_inventory_sets'])
            doc=json.loads(plan.read_text());self.assertTrue(doc['empty_job'])
            self.assertTrue(all(x['quantity_unit']=='sets' for x in doc['missing_parts']))
            self.assertTrue((plan.parent/doc['empty_gcode']).is_file())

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

class FeedDisplay(unittest.TestCase):
    def test_retained_invalid_saved_jobs_are_counted_and_labelled(self):
        import threading
        import r2_postproc as pp
        state=dict(lock=threading.Lock(),queue=[('Plate 1',)],durable_invalid_ready=2)
        commands=[]
        with patch.object(pp,'_JOB_STATE',state),patch.object(pp,'_GENQ_PUSHED',[None]),patch.object(pp,'_GENQ_VIEW_PUSHED',[None]),patch.object(pp,'_genbusy_selfheal'),patch.object(pp,'_moonraker_gcode',side_effect=lambda s,**k:commands.append(s) or True):
            pp._genq_push()
        self.assertTrue(any('gen_queue_cnt VALUE=3' in x for x in commands))
        self.assertTrue(any('Defekte Auftraege: 2' in x and 'Plate 1' in x for x in commands))

    def test_unimported_parts_are_labelled_not_counted_as_plate_jobs(self):
        import threading
        import r2_postproc as pp
        state=dict(lock=threading.Lock(),queue=[('Plate 1',)],durable_unfed_parts=(1000,0))
        commands=[]
        with patch.object(pp,'_JOB_STATE',state),patch.object(pp,'_GENQ_PUSHED',[None]),patch.object(pp,'_GENQ_VIEW_PUSHED',[None]),patch.object(pp,'_genbusy_selfheal'),patch.object(pp,'_moonraker_gcode',side_effect=lambda s,**k:commands.append(s) or True):
            pp._genq_push()
        self.assertTrue(any('gen_queue_cnt VALUE=1' in x for x in commands))
        self.assertTrue(any('Bricks: 1000 Teile planen' in x and 'Plate 1' in x for x in commands))

    def test_old_and_committed_feeders_are_not_double_counted(self):
        import time
        with tempfile.TemporaryDirectory() as data:
            db=DurableQueue(data);self.addCleanup(db.close)
            def insert(jid,remaining=None):
                payload={'action':'strictfeed'}
                if remaining is not None:payload['remaining_parts']=remaining
                with db._connect() as conn:
                    conn.execute("INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,'catalogplan',?,'queued',?,?)",(jid,json.dumps({'schema':1,'data':payload}),time.time(),time.time()))
            insert('a'*32);insert('b'*32,250)
            self.assertEqual((250,1),db.unfed_parts())
            with db._connect() as conn:
                conn.execute('INSERT INTO plate_batches(parent_id,created) VALUES(?,?)',('b'*32,time.time()))
            self.assertEqual((0,1),db.unfed_parts())

class LargeDeferredRow(LargePracticalFeed):
    def test_large_row_gets_private_job_copy_and_retry_keeps_it(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='remote',color='2',quantity=1000,data={'part_num':'remote','metadata':'x'*80000})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='practical',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'d'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            parent=self.run_one(state,reg,env,db.queued()[0]);self.assertEqual('succeeded',parent['state'])
            feeder=db.queued()[0];self.run_one(state,reg,env,feeder)
            children=[x for x in db.queued() if x[2]['action']=='practical'];self.assertEqual(8,len(children))
            jid,_,payload=children[0]
            saved=Path(intake.resolve_snapshot(str(root),payload['rows_source']['ref']))
            self.assertEqual('x'*80000,intake.load_catalog_rows(str(root),payload['rows_source'],jid)[0]['data']['metadata'])
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',side_effect=CatalogError('Catalogue network failed - old cache retained')):
                result=self.run_one(state,reg,env,children[0])
            self.assertEqual('retrying',result['state']);self.assertTrue(saved.exists())
            intake.cancel_saved(str(root));self.assertFalse(saved.exists())

    def test_rejected_feeder_page_retries_and_discards_uncommitted_snapshots(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();cat=Path(data)/'cat';cat.mkdir()
            rows=[dict(id='remote',color='2',quantity=1000,data={'part_num':'remote','metadata':'x'*80000})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',dict(action='practical',snapshot=token,count=1,settings=json.dumps(SETTINGS)),'a'*32)
            db=DurableQueue(data);self.addCleanup(db.close);state,reg,msg,env=self.env(root,db)
            self.run_one(state,reg,env,db.queued()[0]);feeder=db.queued()[0]
            with patch.object(db,'enqueue_plate_batch',side_effect=ValueError('persistent generator queue full')):
                outcome=self.run_one(state,reg,env,feeder)
            self.assertEqual('retrying',outcome['state']);self.assertEqual(1,db.retry_waiting())
            base=Path(data)/'.r2-queue-inputs'
            self.assertFalse(base.exists() and any(base.iterdir()))
            with db._connect() as conn:
                conn.execute('UPDATE job_retries SET due=0 WHERE job_id=?',(feeder[0],))
            result=self.run_one(state,reg,env,db.queued()[0]);self.assertEqual('succeeded',result['state'])
            self.assertEqual(8,len([x for x in db.queued() if x[2]['action']=='practical']))
