"""Relative XYZ conversion with Klipper's independent M82/M83 semantics."""
import ast,copy,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
import r2_transform_safety as safety

RELATIVE = '''G90
M82
G92 E0
G0 X20 Y20 Z1
G1 X30 Y20 E1
G91 ; relative
G1 X10 Y0 E.5
G1 Y10 Z1 E.5
G3 X-10 Y0 I-5 J0 Z1 E1 F900 ; helix
M82
G1 X-10 E-.4
G90
G1 X20 Y20 E3
M83
G91
G1 X5 Y0 E.2
G90
G1 X30 Y20 E.2
'''
EXPLICIT = '''G90
M82
G92 E0
G0 X20 Y20 Z1
G1 X30 Y20 E1
G90 ; relative
M83
G1 X40 Y20 E.5
G1 Y30 Z2 E.5
G3 X30 Y30 I-5 J0 Z3 E1 F900 ; helix
M83
G1 X20 E-.4
G90
M82
G1 X20 Y20 E3
M83
G90
M83
G1 X25 Y20 E.2
G90
M83
G1 X30 Y20 E.2
'''
class RelativeXYZ(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_normalization_and_mode_oracle(self):
        p=self.root/'p.gcode';p.write_text(RELATIVE)
        work=self.root/'work';work.mkdir()
        normalized=Path(safety.normalize_relative_xyz(p,work,'scale'))
        self.assertEqual(EXPLICIT,normalized.read_text())
        self.assertEqual(RELATIVE,p.read_text())
    def test_all_tools_match_equivalent_absolute_file(self):
        p=self.root/'part.gcode';p.write_text(RELATIVE)
        q=self.root/'explicit.gcode';q.write_text(EXPLICIT)
        for name in ('scale','twist','mirror'):
            opts={'sx':1.2,'sy':1} if name=='scale' else ({'deg':30} if name=='twist' else {})
            a,_=getattr(pp,'apply_'+name)(str(p),out_dir=str(self.root),**opts)
            b,_=getattr(pp,'apply_'+name)(str(q),out_dir=str(self.root),**opts)
            body=lambda path:Path(path).read_text().split('G90\n',1)[1]
            self.assertEqual(body(a),body(b),name)
            self.assertEqual(RELATIVE,p.read_text())
            self.assertFalse(any(x.name.startswith('.r2-transform-') for x in self.root.iterdir()))
    def test_unknown_initial_position_fails_without_publication(self):
        p=self.root/'part.gcode';p.write_text('G90\nM83\nG91\nG1 X10 E1\n')
        for name in ('scale','twist','mirror'):
            opts={'sx':1.2} if name=='scale' else ({'deg':30} if name=='twist' else {})
            with self.assertRaisesRegex(ValueError,'unknown starting position'):
                getattr(pp,'apply_'+name)(str(p),out_dir=str(self.root),**opts)
            self.assertEqual(['part.gcode'],[x.name for x in self.root.iterdir()])
    def test_transform_queue_snapshot_restart_with_relative_xyz(self):
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        root=self.root/'gcodes';root.mkdir();p=root/'part.gcode';p.write_text(RELATIVE)
        rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
        rig.p['save_variables']['variables']['preview_file']='part.gcode'
        for cmd in ('SCALE_APPLY X=120 Y=100','TWIST_APPLY DEG=30','MIRROR_APPLY AXIS=X','TEXTURE_APPLY FILE=part.gcode MODE=DISPLACE PATTERN=RIDGES DELTA=2'):
            rig.cmd(cmd);intake.persist(*q.pending.get_nowait())
        db=DurableQueue(str(self.root))
        for jid,raw,snap in db.queued():
            kind=raw.split(':',1)[1];db.upgrade_intake(jid,kind,pp._intake_payload(kind,snap,str(root)))
        p.unlink();db.close();db=DurableQueue(str(self.root));self.addCleanup(db.close)
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<relative replay>','exec'),env)
        ids=[]
        for jid,kind,payload in db.queued():
            env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
        with self.assertRaises(StopWorker):env['_job_worker']()
        results=[reg.get(j) for j in ids];self.assertEqual(['succeeded']*4,[r['state'] for r in results],results)
        self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in results))

    def test_texture_relative_xyz_matches_absolute_and_keeps_source(self):
        import r2_texture as tx
        p=self.root/'part.gcode';p.write_text(RELATIVE)
        q=self.root/'explicit.gcode';q.write_text(EXPLICIT)
        for mode in ('FUZZY','BUMPS','DISPLACE'):
            a,_=tx.apply_texture(str(p),out_dir=str(self.root),mode=mode,bump_amp=1.5,seed=11)
            b,_=tx.apply_texture(str(q),out_dir=str(self.root),mode=mode,bump_amp=1.5,seed=11)
            body=lambda path:Path(path).read_text().split('G90\n',1)[1]
            self.assertEqual(body(a),body(b),mode)
            self.assertEqual(RELATIVE,p.read_text())
            self.assertFalse(any(x.name.startswith('.r2-texture-') for x in self.root.iterdir()))

    def test_texture_source_change_in_private_build_never_publishes(self):
        import r2_texture as tx
        from unittest.mock import patch
        p=self.root/'part.gcode';p.write_text(RELATIVE)
        real=tx._apply_texture_impl
        def change(*args,**kwargs):
            result=real(*args,**kwargs)
            p.write_text(RELATIVE+'; external change\n')
            return result
        with patch.object(tx,'_apply_texture_impl',side_effect=change):
            with self.assertRaisesRegex(ValueError,'source changed'):
                tx.apply_texture(str(p),out_dir=str(self.root),mode='BUMPS')
        self.assertEqual(['part.gcode'],[x.name for x in self.root.iterdir()])
    def test_g91_before_explicit_e_mode_uses_klipper_default(self):
        p=self.root/'p.gcode';p.write_text('G90\nG0 X20 Y20 Z1\nG91\nG1 X10 E1\nG90\n')
        work=self.root/'work';work.mkdir()
        text=Path(safety.normalize_relative_xyz(p,work,'texture')).read_text()
        self.assertIn('G90\nM83\nG1 X30 E1\nG90\nM82\n',text)
    def test_relative_texture_map_resolves_next_to_original(self):
        from PIL import Image
        import r2_texture as tx
        p=self.root/'part.gcode';p.write_text(RELATIVE)
        Image.new('L',(8,8),100).save(self.root/'map.png')
        out,info=tx.apply_texture(str(p),out_dir=str(self.root),mode='DISPLACE',
                                  bump_pattern='MAP',map_file='map.png',bump_amp=1.5)
        self.assertTrue(Path(out).is_file());self.assertEqual('MAP',info['pattern'])
    def test_cancellation_removes_private_normalization(self):
        p=self.root/'p.gcode';p.write_text(RELATIVE*4000)
        calls=[0]
        def tick():
            calls[0]+=1
            if calls[0] >= 2:raise RuntimeError('cancelled')
        import r2_texture as tx
        with self.assertRaisesRegex(RuntimeError,'cancelled'):
            tx.apply_texture(str(p),out_dir=str(self.root),mode='BUMPS',tick=tick)
        self.assertEqual(['p.gcode'],[x.name for x in self.root.iterdir()])
    def test_custom_macro_and_eof_observe_original_relative_mode(self):
        p=self.root/'p.gcode';p.write_text('G90\nM82\nG0 X20 Y20 Z1\nG91\nG1 X10 E1\nMY_CUSTOM_MACRO\nG1 X10 E.5\n')
        work=self.root/'work';work.mkdir()
        text=Path(safety.normalize_relative_xyz(p,work,'scale')).read_text()
        self.assertIn('G91\nM82\nMY_CUSTOM_MACRO\nG90\nM83\n',text)
        self.assertTrue(text.endswith('G91\nM82\n'))
