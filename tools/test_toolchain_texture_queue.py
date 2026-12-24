"""Texture presets and image maps survive queue branching and restart."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import r2_postproc as pp
import r2_queue_intake as intake
import r2_texture
import toolchain
import toolchain_steps
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS

class TextureChain(unittest.TestCase):
    def test_all_engine_patterns_and_mode_settings_are_available(self):
        self.assertEqual(r2_texture.PATTERN_NAMES,toolchain.TEXTURE_PATTERNS)
        params=toolchain.params_from_vars('texture',{'texture_mode':'FUZZY','texture_pattern':'SEAM_ZIP','texture_scale':10,'texture_zsize':10,'texture_amp':.35,'texture_fuzzy_thick':.4,'texture_fuzzy_density':65,'texture_seed':0,'texture_tilt':'ON','texture_blur':.3,'texture_map_mode':'ONCE','texture_map_pos':'TOP'})
        ok,errors=toolchain.validate_preset(toolchain.preset_from_jobs([{'tool':'texture','params':params}],'test'))
        self.assertTrue(ok,errors);self.assertEqual(0,params['seed']);self.assertEqual('FUZZY',params['mode']);self.assertEqual('SEAM_ZIP',params['pattern'])

    def test_map_is_private_for_each_branch_and_is_used_after_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            image=root/'map.png';Image.new('L',(16,16),120).save(image)
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,texture_map='map.png',
                toolchain_chain='cake:zoff=1.5,part=BOTH,reorient=0|texture:pattern=MAP,scale_mm=10,zsize_mm=5,depth_mm=0.35,mode=BUMPS,map_mode=ONCE,map_pos=TOP')
            rig.cmd('TOOLCHAIN_APPLY');request=q.pending.get_nowait();intake.persist(*request)
            db=DurableQueue(data);jid,_,snap=db.queued()[0]
            original=Path(intake.resolve_snapshot(str(root),snap['map_copy'])).read_bytes()
            image.unlink();payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            def env_for(db):
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<texture chain>','exec'),env)
                return state,reg,env
            state,reg,env=env_for(db);env['_spawn_job']('Toolchain','parent',env['_durable_job']('toolchain',payload),replay_id=jid);rid=state['job_ids']['parent']
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))
            children=db.queued();self.assertEqual(2,len(children));maps=[]
            for _,_,p in children:
                f=Path(intake.resolve_snapshot(str(root),p['chain_map_copy']));maps.append(f);self.assertEqual(original,f.read_bytes())
            self.assertNotEqual(maps[0],maps[1]);Path(src).unlink();db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,env=env_for(db);ids=[]
            for child,kind,p in db.queued():
                env['_spawn_job']('Toolchain',child,env['_durable_job'](kind,p),replay_id=child);ids.append(state['job_ids'][child])
            with self.assertRaises(StopWorker):env['_job_worker']()
            results=[reg.get(i) for i in ids]
            self.assertEqual(['succeeded','succeeded'],[x['state'] for x in results],results)
            self.assertTrue(all(Path(x['outputs'][0]).is_file() for x in results))
            names={Path(x['outputs'][0]).stem for x in results}
            self.assertEqual(2,len(names))
            self.assertTrue(any('-TexMAP-CutU-' in name for name in names),names)
            self.assertTrue(any('-TexMAP-CutL-' in name for name in names),names)
            self.assertTrue(all(not x.exists() for x in maps))

    def test_fuzzy_map_does_not_require_image(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'x.gcode').write_text('G1 X1 E1\n')
            values={'toolchain_file':'x.gcode','toolchain_chain':'texture:pattern=MAP,mode=FUZZY,scale_mm=10,zsize_mm=10,depth_mm=0.3'}
            intake.persist(str(root),'toolchain',values,'a'*32)
            db=DurableQueue(data);self.addCleanup(db.close)
            self.assertIsNone(db.queued()[0][2]['map_copy'])

    def test_preset_map_snapshot_and_unrelated_chain_do_not_depend_on_map(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'x.gcode').write_text('G1 X1 E1\n')
            Image.new('L',(8,8),40).save(root/'m.png')
            preset=toolchain.preset_from_jobs([{'tool':'texture','params':{'pattern':'MAP','scale_mm':10,'zsize_mm':10,'depth_mm':.3}}],'test')
            (root/'preset.json').write_text(json.dumps(preset))
            values={'toolchain_file':'x.gcode','toolchain_preset':'preset.json','toolchain_texture_map':'m.png'}
            intake.persist(str(root),'toolchain',values,'b'*32)
            db=DurableQueue(data);self.addCleanup(db.close);snap=db.queued()[0][2]
            self.assertTrue(Path(intake.resolve_snapshot(str(root),snap['map_copy'])).is_file())
            (root/'m.png').unlink()
            self.assertTrue(pp._intake_payload('toolchain',snap,str(root))['chain_map_copy'])
            values={'toolchain_file':'x.gcode','toolchain_chain':'twist:deg=1','toolchain_texture_map':'deleted.png'}
            intake.persist(str(root),'toolchain',values,'c'*32)
            self.assertEqual(2,len(db.queued()))

    def test_missing_map_fails_before_commit(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'x.gcode').write_text('G1 X1 E1\n')
            values={'toolchain_file':'x.gcode','toolchain_chain':'texture:pattern=MAP,scale_mm=10,zsize_mm=10,depth_mm=0.3'}
            with self.assertRaisesRegex(ValueError,'MAP'):intake.persist(str(root),'toolchain',values,'d'*32)
            db=DurableQueue(data);self.addCleanup(db.close);self.assertEqual([],db.queued())
            self.assertFalse((Path(data)/'.r2-queue-inputs'/('d'*32)).exists())

    def test_mode_and_relief_options_reach_texture_engine_unchanged(self):
        from types import SimpleNamespace
        import shutil
        calls=[]
        def apply(src,out_dir,**kwargs):
            calls.append(kwargs);dest=Path(out_dir)/'textured.gcode';shutil.copyfile(src,dest)
            return str(dest),{}
        with tempfile.TemporaryDirectory() as data:
            source=Path(data)/'src.gcode';source.write_text('G1 X1 E1\n')
            pp_stub=SimpleNamespace(_bed_limits=lambda p:(0,0,220,220),_job_tick=lambda **kw:None)
            tex_stub=SimpleNamespace(apply_texture=apply)
            params={'pattern':'SEAM_ZIP','mode':'FUZZY','seed':0,'fuzzy_thick':.45,'fuzzy_density':65,
                    'tilt':'ON','blur':.2,'scale_mm':10,'zsize_mm':10,'depth_mm':.3}
            with patch.object(toolchain_steps,'_engines',return_value=(pp_stub,tex_stub)):
                runner=toolchain_steps.system_step_runner('texture',params)
                runner({},str(source),str(Path(data)/'result.gcode'))
            self.assertEqual(('FUZZY','SEAM_ZIP',0,.45,65,True,.2),tuple(calls[0][k] for k in ('mode','bump_pattern','seed','fuzzy_thick','fuzzy_density','tilt','blur')))

    def test_map_before_branch_is_used_in_common_prefix(self):
        import shutil
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=str(root))
            image=root/'map.png';Image.new('L',(8,8),70).save(image)
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables'].update(preview_file=Path(src).name,texture_map='map.png',
                toolchain_chain='texture:pattern=MAP,scale_mm=10,zsize_mm=5,depth_mm=0.35,mode=BUMPS|cake:zoff=1.5,part=BOTH,reorient=0')
            rig.cmd('TOOLCHAIN_APPLY');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(data);self.addCleanup(db.close);jid,_,snap=db.queued()[0]
            payload=pp._intake_payload('toolchain',snap,str(root));db.upgrade_intake(jid,'toolchain',payload);image.unlink()
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job']);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<map prefix>','exec'),env)
            seen=[]
            def texture(src,out_dir,**kwargs):
                seen.append(Path(kwargs['map_file']).read_bytes());dest=Path(out_dir)/'texture.gcode';shutil.copyfile(src,dest);return str(dest),{}
            from types import SimpleNamespace
            with patch.object(toolchain_steps,'_engines',return_value=(pp,SimpleNamespace(apply_texture=texture))):
                env['_spawn_job']('Toolchain','parent',env['_durable_job']('toolchain',payload),replay_id=jid);rid=state['job_ids']['parent']
                with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid));self.assertEqual(1,len(seen));self.assertTrue(seen[0].startswith(b'\x89PNG'))
            self.assertEqual(2,len(db.queued()))

    def test_displacement_map_engine_reads_selected_image(self):
        with tempfile.TemporaryDirectory() as data:
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=data)
            image=Path(data)/'depth.png';Image.new('L',(12,12),180).save(image)
            params={'pattern':'MAP','mode':'DISPLACE','delta_mm':2.,'scale_mm':10,'zsize_mm':5,'depth_mm':.3,
                    'map_mode':'TILE','map_pos':'CENTER'}
            result=Path(data)/'result.gcode'
            toolchain_steps.system_step_runner('texture',params,texture_map=str(image))({},src,str(result))
            self.assertTrue(result.is_file());self.assertIn('R2-TEXTURE',result.read_text())
