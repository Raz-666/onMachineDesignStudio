"""Canonical G-code syntax is equivalent before all pre-print modifiers."""
import tempfile
import unittest
from pathlib import Path
import r2_postproc as pp
import r2_texture as tx
import r2_transform_safety as safe

STANDARD = '''G90
M82
G92 E0
G0 X40 Y40 Z1
;TYPE:Outer wall
G1 X60 Y40 E1 F900 ; edge
G3 X60 Y60 I0 J10 E2 Z2 ; arc
G1 X40 Y60 E3
G91
G1 X0 Y-20 E1
G90
G1 X40 Y40 E5
'''
COMPACT = '''  g90
 m82
 g92e+0
 g0x+40y40z1
;TYPE:Outer wall
 g1x60y40e+1f900 ; edge
 g3 x60y60i0j+10e2z+2 ; arc
 g1x40y60e3
 g91
 g1x+0y-20e1
 g90
 g1x40y40e5
'''

class CompactSyntax(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_normalizer_is_strict_and_preserves_unrelated_commands(self):
        self.assertEqual('G1 X1 Y-2 E0.5 ; hello\n',safe._canonical_motion_line(' g1x+1y-2e+.5 ; hello\n').replace('E.5','E0.5'))
        for text in ('G10 L2\n','SET_GCODE_OFFSET X=1\n','G1 X1Q2\n','G1 X1 X2\n'):
            # Duplicates must remain duplicates and be caught by preflight.
            out=safe._canonical_motion_line(text)
            self.assertEqual(text,out)
        self.assertEqual('G1 X1 Y2',safe._canonical_motion_line(' g1x1y2'))
    def test_equivalent_compact_geometry_for_all_modifiers(self):
        for name in ('scale','twist','mirror','texture'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                root=Path(d);a=root/'compact.gcode';b=root/'standard.gcode'
                a.write_text(COMPACT);b.write_text(STANDARD)
                if name=='texture':
                    fn=tx.apply_texture;kwargs={'mode':'BUMPS','seed':11}
                else:
                    fn=getattr(pp,'apply_'+name)
                    kwargs={'sx':1.2,'sy':1} if name=='scale' else ({'deg':30} if name=='twist' else {})
                p,_=fn(str(a),out_dir=str(root),**kwargs);q,_=fn(str(b),out_dir=str(root),**kwargs)
                body=lambda x:Path(x).read_text().split('G90\n',1)[1]
                self.assertEqual(body(p),body(q));self.assertEqual(COMPACT,a.read_text())
                self.assertFalse(any(x.name.startswith('.r2-') for x in root.iterdir()))
    def test_reject_unknown_parameters_and_duplicate_axes(self):
        for case in ('G1 X1Q2 E.1','G1 X1 X2 Y2','G1X1Y2E.1Q0'):
            for name in ('scale','twist','mirror','texture'):
                with self.subTest(case=case,name=name), tempfile.TemporaryDirectory() as d:
                    root=Path(d);source=root/'part.gcode';source.write_text(STANDARD+'\n'+case+'\n')
                    fn=tx.apply_texture if name=='texture' else getattr(pp,'apply_'+name)
                    with self.assertRaisesRegex(ValueError,'no output published'):
                        fn(str(source),out_dir=str(root))
                    self.assertEqual(['part.gcode'],[p.name for p in root.iterdir()])
    def test_map_fallback_uses_original_source_directory(self):
        from PIL import Image
        p=self.root/'part.gcode';p.write_text(COMPACT)
        Image.new('L',(8,8),100).save(self.root/'map.png')
        result,info=tx.apply_texture(str(p),out_dir=str(self.root),mode='BUMPS',
                 bump_pattern='MAP',map_file='missing-subdir/map.png')
        self.assertTrue(Path(result).is_file());self.assertEqual('MAP',info['pattern'])
    def test_object_selective_mirror_preserves_other_object_geometry(self):
        p=self.root/'part.gcode';p.write_text('g90\nm83\ng0x20y20z1\n'
           'EXCLUDE_OBJECT_START NAME=A\ng0x20y20\ng3x40i10j0e1 ;a\nEXCLUDE_OBJECT_END NAME=A\n'
           'g0x70y20\nEXCLUDE_OBJECT_START NAME=B\ng0x70y20\ng3x90i10j0e1 ;b\nEXCLUDE_OBJECT_END NAME=B\n')
        output,_=pp.apply_mirror(str(p),obj='A',out_dir=str(self.root))
        text=Path(output).read_text();self.assertIn('G3 X90 I10 J0 E1 ;b',text)
        self.assertNotIn('G3 X40 I10 J0 E1 ;a',text)
    def test_chain_uses_converted_previous_output(self):
        import toolchain_steps
        src=self.root/'part.gcode';src.write_text(COMPACT)
        for i,(tool,params) in enumerate((('scale',{'x':120,'y':100}),('twist',{'deg':30}),('mirror',{'axis':'x'}))):
            out=self.root/('step%d.gcode'%i)
            toolchain_steps.system_step_runner(tool,params,bed=(0,0,220,220))({},str(src),str(out))
            self.assertTrue(out.is_file());src=out
        self.assertIn('R224 mirror',src.read_text())
    def test_source_mutation_during_private_conversion_never_publishes(self):
        from unittest.mock import patch
        source=self.root/'part.gcode';source.write_text(COMPACT)
        original=tx._apply_texture_impl
        def mutate(*a,**kw):
            result=original(*a,**kw);source.write_text(COMPACT+'; changed\n');return result
        with patch.object(tx,'_apply_texture_impl',side_effect=mutate):
            with self.assertRaisesRegex(ValueError,'source changed'):
                tx.apply_texture(str(source),out_dir=str(self.root),mode='BUMPS')
        self.assertEqual(['part.gcode'],[p.name for p in self.root.iterdir()])
    def test_queue_snapshots_replay_compact_syntax_after_restart(self):
        import ast, copy
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        root=self.root/'gcodes';root.mkdir();p=root/'part.gcode';p.write_text(COMPACT)
        rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
        rig.p['save_variables']['variables']['preview_file']='part.gcode'
        for cmd in ('SCALE_APPLY X=120 Y=100','TWIST_APPLY DEG=30','MIRROR_APPLY AXIS=X','TEXTURE_APPLY FILE=part.gcode MODE=DISPLACE PATTERN=RIDGES DELTA=2'):
            rig.cmd(cmd);intake.persist(*q.pending.get_nowait())
        db=DurableQueue(str(self.root))
        for jid,raw,snap in db.queued():
            kind=raw.split(':',1)[1];db.upgrade_intake(jid,kind,pp._intake_payload(kind,snap,str(root)))
        p.unlink();db.close();db=DurableQueue(str(self.root));self.addCleanup(db.close)
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<compact replay>','exec'),env)
        ids=[]
        for jid,kind,payload in db.queued():
            env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
        with self.assertRaises(StopWorker):env['_job_worker']()
        results=[reg.get(j) for j in ids]
        self.assertEqual(['succeeded']*4,[r['state'] for r in results],results)
        self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in results))
    def test_malformed_compact_modes_do_not_bypass_preflight(self):
        for case in ('M82E0','m83garbage','M200D1'):
            for name in ('scale','twist','mirror','texture'):
                with self.subTest(case=case,name=name), tempfile.TemporaryDirectory() as d:
                    root=Path(d);source=root/'part.gcode';source.write_text(STANDARD+'\n'+case+'\n')
                    fn=tx.apply_texture if name=='texture' else getattr(pp,'apply_'+name)
                    with self.assertRaisesRegex(ValueError,'no output published'):
                        fn(str(source),out_dir=str(root))
                    self.assertEqual(['part.gcode'],[p.name for p in root.iterdir()])
