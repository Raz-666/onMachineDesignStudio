"""Available parts are queued while a remote part waits for automatic retry."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box
import r2_practical as practical
import r2_frozen_catalog as frozen
import r2_catalog
from r2_catalog import CatalogError, CatalogSourceMissing
from r2_durable_queue import DurableQueue
from test_release49_bricks_gcode import prism,source,basket,settings
from test_bricks_plate_jobs import mesh
from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS,StopWorker

class PartialRemote(unittest.TestCase):
    def env(self,root,db,names):
        state,reg,msg,env=QueueLifecycle().make_queue(root)
        state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        nodes=[copy.deepcopy(FUNCTIONS[n]) for n in names]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<partial>','exec'),env)
        return state,reg,msg,env

    def test_strict_available_is_queued_and_pending_retries_then_updates_plan(self):
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=self.env(root,db,('_submit_strict_source_plates','_durable_job'))
            rows=basket(1)+[dict(id='3002',color='4',quantity=2,data={'part_num':'3002'})]
            fake=source(prism(box(0,0,8,8)));actual=frozen.capture_part
            def capture(http,row,config,tick):
                if row['id']=='3002':raise CatalogError('Catalogue network failed - old cache retained')
                return actual(http,row,config,tick)
            with patch.object(frozen,'capture_part',side_effect=capture):
                manifest=Path(env['_submit_strict_source_plates'](fake,rows,settings(),lambda:None)[0])
            doc=json.loads(manifest.read_text());self.assertEqual(1,len(doc['plates']))
            self.assertEqual(('3002',2,'WAITING'),tuple(doc['pending_parts'][0][x] for x in ('part','quantity','status')))
            self.assertEqual('strictsource',db.queued()[0][1]);self.assertEqual(1,db.retry_waiting())
            import r2_queue_intake as intake
            self.assertTrue(intake.catalog_page(str(root),manifest.parent.name,'pending',0)[2][0][1].startswith('Netz 2x 3002'))
            # Available plate can finish independently of the remote part.
            jid,kind,payload=db.queued()[0];env['_spawn_job']('available','a',env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids']['a']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertEqual(1,json.loads(manifest.read_text())['plates'][0]['finished_quantity'])
            self.assertTrue(any(str(x).endswith('.gcode') and Path(x).is_file() for x in reg.get(rid)['outputs']))
            # Remote comes back, no user re-submission; use the real captured fixture.
            with db._connect() as sql:sql.execute('UPDATE job_retries SET due=0')
            jid,kind,payload=db.queued()[0]
            import lego_rebrickable_ldraw_catalog as lego
            fake.pages[lego.BASE+'parts/3002/']={'external_ids':{'LDraw':['3002']}}
            fake.files['https://library.ldraw.org/library/official/parts/3002.dat']=fake.files['https://library.ldraw.org/library/official/parts/fixture.dat']
            env['_spawn_job']('nachholen','b',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['b']
            with patch.object(r2_catalog,'HTTP',return_value=fake):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            self.assertEqual('PLANNED',json.loads(manifest.read_text())['pending_parts'][0]['status'])
            children=db.queued();self.assertEqual(2,len(children))
            ids=[]
            for jid,kind,payload in children:
                env['_spawn_job']('plate',jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual(['succeeded','succeeded'],[reg.get(i)['state'] for i in ids])
            doc=json.loads(manifest.read_text())
            self.assertEqual(2,sum(p['quantity'] for p in doc['pending_parts'][0]['finished_plates']))
            self.assertTrue(any('READY=3 TOTAL=3' in script for script in msg))
            import r2_postproc as pp
            with patch.object(pp,'_moonraker_gcode',return_value=True) as send:
                self.assertTrue(pp._restore_catalog_progress(str(root)))
            self.assertIn('READY=3 TOTAL=3',send.call_args.args[0])

    def test_practical_available_is_queued_pending_stays_separate(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=self.env(root,db,('_submit_brick_plates','_durable_job'))
            rows=[dict(id='3001',color='4',quantity=1,data={'part_num':'3001'}),dict(id='3002',color='2',quantity=3,data={'part_num':'3002'})]
            def load(http,row,tick):
                if row['id']=='3002':raise CatalogError('Catalogue network failed - old cache retained')
                return mesh(),{'kind':'fixture'}
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',side_effect=load):
                files=practical.build(None,rows,str(root),submit_plates=env['_submit_brick_plates'],defer_remote=True,**settings())
            doc=json.loads(Path(files[0]).read_text())
            self.assertEqual(1,len(doc['plates']));self.assertEqual(3,doc['pending_parts'][0]['quantity'])
            self.assertEqual([],doc['missing_parts']);self.assertEqual(1,db.retry_waiting())
            import r2_queue_intake as intake
            self.assertTrue(intake.catalog_page(str(root),Path(files[0]).parent.name,'pending',0)[2][0][1].startswith('Netz 3x 3002'))
            self.assertEqual('bricksplate',db.queued()[0][1])
            # Slicing the available plate does not wait for the remote row.
            def emit(src,payload,directory,tick,**kwargs):
                dest=root/'BricksPractical'/('Batch-'+payload['batch'])/(payload['plate_name']+'.gcode')
                dest.write_text('G90\nM83\nG1 X1 Y1 E0.1\n');return [str(dest)],{}
            jid,kind,payload=db.queued()[0];env['_spawn_job']('part','a',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['a']
            with patch.object(practical,'build_plate',side_effect=emit):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'])
            self.assertEqual(1,json.loads(Path(files[0]).read_text())['plates'][0]['finished_quantity'])
            with db._connect() as sql:sql.execute('UPDATE job_retries SET due=0')
            jid,kind,payload=db.queued()[0];env['_spawn_job']('retry','b',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['b']
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',return_value=(mesh(),{'kind':'fixture'})):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            jid,kind,payload=db.queued()[0];env['_spawn_job']('part','c',env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids']['c']
            with patch.object(practical,'build_plate',side_effect=emit):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            doc=json.loads(Path(files[0]).read_text())
            self.assertEqual('PLANNED',doc['pending_parts'][0]['status'])
            self.assertEqual(3,sum(x['quantity'] for x in doc['pending_parts'][0]['finished_plates']))
            self.assertTrue(any('READY=4 TOTAL=4' in script for script in msg))

    def test_recovery_repairs_pending_receipt_after_batch_commit(self):
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data)
            state,reg,msg,env=self.env(root,db,('_submit_strict_source_plates','_durable_job'))
            rows=basket(1)+[dict(id='3002',color='4',quantity=1,data={'part_num':'3002'})]
            fake=source(prism(box(0,0,8,8)));actual=frozen.capture_part
            def capture(http,row,config,tick):
                if row['id']=='3002':raise CatalogError('Catalogue network failed - old cache retained')
                return actual(http,row,config,tick)
            with patch.object(frozen,'capture_part',side_effect=capture):
                manifest=Path(env['_submit_strict_source_plates'](fake,rows,settings(),lambda:None)[0])
            with db._connect() as sql:sql.execute('UPDATE job_retries SET due=0')
            jid,kind,payload=next(item for item in db.queued() if item[1]=='catalogplan')
            import lego_rebrickable_ldraw_catalog as lego
            fake.pages[lego.BASE+'parts/3002/']={'external_ids':{'LDraw':['3002']}}
            fake.files['https://library.ldraw.org/library/official/parts/3002.dat']=fake.files['https://library.ldraw.org/library/official/parts/fixture.dat']
            env['_spawn_job']('retry','b',env['_durable_job'](kind,payload),replay_id=jid)
            with patch.object(r2_catalog,'HTTP',return_value=fake),patch.object(intake,'complete_pending_part',side_effect=OSError('power loss')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('WAITING',json.loads(manifest.read_text())['pending_parts'][0]['status'])
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual('PLANNED',json.loads(manifest.read_text())['pending_parts'][0]['status'])

    def test_lcd_pending_rows_and_progress_are_safe_and_pageable(self):
        import ast
        import r2_postproc as pp
        from test_release40_catalogues import config,render
        rows=[{'job_id':'a'*32,'part':'3002";M112','color':'4','quantity':2}]
        script=pp._catalog_pending_script(rows,'Batch-'+'b'*32,3)
        first=next(line for line in script.splitlines() if 'VARIABLE=pending_parts ' in line)
        values=ast.literal_eval(first.split('VALUE=',1)[1]);decoded=json.loads(values)
        self.assertEqual([['a'*32,'2x 3002M112 C4']],decoded)
        cfg=config('macros/19_bricks.cfg')
        p={'gcode_macro _CATALOG_UI':{'pending_parts':decoded,'pending_parts_page':0,
                                      'progress_key':'Batch-'+'b'*32}}
        shown=render(cfg.get('gcode_macro CATALOG_PENDING_PARTS','gcode'),p,{'SLOT':'0'})
        self.assertIn('2x 3002M112 C4',shown)
        removed=render(cfg.get('gcode_macro CATALOG_PENDING_PARTS','gcode'),p,{'ACTION':'done','ID':'a'*32})
        self.assertIn('VALUE="[]"',removed)
        progress=render(cfg.get('gcode_macro CATALOG_PROGRESS','gcode'),p,{'KEY':'Batch-'+'b'*32,'READY':'2','TOTAL':'3'})
        self.assertIn('VARIABLE=ready_parts VALUE=2',progress)
        other=render(cfg.get('gcode_macro CATALOG_PROGRESS','gcode'),p,{'KEY':'Batch-'+'c'*32,'READY':'2','TOTAL':'3'})
        self.assertNotIn('VARIABLE=ready_parts',other)

    def test_display_pages_survive_refresh_and_late_updates_stay_in_their_plan(self):
        import r2_postproc as pp
        from test_release40_catalogues import config, render
        key = 'Batch-' + 'b' * 32
        other = 'Batch-' + 'c' * 32
        self.assertNotIn('VARIABLE=missing_page', pp._catalog_missing_script([]))
        self.assertNotIn('VARIABLE=pending_parts_page', pp._catalog_pending_script([], key, 10))
        cfg = config('macros/19_bricks.cfg')
        ui = {'progress_key': key, 'missing_rows': [str(i) for i in range(10)], 'missing_page': 1,
              'missing_total': 10, 'pending_parts': [['a'*32, str(i)] for i in range(10)],
              'pending_parts_page': 1}
        printer = {'gcode_macro _CATALOG_UI': ui}
        pending = cfg.get('gcode_macro CATALOG_PENDING_PARTS', 'gcode')
        missing = cfg.get('gcode_macro CATALOG_MISSING', 'gcode')
        plan = cfg.get('gcode_macro CATALOG_PROGRESS_PLAN', 'gcode')
        self.assertIn('Warten oder Fehler: 8', render(pending, printer, {'SLOT':'0'}))
        self.assertIn('Fehlt: 8', render(missing, printer, {'SLOT':'0'}))
        ui['pending_parts'] = ui['pending_parts'][:2]
        ui['missing_rows'] = ui['missing_rows'][:2]
        self.assertIn('Warten oder Fehler: 0', render(pending, printer, {'SLOT':'0'}))
        self.assertIn('Fehlt: 0', render(missing, printer, {'SLOT':'0'}))
        self.assertNotIn('VARIABLE=missing_page', render(plan, printer, {'KEY':key}))
        self.assertIn('VARIABLE=missing_page VALUE=0', render(plan, printer, {'KEY':other}))
        self.assertNotIn('SET_GCODE_VARIABLE', render(pending, printer, {'ACTION':'done', 'KEY':other, 'ID':'a'*32}))
        self.assertNotIn('SET_GCODE_VARIABLE', render(missing, printer, {'ACTION':'append', 'KEY':other, 'ITEM':'3x_3001_C1'}))
        self.assertIn('VARIABLE=pending_parts', render(pending, printer, {'ACTION':'done', 'KEY':key, 'ID':'a'*32}))
        self.assertIn('VARIABLE=missing_rows', render(missing, printer, {'ACTION':'append', 'KEY':key, 'ITEM':'3x_3001_C1'}))
        self.assertIn('Positionen fehlen', render(missing, printer, {'ACTION':'count'}))
        progress = cfg.get('gcode_macro CATALOG_PROGRESS', 'gcode')
        self.assertIn('2/10 Teile bereit', render(progress, printer, {'KEY':key, 'READY':'2', 'TOTAL':'10'}))

    def test_botanical_queues_available_while_another_position_waits(self):
        import r2_queue_intake as intake
        from test_catalog_preparation_queue import SETTINGS
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            values={'botanical_plant':'rose','botanical_posture':'gerade','botanical_quantity':1,
                    'botanical_export_mode':'PARTS','botanical_request':SETTINGS}
            intake.persist(str(root),'botanicals',values,'e'*32)
            state,reg,msg,env=self.env(root,db,('_submit_large_strict_plan','_feed_large_strict','_submit_brick_plates','_durable_job'))
            jid,kind,snap=db.queued()[0];payload=env['_intake_payload']('botanicals',snap,str(root));db.upgrade_intake(jid,'botanicals',payload)
            def run(record):
                jid,kind,payload=record;env['_spawn_job']('Botanical',jid,env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids'][jid]
                with self.assertRaises(StopWorker):env['_job_worker']()
                return reg.get(rid)
            parent=run((jid,'botanicals',payload));self.assertEqual('succeeded',parent['state'],parent)
            manifest=Path(parent['outputs'][0]);self.assertEqual('succeeded',run(db.queued()[0])['state'])
            def load(http,row,tick):
                if row['id']=='15068':raise CatalogError('Catalogue network failed - old cache retained')
                if row['id']!='30374':raise CatalogSourceMissing('not available')
                return mesh(),{'kind':'fixture'}
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',side_effect=load):
                for record in [x for x in db.queued() if x[1]=='catalogplan']:run(record)
            doc=json.loads(manifest.read_text());pending={x['part']:x for x in doc['pending_parts']}
            self.assertEqual('WAITING',pending['15068']['status']);self.assertEqual(4,pending['15068']['quantity'])
            self.assertEqual('PLANNED',pending['30374']['status']);self.assertEqual(2,len(doc['missing_parts']))
            self.assertEqual(1,db.retry_waiting());self.assertTrue(any(x[1]=='bricksplate' for x in db.queued()))

    def test_cancel_and_failure_projection_survives_restart(self):
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data)
            state,reg,msg,env=self.env(root,db,('_submit_strict_source_plates','_durable_job'))
            rows=basket(1)+[dict(id='3002',color='4',quantity=1,data={'part_num':'3002'})]
            fake=source(prism(box(0,0,8,8)));actual=frozen.capture_part
            def capture(http,row,config,tick):
                if row['id']=='3002':raise CatalogError('Catalogue network failed - old cache retained')
                return actual(http,row,config,tick)
            with patch.object(frozen,'capture_part',side_effect=capture):
                manifest=Path(env['_submit_strict_source_plates'](fake,rows,settings(),lambda:None)[0])
            plate=next(x for x in db.queued() if x[1]=='strictsource')
            with db._connect() as sql:deferred=sql.execute("SELECT id FROM jobs WHERE kind='catalogplan'").fetchone()[0]
            db.transition(plate[0],'queued','failed','test failure')
            db.transition(deferred,'queued','cancelled','user cancellation')
            doc=json.loads(manifest.read_text())
            self.assertEqual('FAILED',doc['plates'][0]['status'])
            self.assertEqual('CANCELLED',doc['pending_parts'][0]['status'])
            self.assertFalse(doc['complete_requested_bom'])
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            with patch.object(pp,'_moonraker_gcode',return_value=True) as send:
                self.assertTrue(pp._restore_catalog_progress(str(root)))
            self.assertIn('Abbr 1x 3002',send.call_args.args[0]);self.assertIn('Fehl 1x Platte1',send.call_args.args[0])

    def test_intake_clear_projects_deferred_cancellation(self):
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=self.env(root,db,('_submit_strict_source_plates','_durable_job'))
            with patch.object(frozen,'capture_part',side_effect=CatalogError('Catalogue network failed - old cache retained')):
                manifest=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            intake.cancel_saved(str(root))
            doc=json.loads(manifest.read_text())
            self.assertEqual('CANCELLED',doc['pending_parts'][0]['status'])

    def test_completed_plate_count_reconciles_after_lost_progress_write(self):
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data)
            state,reg,msg,env=self.env(root,db,('_submit_strict_source_plates','_durable_job'))
            report=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('plate','a',env['_durable_job'](kind,payload),replay_id=jid)
            with patch.object(intake,'mark_catalog_plate',side_effect=OSError('display storage unavailable')),patch.object(db,'_sync_catalog_completed',side_effect=OSError('power loss')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertNotIn('finished_quantity',json.loads(report.read_text())['plates'][0])
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            self.assertEqual(1,json.loads(report.read_text())['plates'][0]['finished_quantity'])
            db.reconcile_catalog_completed()
            self.assertEqual(1,json.loads(report.read_text())['plates'][0]['finished_quantity'])

    def test_terminal_failure_overrides_speculative_ready_count(self):
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_CATALOG_HOME':str(Path(data)/'cat')}):
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=self.env(root,db,('_submit_strict_source_plates','_durable_job'))
            report=Path(env['_submit_strict_source_plates'](source(prism(box(0,0,8,8))),basket(1),settings(),lambda:None)[0])
            jid,kind,payload=db.queued()[0]
            intake.mark_catalog_plate(str(root),{'folder':'Bricks','plan':payload['plan']},jid,1)
            db.transition(jid,'queued','failed','validation failed')
            item=json.loads(report.read_text())['plates'][0]
            self.assertEqual('FAILED',item['status']);self.assertNotIn('finished_quantity',item)
