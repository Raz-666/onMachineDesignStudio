"""Immutable input per accepted request and private toolchain intermediates."""
import ast,copy,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS

class FrozenSourceTests(unittest.TestCase):
    def test_selection_a_then_b_then_chain_a_even_after_sources_change(self):
        import toolchain_steps
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            a,_=pp.make_shape(shape='SQUARE',size_x=30,size_y=30,height=3,walls=1,out_dir=str(root));a=Path(a);a.rename(root/'a.gcode');a=root/'a.gcode'
            b,_=pp.make_shape(shape='CYLINDER',size_x=40,size_y=40,height=3,walls=1,out_dir=str(root));b=Path(b);b.rename(root/'b.gcode');b=root/'b.gcode'
            original_a=a.read_bytes();original_b=b.read_bytes()
            r,q=IntakeTests().rig(root);r.register('_PACE',lambda c:None,extended=True)
            sv=r.p['save_variables']['variables']
            sv['preview_file']='a.gcode';r.cmd('SCALE_APPLY X=110 Y=100');req1=q.pending.get_nowait();intake.persist(*req1)
            sv['preview_file']='b.gcode';r.cmd('SCALE_APPLY X=120 Y=100');req2=q.pending.get_nowait();intake.persist(*req2)
            sv['preview_file']='a.gcode';sv['toolchain_chain']='scale:x=110,y=100|twist:deg=15'
            r.cmd('TOOLCHAIN_APPLY');req3=q.pending.get_nowait();intake.persist(*req3)
            db=DurableQueue(d)
            raw=db.queued();self.assertEqual(['a.gcode','b.gcode','a.gcode'],[row[2]['source'] for row in raw])
            snapshots=[Path(intake.resolve_snapshot(str(root),row[2]['source_copy'])) for row in raw]
            self.assertEqual([original_a,original_b,original_a],[p.read_bytes() for p in snapshots])
            a.unlink();b.write_text('replacement')
            for jid,kind,snap in raw:
                kind=kind.split(':')[1];db.upgrade_intake(jid,kind,pp._intake_payload(kind,snap,str(root)))
            db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                key=str(i);env['_spawn_job'](kind,key,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][key])
            calls=[];factory=toolchain_steps.plan_step_runner
            def instrument(*args,**kwargs):
                runner=factory(*args,**kwargs)
                def wrapped(step,inp,out):
                    calls.append((step['tool'],Path(inp),Path(out)))
                    if len(calls)>1:self.assertEqual(calls[-2][2],Path(inp))
                    self.assertTrue(any(p.startswith('.r2chain-') for p in Path(out).parts))
                    return runner(step,inp,out)
                return wrapped
            with patch.object(toolchain_steps,'plan_step_runner',side_effect=instrument):
                with self.assertRaises(StopWorker):env['_job_worker']()
            records=[reg.get(jid) for jid in ids]
            self.assertTrue(all(x['state']=='succeeded' for x in records),records)
            self.assertEqual(['a-S110100.gcode','b-S120100.gcode','a-T15-S110100.gcode'],[Path(x['outputs'][0]).name for x in records])
            self.assertEqual(['scale','twist'],[c[0] for c in calls])
            self.assertEqual(3,sum('_SELECT_FILE FILE=' in m for m in msg))
            self.assertTrue(all(not p.exists() for p in snapshots))
            self.assertFalse(any('.r2chain-' in str(p) for p in root.rglob('*.gcode')))

    def test_image_and_displacement_map_are_snapshotted_independently(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'shape.gcode';src.write_text('G1 X1 E1\n')
            image=root/'map.png';Image.new('L',(8,8),32).save(image);original=image.read_bytes()
            intake.persist(str(root),'texture',{'texture_file':'shape.gcode','texture_mode':'DISPLACE',
                'texture_pattern':'MAP','texture_map':'map.png'},'b'*32)
            db=DurableQueue(d);self.addCleanup(db.close);_,_,snap=db.queued()[0]
            Image.new('L',(8,8),255).save(image);src.unlink()
            payload=pp._intake_payload('texture',snap,str(root))
            self.assertEqual(original,Path(payload['args']['map_file']).read_bytes())
            self.assertEqual('G1 X1 E1\n',Path(intake.resolve_snapshot(str(root),payload['source_copy'])).read_text())
            intake.persist(str(root),'stencil',{'stencil_file':'map.png'},'c'*32)
            _,_,pic=db.queued()[-1];saved=Path(intake.resolve_snapshot(str(root),pic['source_copy'])).read_bytes()
            image.unlink();converted=pp._intake_payload('stencil',pic,str(root))
            self.assertEqual(saved,Path(intake.resolve_snapshot(str(root),converted['source_copy'])).read_bytes())

    def test_blocks_real_worker_uses_snapshot_after_source_deleted(self):
        from test_release46_tools import fixture
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'part.gcode';fixture(src)
            cfg=Path(d)/'config';cfg.mkdir();(cfg/'printer.cfg').write_text('[extruder]\nnozzle_diameter: 0.4\n')
            r,q=IntakeTests().rig(root);r.register('_PACE',lambda c:None,extended=True)
            r.p['save_variables']['variables']['preview_file']='part.gcode'
            r.cmd('GEN_BLOCKS X=3 Y=3 Z=3');intake.persist(*q.pending.get_nowait());src.unlink()
            db=DurableQueue(d);self.addCleanup(db.close);jid,_,snap=db.queued()[0]
            payload=pp._intake_payload('blocks',snap,str(root));db.upgrade_intake(jid,'blocks',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('Blocks','blocks',env['_durable_job']('blocks',payload),replay_id=jid);rid=state['job_ids']['blocks']
            with self.assertRaises(StopWorker):env['_job_worker']()
            record=reg.get(rid);self.assertEqual('succeeded',record['state'],record)
            self.assertTrue(Path(record['outputs'][0]).is_file());self.assertTrue(any('_SELECT_FILE' in m for m in msg))
            from r2_preview_data import is_preview
            for path in record['outputs']:
                if path.endswith('.gcode'):
                    self.assertTrue(is_preview(path+'.png.gcode'))
            self.assertFalse(any('.png.gcode' in m and '_SELECT_FILE' in m for m in msg))

    def test_range_intermediate_skips_metadata_but_final_is_processed(self):
        import toolchain,toolchain_steps
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();p,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root));source=Path(p)
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=source.name,toolchain_chain='range:start=1,end=5|twist:deg=15')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(d);self.addCleanup(db.close);jid,_,snap=db.queued()[0]
            payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            original=pp._meta_finalize;seen=[]
            def trace(path,*args,**kwargs):seen.append(str(path));return original(path,*args,**kwargs)
            env['_spawn_job']('Toolchain','chain',env['_durable_job']('toolchain',payload),replay_id=jid);rid=state['job_ids']['chain']
            with patch.object(pp,'_meta_finalize',side_effect=trace):
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            self.assertEqual(1,len(seen),seen)
            self.assertFalse(list(root.rglob('.r2chain-*')))

    def test_failed_copy_is_not_acknowledged_and_is_cleaned(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'part.gcode').write_text('source')
            with patch('r2_queue_intake._snapshot_chunks',side_effect=OSError('disk full')):
                with self.assertRaisesRegex(OSError,'disk full'):
                    intake.persist(str(root),'twist',{'twist_file':'part.gcode','deg':15},'d'*32)
            self.assertFalse((Path(d)/'.r2-queue-inputs'/('d'*32)).exists())
            self.assertFalse((Path(d)/'.r2-generator-queue.sqlite3').exists())

    def test_crash_leftover_cannot_be_reused_for_changed_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'part.gcode';source.write_text('first')
            jid='e'*32
            ref,_,_=intake._copy_snapshot(str(root),source.name,jid,'source')
            source.write_text('other')
            with self.assertRaisesRegex(ValueError,'different source data'):
                intake.persist(str(root),'twist',{'twist_file':source.name,'deg':15},jid)
            self.assertEqual('first',Path(intake.resolve_snapshot(str(root),ref)).read_text())
            self.assertFalse((Path(d)/'.r2-generator-queue.sqlite3').exists())
            source.write_text('first')
            self.assertEqual(jid,intake.persist(str(root),'twist',{'twist_file':source.name,'deg':15},jid))

    def test_cancel_cleanup_and_copy_not_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'part.gcode';source.write_text('before')
            jid='a'*32;intake.persist(str(root),'twist',{'twist_file':'part.gcode','deg':15},jid)
            db=DurableQueue(d);snap=db.queued()[0][2];copyfile=Path(intake.resolve_snapshot(str(root),snap['source_copy']))
            self.assertNotEqual(os.stat(source).st_ino,os.stat(copyfile).st_ino)
            source.write_text('after');self.assertEqual('before',copyfile.read_text())
            db.transition(jid,'queued','cancelled');self.assertFalse(copyfile.exists());db.close()

if __name__=='__main__':unittest.main()
