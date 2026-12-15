"""Praxis preparations are durable; plates own geometry before confirmation."""
import ast,copy,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_catalog_service as service
import r2_queue_intake as intake
import r2_practical as practical
from r2_durable_queue import DurableQueue
from test_bricks_plate_jobs import mesh
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
from test_queue_intake import IntakeTests

SETTINGS=dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=220,
              max_velocity=120.,max_accel=1500.,filament=1.75,orientation='ORIGINAL',support_mode='MODEL',color_mode='OFF')

class CatalogPreparationTests(unittest.TestCase):
    def test_preparation_restart_basket_frozen_then_plate_geometry_private(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'catalog')}):
            root=Path(d)/'gcodes';root.mkdir();cat=Path(d)/'catalog';cat.mkdir()
            rows=[dict(id='3001',color='4',quantity=9,data={'part_num':'3001'})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            values={'action':'practical','snapshot':token,'count':1,'settings':json.dumps(SETTINGS)}
            intake.persist(str(root),'catalogplan',values,'a'*32)
            (cat/'snapshots'/f'{token}.json').unlink()
            db=DurableQueue(d);saved=db.queued();self.assertEqual(rows,saved[0][2]['rows']);db.close()
            db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_brick_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<watcher>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('Praxis Vorbereitung','p',env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids']['p']
            with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'source_mesh',return_value=(mesh(),{'kind':'fixture'})):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            children=db.queued();self.assertEqual(2,len(children))
            copies=[Path(intake.resolve_snapshot(str(root),p['source_copy'])) for _,_,p in children]
            self.assertTrue(all(p.is_file() for p in copies))
            self.assertNotEqual(copies[0].stat().st_ino,copies[1].stat().st_ino)
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            db.transition(children[0][0],'queued','cancelled')
            self.assertFalse(copies[0].exists());self.assertTrue(copies[1].is_file())

    def test_macro_sends_preparation_not_nonce(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'cat')}):
            root=Path(d)/'gcodes';root.mkdir();rig,q=IntakeTests().rig(root)
            cat=Path(d)/'cat';cat.mkdir();token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':[dict(id='3001',color='4',quantity=1,data={'part_num':'3001'})]})
            rig.p['gcode_macro _CATALOG_UI'].update(pending=False,bricks_snapshot=token,token='')
            rig.p['save_variables']['variables']['catalog_gcode_request']=SETTINGS
            rig.cmd('CATALOG_ACTION DOMAIN=bricks ACTION=practical')
            request=q.pending.get_nowait();self.assertEqual('catalogplan',request[1])
            intake.persist(*request)
            db=DurableQueue(d);self.addCleanup(db.close);self.assertEqual('catalogplan',db.queued()[0][1])

if __name__=='__main__':unittest.main()

class StrictPlateTests(unittest.TestCase):
    def test_strict_prepares_private_files_then_exposes_each_after_restart(self):
        import hashlib
        import r2_bricks_gcode
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'catalog')}):
            root=Path(d)/'gcodes';root.mkdir();cat=Path(d)/'catalog';cat.mkdir()
            rows=[dict(id='3001',color='4',quantity=2,data={'part_num':'3001'})]
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',{'action':'gcode','snapshot':token,'count':1,'settings':json.dumps(SETTINGS)},'b'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict watcher>','exec'),env)
            def strict(http,rows,output,**kwargs):
                folder=Path(output)/'Bricks'/'OriginalGcode-V0001';folder.mkdir(parents=True)
                plates=[];files=[]
                for n in (1,2):
                    name='V0001_Bricks_C4_P%04d.gcode'%n
                    raw=('G90\nM83\nG1 X%d Y1 E0.1\n'%n).encode();(folder/name).write_bytes(raw)
                    plates.append({'file':name,'gcode_sha256':hashlib.sha256(raw).hexdigest()});files.append(str(folder/name))
                (folder/'BOM.csv').write_text('position,part\n1,3001\n')
                (folder/'DRUCKPLAN.md').write_text('print plan\n')
                (folder/'manifest.json').write_text(json.dumps({'plates':plates}))
                return files+[str(folder/'manifest.json')]
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('Catalog','parent',env['_durable_job'](kind,payload),replay_id=jid);pid=state['job_ids']['parent']
            with patch.object(r2_bricks_gcode,'build',side_effect=strict):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(pid)['state'],reg.get(pid))
            children=db.queued();self.assertEqual(2,len(children))
            self.assertFalse(list((root/'Bricks').rglob('*.gcode')))
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict watcher>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('Bricks plate %d/2'%(i+1),jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            self.assertEqual(2,sum('_SELECT_FILE FILE=' in m for m in msg))
            for record,(_,_,payload) in zip(records,children):
                raw=Path(record['outputs'][0]).read_bytes()
                self.assertEqual(payload['sha256'],hashlib.sha256(raw).hexdigest())
                self.assertIn(str(Path(record['outputs'][0]).relative_to(root)),pp._waiting_generated_files(str(root)))

class StrictRealTests(unittest.TestCase):
    def test_real_strict_path_without_network_survives_restart(self):
        from shapely.geometry import box
        from test_release49_bricks_gcode import prism,source,basket
        import r2_catalog
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'catalog')}):
            root=Path(d)/'gcodes';root.mkdir();cat=Path(d)/'catalog';cat.mkdir()
            rows=basket(1,4)+basket(1,14)
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':rows})
            intake.persist(str(root),'catalogplan',{'action':'gcode','snapshot':token,'count':1,'settings':json.dumps(SETTINGS)},'c'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict worker>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('Catalog','p',env['_durable_job'](kind,payload),replay_id=jid);pid=state['job_ids']['p']
            fake=source(prism(box(0,0,8,8)))
            with patch.object(r2_catalog,'HTTP',return_value=fake):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(pid)['state'],reg.get(pid))
            children=db.queued();self.assertEqual(2,len(children));db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<strict worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('Bricks plate %d/2'%(i+1),jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in ids]
            self.assertTrue(all(r['state']=='succeeded' for r in records),records)
            self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in records))
            self.assertEqual([],db.queued())

class MinifigPreparationTests(unittest.TestCase):
    def test_minifig_request_keeps_quantity_after_restart(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'catalog')}):
            root=Path(d)/'gcodes';root.mkdir();Path(d,'catalog').mkdir()
            values={'action':'minifig','snapshot':'0','count':2,'settings':json.dumps(SETTINGS)}
            intake.persist(str(root),'catalogplan',values,'d'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_brick_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<watcher>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('Catalog','p',env['_durable_job'](kind,payload),replay_id=jid);pid=state['job_ids']['p']
            with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'source_mesh',return_value=(mesh(),{'kind':'fixture'})):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(pid)['state'],reg.get(pid))
            children=db.queued();self.assertGreater(len(children),1)
            self.assertEqual(18,sum(len(p['instances']) for _,_,p in children))
