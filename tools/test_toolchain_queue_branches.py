"""Branch jobs own frozen inputs and publish independently after restart."""
import ast, copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
import toolchain_steps
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class BranchQueueTests(unittest.TestCase):
    def test_restart_and_late_failure_keeps_first_output(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0|twist:deg=15')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            env['_spawn_job']('Toolchain','plan',env['_durable_job']('toolchain',payload),replay_id=jid);parent=state['job_ids']['plan']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(parent)['state'],reg.get(parent))
            self.assertTrue(any('no print file ready' in m for m in msg))
            self.assertFalse(any('Generator output ready in file list' in m for m in msg))
            children=db.queued();self.assertEqual(2,len(children));self.assertEqual(['1','2'],[p['chain_branch'] for _,_,p in children])
            copies=[Path(intake.resolve_snapshot(str(root),p['source_copy'])) for _,_,p in children]
            self.assertTrue(all(p.is_file() for p in copies));Path(src).unlink()
            db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            ids=[]
            for jid,kind,p in db.queued():
                env['_spawn_job']('Toolchain '+p['chain_branch'],jid,env['_durable_job'](kind,p),replay_id=jid);ids.append(state['job_ids'][jid])
            real=toolchain_steps.plan_step_runner;calls=[]
            def factory(*args,**kwargs):
                runner=real(*args,**kwargs)
                def invoke(*args):
                    if args[0]['tool']=='twist':
                        calls.append(1)
                        if len(calls)==2:raise RuntimeError('later failure')
                    return runner(*args)
                return invoke
            with patch.object(toolchain_steps,'plan_step_runner',side_effect=factory):
                with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(i) for i in ids]
            self.assertEqual(['succeeded','failed'],[r['state'] for r in records],records)
            self.assertTrue(Path(records[0]['outputs'][0]).is_file())
            self.assertEqual(1,sum('_SELECT_FILE FILE=' in m for m in msg))
            self.assertFalse(any(p.exists() for p in copies));self.assertFalse(list(root.rglob('.r2chain-*')))

    def test_two_split_steps_make_four_independent_final_jobs(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0|cake:zoff=0.6,part=BOTH,reorient=0')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);done=[]
            for generation in range(3):
                items=db.queued();self.assertEqual([1,2,4][generation],len(items))
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
                ids=[]
                for jid,kind,p in items:
                    env['_spawn_job']('Toolchain',jid,env['_durable_job'](kind,p),replay_id=jid);ids.append(state['job_ids'][jid])
                with self.assertRaises(StopWorker):env['_job_worker']()
                done=[reg.get(i) for i in ids]
                self.assertTrue(all(r['state']=='succeeded' for r in done),done)
            self.assertEqual(4,len({r['outputs'][0] for r in done}));self.assertEqual([],db.queued())
            self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in done))

    def test_cancel_one_half_before_generation(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];p=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',p)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<queue>','exec'),env)
            env['_spawn_job']('Toolchain','plan',env['_durable_job']('toolchain',p),replay_id=jid)
            with self.assertRaises(StopWorker):env['_job_worker']()
            jobs=db.queued();self.assertEqual(2,len(jobs))
            self.assertEqual(['UPPER','LOWER'],[row[2]['preset']['steps'][0]['params']['part'] for row in jobs])
            self.assertFalse(list((root/'Toolchain').glob('*.gcode')))
            deleted=Path(intake.resolve_snapshot(str(root),jobs[1][2]['source_copy']))
            db.transition(jobs[1][0],'queued','cancelled');self.assertFalse(deleted.exists())
            self.assertEqual(1,len(db.queued()))

