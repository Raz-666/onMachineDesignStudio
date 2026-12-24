"""Modal XY expansion, geometry equivalence and source immutability."""
import ast,copy,tempfile,unittest
from pathlib import Path
import r2_texture as tx

class PartialXY(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def test_expansion_preserves_comments_feed_and_unknown_coordinates(self):
        p=self.root/'p.gcode';p.write_text('G90\nG1 X1 E1 ; before Y\nG0 Y2\nG1 X3 E.2 F900 ; wall\nG1 E-.1\nG1 Y4 E.3\nG2 I1 J0 E.1 ; circle\n')
        with tx._TextureExpandedSource(p) as f: lines=list(f)
        self.assertEqual('G1 X1 E1 ; before Y\n',lines[1])
        self.assertEqual('G0 Y2 X1\n',lines[2]);self.assertEqual('G1 X3 E.2 F900 Y2 ; wall\n',lines[3])
        self.assertEqual('G1 E-.1\n',lines[4]);self.assertEqual('G1 Y4 E.3 X3\n',lines[5])
        self.assertEqual('G2 I1 J0 E.1 X3 Y4 ; circle\n',lines[6])
    def fixture(self,absolute):
        v=['1','2','3','4','5','6'] if absolute else ['1']*6
        return ('G90\n'+('M82\nG92 E0\n' if absolute else 'M83\n')+
          'G0 X20 Y20 Z.2\n;TYPE:External perimeter\n'+
          'G1 X60 E%s F1200 ;a\nG1 Y40 E%s ;b\nG1 X20 E%s ;c\nG1 Y20 E%s ;d\nG2 X40 I10 J0 E%s ;arc\nG3 I-10 J0 E%s ;circle\nPRINT_END\n'%tuple(v))
    def test_partial_and_explicit_same_geometry_and_flow_in_all_modes(self):
        for absolute in (False,True):
            partial=self.root/('a.gcode' if absolute else 'r.gcode');partial.write_text(self.fixture(absolute))
            with tx._TextureExpandedSource(partial) as f: explicit=''.join(f)
            full=self.root/'full.gcode';full.write_text(explicit)
            for mode in ('FUZZY','BUMPS','DISPLACE'):
                a,info=tx.apply_texture(str(partial),out_dir=str(self.root),mode=mode,bump_amp=1.5,seed=42)
                b,_=tx.apply_texture(str(full),out_dir=str(self.root),mode=mode,bump_amp=1.5,seed=42)
                body=lambda path:Path(path).read_text().split('G90\n',1)[1]
                self.assertEqual(body(a),body(b),msg=(absolute,mode))
                self.assertGreater(info['shifted'],0);self.assertEqual(2,info['arcs_flattened'])
            self.assertEqual(self.fixture(absolute),partial.read_text())
    def test_short_multi_object_paths_both_get_own_context(self):
        p=self.root/'multi.gcode';p.write_text('G90\nM83\nEXCLUDE_OBJECT_DEFINE NAME=A CENTER=30,30\nEXCLUDE_OBJECT_DEFINE NAME=B CENTER=80,30\n'
           'G0 X20 Y20 Z.2\nEXCLUDE_OBJECT_START NAME=A\n;TYPE:External perimeter\n;FIRST_A\nG1 X40 E1\n;SECOND_A\nG1 Y40 E1\nEXCLUDE_OBJECT_END NAME=A\n'
           'G0 X70 Y20\nEXCLUDE_OBJECT_START NAME=B\n;TYPE:Sparse infill\n;FIRST_B\nG1 X90 E1\n;SECOND_B\nG1 Y40 E1\nEXCLUDE_OBJECT_END NAME=B\n')
        out,info=tx.apply_texture(str(p),out_dir=str(self.root),mode='DISPLACE',bump_amp=2)
        text=Path(out).read_text();a=text.split('EXCLUDE_OBJECT_START NAME=A')[1].split('EXCLUDE_OBJECT_END')[0]
        b=text.split('EXCLUDE_OBJECT_START NAME=B')[1].split('EXCLUDE_OBJECT_END')[0]
        self.assertGreater(len([l for l in a.split(';FIRST_A')[1].split(';SECOND_A')[0].splitlines() if l.startswith('G1 X')]),2)
        self.assertGreater(len([l for l in b.split(';FIRST_B')[1].split(';SECOND_B')[0].splitlines() if l.startswith('G1 X')]),2)
        self.assertGreater(info['shifted'],0)
    def test_queue_replays_partial_xy_input_after_restart(self):
        import r2_queue_intake as intake
        import r2_postproc as pp
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        root=self.root/'gcodes';root.mkdir();p=root/'src.gcode';p.write_text(self.fixture(True))
        rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
        rig.p['save_variables']['variables']['preview_file']='src.gcode'
        rig.cmd('TEXTURE_APPLY FILE=src.gcode MODE=DISPLACE PATTERN=RIDGES DELTA=2')
        intake.persist(*q.pending.get_nowait());db=DurableQueue(str(self.root));jid,_,snap=db.queued()[0]
        payload=pp._intake_payload('texture',snap,str(root));db.upgrade_intake(jid,'texture',payload);p.unlink();db.close()
        db=DurableQueue(str(self.root));self.addCleanup(db.close);state,reg,msg,env=QueueLifecycle().make_queue(root)
        state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<partial replay>','exec'),env)
        jid,kind,payload=db.queued()[0];env['_spawn_job']('Texture',jid,env['_durable_job'](kind,payload),replay_id=jid)
        job=state['job_ids'][jid]
        with self.assertRaises(StopWorker):env['_job_worker']()
        result=reg.get(job);self.assertEqual('succeeded',result['state'],result)
        self.assertTrue(Path(result['outputs'][0]).is_file())
    def test_reapply_to_generated_file_and_chain_step(self):
        import toolchain_steps
        src=self.root/'first.gcode';src.write_text(self.fixture(False))
        first,_=tx.apply_texture(str(src),out_dir=str(self.root),mode='BUMPS',bump_amp=.35)
        second,_=tx.apply_texture(first,out_dir=str(self.root),mode='BUMPS',bump_amp=.35)
        self.assertTrue(Path(second).is_file());self.assertNotEqual(first,second)
        result=self.root/'chain.gcode'
        step=toolchain_steps.system_step_runner('texture',{'pattern':'RIDGES','mode':'BUMPS','scale_mm':10,'zsize_mm':10,'depth_mm':.35})
        step({},str(src),str(result));self.assertTrue(result.is_file())
        self.assertIn('; R2-TEXTURE',result.read_text())
