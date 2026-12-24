"""Praxis preparations are durable; plates own geometry before confirmation."""
import ast,copy,json,os,tempfile,unittest,hashlib,shutil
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

    def test_unknown_inventory_selection_survives_persistent_worker(self):
        import lego_rebrickable_ldraw_catalog as lego
        import r2_catalog as core
        class Offline:
            def tick(self):pass
            def json(self,*args,**kwargs):raise core.CatalogError('Rebrickable key missing - setup')
        for action in ('practical','gcode'):
            with self.subTest(action=action), tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'cat')}):
                root=Path(d)/'gcodes';root.mkdir();cat=Path(d)/'cat';cat.mkdir()
                store=core.Store(cat);self.addCleanup(store.close)
                lego.add_set(store,Offline(),'11515-1')
                token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':store.basket('bricks')})
                intake.persist(str(root),'catalogplan',dict(action=action,snapshot=token,count=1,settings=json.dumps(SETTINGS)),'a'*32)
                db=DurableQueue(d);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_brick_plates','_submit_strict_source_plates','_durable_job')]
                exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<watcher>','exec'),env)
                jid,kind,payload=db.queued()[0];env['_spawn_job']('catalog',jid,env['_durable_job'](kind,payload),replay_id=jid)
                rid=state['job_ids'][jid]
                with self.assertRaises(StopWorker):env['_job_worker']()
                result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
                manifest=Path(result['outputs'][0]);doc=json.loads(manifest.read_text())
                self.assertTrue(doc['empty_job']);self.assertEqual('inventory-unknown',doc['missing_parts'][0]['source_status'])
                self.assertTrue((manifest.parent/doc['empty_gcode']).is_file());self.assertEqual([],db.queued())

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
            rows=[dict(id='3001',color='4',quantity=1000,data={'part_num':'3001'})]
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
            # Exercise the legacy prebuilt-plate replay path independently;
            # large new baskets now use the incremental source planner.
            def legacy_plan(rows,settings,tick):
                with tempfile.TemporaryDirectory(dir=root) as private:
                    return env['_submit_strict_plates'](strict(None,rows,private),tick)
            env['_submit_large_strict_plan']=legacy_plan
            env['_spawn_job']('Catalog','parent',env['_durable_job'](kind,payload),replay_id=jid);pid=state['job_ids']['parent']
            with patch.object(r2_bricks_gcode,'build',side_effect=strict):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(pid)['state'],reg.get(pid))
            with db._connect() as sql:sql.execute("DELETE FROM jobs WHERE kind='fixture'")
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
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_plates','_submit_strict_source_plates','_durable_job')]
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