class SectorChainQueue(unittest.TestCase):
    def test_sector_outputs_are_queued_before_generation_and_independent_after_restart(self):
        import os
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(Path(data)/'config').mkdir()
            (Path(data)/'config/printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='mold:part=BOTH,sectors=1|scale:x=100,y=100')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);calls=[]
            def fake_mold(source,**kw):
                index=kw.get('plate_index');calls.append((kw.get('plan_only'),index))
                if kw.get('plan_only'):return None,{'plate_count':3}
                if index==1:raise ValueError('one sector failed')
                path=Path(kw['out_dir'])/('sector%d.gcode'%index)
                path.write_text('; sector %d\nG90\nM83\nG1 X1 Y1 Z0.2 E0.2\nG1 X2 Y2 E0.2\n'%index)
                return str(path),{'files':[path.name]}
            def runner(plan,bed=None,nozzle=.4,selected_first=None):
                real=toolchain_steps.system_step_runner('mold',plan['steps'][0]['params'],bed=bed,nozzle=nozzle,plate_index=selected_first)
                def apply(step,source,target):
                    if step['tool']=='mold':return real(step,source,target)
                    import shutil;shutil.copyfile(source,target)
                return apply
            def env_for(db):
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<sector chain>','exec'),env)
                return state,reg,env
            state,reg,env=env_for(db)
            with patch.object(toolchain_steps,'_engines',return_value=(pp,None)),patch.object(pp,'make_mold',side_effect=fake_mold),patch.object(toolchain_steps,'plan_step_runner',side_effect=runner):
                env['_spawn_job']('Toolchain','parent',env['_durable_job']('toolchain',payload),replay_id=jid);parent=state['job_ids']['parent']
                with self.assertRaises(StopWorker):env['_job_worker']()
                self.assertEqual('succeeded',reg.get(parent)['state'],reg.get(parent))
                self.assertEqual([(True,None)],calls)
                children=db.queued();self.assertEqual([0,1,2],[p['chain_plate_index'] for _,_,p in children])
                Path(src).unlink();db.close();db=DurableQueue(data);self.addCleanup(db.close)
                state,reg,env=env_for(db);ids=[]
                for child,kind,p in db.queued():
                    env['_spawn_job']('Toolchain',child,env['_durable_job'](kind,p),replay_id=child);ids.append(state['job_ids'][child])
                with self.assertRaises(StopWorker):env['_job_worker']()
            results=[reg.get(x) for x in ids]
            self.assertEqual(['succeeded','failed','succeeded'],[x['state'] for x in results],results)
            self.assertTrue(all(Path(results[i]['outputs'][0]).is_file() for i in (0,2)))
            self.assertEqual([(True,None),(False,0),(False,1),(False,2)],calls)
            self.assertFalse(list(root.rglob('.r2chain-*')))

    def test_sector_followed_by_split_uses_each_selected_sector_as_input(self):
        import shutil
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(Path(data)/'config').mkdir()
            (Path(data)/'config/printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,
                toolchain_chain='mold:part=BOTH,sectors=1|cake:zoff=1.5,part=BOTH,reorient=0')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close);jid,_,snap=db.queued()[0]
            payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<sector nested>','exec'),env)
            def fake_mold(source,**kw):
                if kw.get('plan_only'):return None,{'plate_count':3}
                index=kw['plate_index'];path=Path(kw['out_dir'])/'selected.gcode'
                path.write_bytes(('; SECTOR %d\n'%index).encode()+Path(source).read_bytes())
                return str(path),{'files':[path.name]}
            def run(record):
                jid,kind,p=record;env['_spawn_job']('Toolchain',jid,env['_durable_job'](kind,p),replay_id=jid);rid=state['job_ids'][jid]
                with self.assertRaises(StopWorker):env['_job_worker']()
                self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            with patch.object(toolchain_steps,'_engines',return_value=(pp,None)),patch.object(pp,'make_mold',side_effect=fake_mold):
                run((jid,'toolchain',payload));sector=db.queued()[2];self.assertEqual(2,sector[2]['chain_plate_index'])
                run(sector)
            children=[p for _,_,p in db.queued() if p.get('chain_branch','').startswith('3-')]
            self.assertEqual(2,len(children))
            self.assertTrue(all('chain_plate_index' not in p for p in children))
            for p in children:
                frozen=Path(intake.resolve_snapshot(str(root),p['source_copy'])).read_text()
                self.assertIn('; SECTOR 2',frozen)
                self.assertEqual('cake',p['preset']['steps'][0]['tool'])

    def test_actual_vsplit_both_sides_remain_vertical_after_restart(self):
        from r290_vsplit_check import write_cyl
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(Path(data)/'config').mkdir()
            (Path(data)/'config/printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            src=Path(write_cyl(str(root),'cyl.gcode'))
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=src.name,
                toolchain_chain='mold:part=BOTH,layout=VSPLIT')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);jid,_,snap=db.queued()[0]
            payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            def env_for(db):
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<vsplit chain>','exec'),env)
                return state,reg,env
            state,reg,env=env_for(db);env['_spawn_job']('Toolchain','parent',env['_durable_job']('toolchain',payload),replay_id=jid);parent=state['job_ids']['parent']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(parent)['state'],reg.get(parent))
            self.assertEqual([0,1],[p['chain_plate_index'] for _,_,p in db.queued()])
            src.unlink();db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,env=env_for(db);ids=[]
            for jid,kind,p in db.queued():
                env['_spawn_job']('Toolchain',jid,env['_durable_job'](kind,p),replay_id=jid);ids.append(state['job_ids'][jid])
            with self.assertRaises(StopWorker):env['_job_worker']()
            for rid,side in zip(ids,('LEFT','RIGHT')):
                result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
                with open(result['outputs'][0]) as f:head=''.join(f.readline() for _ in range(25))
                self.assertIn('R290 VSPLIT '+side+' PLATE',head)