def install_fixture_minifig(home):
    folder=Path(home)/'minifig';folder.mkdir(parents=True)
    files={}
    for name in practical.MINIFIG:
        path=folder/name;practical.write_stl(path,mesh());files[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    (folder/'source.json').write_text(json.dumps({'files':files,'source':'test fixture','url':'https://example.invalid'}))
    return folder

class MinifigPreparationTests(unittest.TestCase):
    def test_minifig_request_keeps_quantity_after_restart(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_CATALOG_HOME':str(Path(d)/'catalog'),'R2_PRACTICAL_HOME':str(Path(d)/'practical')}):
            root=Path(d)/'gcodes';root.mkdir();Path(d,'catalog').mkdir()
            fixture=install_fixture_minifig(Path(d)/'practical')
            values={'action':'minifig','snapshot':'0','count':2,'settings':json.dumps(SETTINGS)}
            intake.persist(str(root),'catalogplan',values,'d'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            saved=db.queued()[0][2];bundle=Path(intake.resolve_snapshot(str(root),saved['minifig_bundle']['ref']))
            self.assertTrue(bundle.exists());shutil.rmtree(fixture)
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_brick_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<watcher>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('Catalog','p',env['_durable_job'](kind,payload),replay_id=jid);pid=state['job_ids']['p']
            with patch.object(practical,'checked_engine',return_value=Path(d)):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(pid)['state'],reg.get(pid))
            self.assertFalse(bundle.exists())
            children=db.queued();self.assertGreater(len(children),1)
            self.assertEqual(18,sum(len(p['instances']) for _,_,p in children))

    def test_corrupt_import_rejected_and_cancel_removes_snapshot(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_PRACTICAL_HOME':str(Path(d)/'practical')}):
            root=Path(d)/'gcodes';root.mkdir();folder=install_fixture_minifig(Path(d)/'practical')
            values={'action':'minifig','count':1,'settings':json.dumps(SETTINGS)}
            (folder/practical.MINIFIG[0]).write_bytes(b'modified')
            with self.assertRaisesRegex(ValueError,'changed or invalid'):
                intake.persist(str(root),'catalogplan',values,'e'*32)
            self.assertFalse((Path(d)/'.r2-queue-inputs'/('e'*32)).exists())
            shutil.rmtree(folder);install_fixture_minifig(Path(d)/'practical')
            intake.persist(str(root),'catalogplan',values,'f'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            item=db.queued()[0][2];bundle=Path(intake.resolve_snapshot(str(root),item['minifig_bundle']['ref']))
            db.transition('f'*32,'queued','cancelled');self.assertFalse(bundle.exists())

    def test_modified_private_bundle_fails_before_planning(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'R2_PRACTICAL_HOME':str(Path(d)/'practical')}):
            root=Path(d)/'gcodes';root.mkdir();install_fixture_minifig(Path(d)/'practical')
            intake.persist(str(root),'catalogplan',{'action':'minifig','count':1,'settings':json.dumps(SETTINGS)},'1'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            jid,kind,payload=db.queued()[0]
            bundle=Path(intake.resolve_snapshot(str(root),payload['minifig_bundle']['ref']))
            with bundle.open('ab') as f:f.write(b'corrupt')
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_brick_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<watcher>','exec'),env)
            env['_spawn_job']('Catalog','p',env['_durable_job'](kind,payload),replay_id=jid);pid=state['job_ids']['p']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('failed',reg.get(pid)['state'],reg.get(pid))
            self.assertEqual([],db.queued());self.assertFalse(list(root.rglob('*.gcode')))

    def test_klippy_symlink_intake_needs_no_watcher_python_path(self):
        import subprocess,sys
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();home=Path(d)/'practical';fixture=install_fixture_minifig(home)
            extras=Path(d)/'klippy'/'extras';extras.mkdir(parents=True)
            link=extras/'r2_queue_intake.py';link.symlink_to(Path(intake.__file__).resolve())
            script='''import importlib.util,json,os,sys
spec=importlib.util.spec_from_file_location('extras.r2_queue_intake',sys.argv[1])
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.persist(sys.argv[2],'catalogplan',{'action':'minifig','count':1,'settings':json.dumps({'bed':[0,0,220,220]})},'a'*32)
'''
            env=dict(os.environ,R2_PRACTICAL_HOME=str(home));env.pop('PYTHONPATH',None)
            result=subprocess.run([sys.executable,'-I','-c',script,str(link),str(root)],cwd=d,env=env,capture_output=True,text=True)
            self.assertEqual(0,result.returncode,result.stderr)
            db=DurableQueue(d);self.addCleanup(db.close);item=db.queued()[0][2]
            self.assertTrue(Path(intake.resolve_snapshot(str(root),item['minifig_bundle']['ref'])).is_file())
            import ast
            tree=ast.parse(Path(intake.__file__).read_text())
            fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_persist_catalog_preparation')
            minifig_assignment=next(n for n in ast.walk(fn) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='minifig' for t in n.targets))
            self.assertEqual(practical.MINIFIG,ast.literal_eval(minifig_assignment.value))

class ExplicitEmptyCatalogTests(unittest.TestCase):
    def test_empty_snapshot_requires_explicit_action_and_survives_worker_restart(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'R2_CATALOG_HOME':str(Path(d)/'cat')}):
            root=Path(d)/'gcodes';root.mkdir();cat=Path(d)/'cat';cat.mkdir()
            empty=service.put_token(cat,'snapshots',{'domain':'bricks','parts':[]})
            nonempty=service.put_token(cat,'snapshots',{'domain':'bricks','parts':[dict(id='3001',color='4',quantity=1,data={'part_num':'3001'})]})
            def vals(action, token):return dict(action=action,snapshot=token,count=1,settings=json.dumps(SETTINGS))
            for action,token in [('gcode',empty),('practical',empty),('empty',nonempty),('empty','0'*64)]:
                with self.subTest(action=action,token=token), self.assertRaises((ValueError,OSError)):
                    intake.persist(str(root),'catalogplan',vals(action,token),'b'*32)
            intake.persist(str(root),'catalogplan',vals('empty',empty),'a'*32)
            db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<watcher>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('empty',jid,env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            output=Path(result['outputs'][0]);text=output.read_text()
            self.assertIn('EXPLICIT EMPTY REQUEST',text);self.assertIn('PRINT_START',text);self.assertIn('PRINT_END',text)
            self.assertNotIn('EXCLUDE_OBJECT_DEFINE',text)
            self.assertTrue(any('_SELECT_FILE FILE="Bricks/' in message for message in msg),msg)
            self.assertTrue(any('Kein Autostart' in message for message in msg),msg)
            self.assertEqual([],db.queued())

    def test_empty_confirmation_binds_basket_and_settings(self):
        import re
        from test_release49_bricks_gcode import config, macro_printer, render
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode']
        p=macro_printer()
        p['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.4,filament_diameter=1.75),printer=dict(max_velocity=120,max_accel=1500)))
        p['gcode_macro _R2_CONFIG']=dict(bed_min_x=0,bed_min_y=0,bed_max_x=220,bed_max_y=220)
        p['toolhead']=dict(axis_minimum=dict(x=0,y=0),axis_maximum=dict(x=220,y=220,z=250),max_velocity=120,max_accel=1500)
        self.assertNotIn('CATALOG_ACTION DOMAIN',render(macro,p,dict(SOURCE='EMPTY')))
        first=render(macro,p,dict(SOURCE='EMPTY',CONFIRM='1'))
        self.assertIn('_GEN_ARM',first);self.assertIn('purgen',first);self.assertNotIn('CATALOG_ACTION DOMAIN',first)
        p['gcode_macro _CATALOG_UI']['gcode_arm']=ast.literal_eval(re.search(r'VARIABLE=gcode_arm VALUE="(.+)"',first)[1])
        p['gcode_macro _STATE']['gen_arm']='cat_empty_'+'b'*64
        second=render(macro,p,dict(SOURCE='EMPTY',CONFIRM='1'))
        self.assertIn('CATALOG_ACTION DOMAIN=bricks ACTION=empty',second)
        p['gcode_macro _CATALOG_UI']['bricks_snapshot']='c'*64
        self.assertIn('_GEN_ARM',render(macro,p,dict(SOURCE='EMPTY',CONFIRM='1')))

    def test_actual_macro_parser_queues_only_second_confirmation(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'R2_CATALOG_HOME':str(Path(d)/'cat')}):
            root=Path(d)/'gcodes';root.mkdir();cat=Path(d)/'cat';cat.mkdir()
            token=service.put_token(cat,'snapshots',{'domain':'bricks','parts':[]})
            rig,q=IntakeTests().rig(root)
            rig.p['gcode_macro _CATALOG_UI'].update(pending=False,bricks_snapshot=token,token='')
            settings=rig.p['configfile']['settings']
            settings['extruder'].update(nozzle_diameter=.4,filament_diameter=1.75)
            settings['printer'].update(max_velocity=120,max_accel=1500)
            rig.cmd('CATALOG_GCODE SOURCE=EMPTY CONFIRM=1')
            self.assertTrue(q.pending.empty())
            rig.cmd('CATALOG_GCODE SOURCE=EMPTY CONFIRM=1')
            request=q.pending.get_nowait();self.assertEqual('empty',request[2]['action'])
            intake.persist(*request)
            db=DurableQueue(d);self.addCleanup(db.close)
            self.assertEqual('empty',db.queued()[0][2]['action'])

    def test_receipt_replay_after_publication_ack_lost_and_collision(self):
        import r2_durable_output as durable
        import r2_bricks_job as bricks
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            target=root/'Bricks'/'Bricks_Leerauftrag.gcode';target.parent.mkdir()
            target.write_text('user file must remain\n')
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<watcher>','exec'),env)
            payload=dict(action='empty',rows=[],settings=SETTINGS)
            publish=durable.publish
            def lose_ack(*args,**kwargs):
                publish(*args,**kwargs)
                raise OSError('publication acknowledgement lost')
            with patch.object(pp._JOB_REPORT_CONTEXT,'durable_id','a'*32,create=True):
                with patch.object(durable,'publish',side_effect=lose_ack):
                    with self.assertRaisesRegex(OSError,'acknowledgement'):env['_durable_job']('catalogplan',payload)()
                with patch.object(bricks,'write_empty_gcode',side_effect=AssertionError('must recover')):
                    outputs=env['_durable_job']('catalogplan',payload)()
            self.assertEqual('user file must remain\n',target.read_text())
            self.assertEqual(1,len(outputs));self.assertNotEqual(str(target),outputs[0])
            self.assertIn('EXPLICIT EMPTY REQUEST',Path(outputs[0]).read_text())
            self.assertEqual(2,len(list(target.parent.glob('*.gcode'))))
