"""Real Scale/Twist/Mirror on partial, circular and signed-E arcs."""
import ast,copy,re,tempfile,unittest
from pathlib import Path
import r2_postproc as pp
import r2_texture as tx

class TransformModalArcs(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def source(self,absolute=False):
        mode='M82\nG92 E-3\n' if absolute else 'M83\n'
        es=['-2','-1.5','-1.75','-1'] if absolute else ['1','.5','-.25','.75']
        return ('G90\n'+mode+'G1 X40 Y40 Z.2\nG3 X60 I10 J0 E%s F900 ;half\n'
                'G3 I-10 J0 E%s F900 ;circle\nG3 Y60 I0 J10 E%s F900 ;wipe\n'
                'G1 X40 Y60 E%s F800\n'%tuple(es))
    def test_partial_circle_and_signed_arc_e_in_three_tools(self):
        for absolute in (False,True):
            src=self.root/'part.gcode';src.write_text(self.source(absolute))
            for name in ('scale','twist','mirror'):
                args={'sx':1.5,'sy':1} if name=='scale' else ({'deg':45} if name=='twist' else {})
                out,info=getattr(pp,'apply_'+name)(str(src),out_dir=str(self.root),**args)
                text=Path(out).read_text();self.assertEqual(3,info['arcs_flattened'])
                self.assertNotRegex(text,r'(?m)^G[23] ')
                for mark in ('half','circle','wipe'):self.assertEqual(1,text.count(';'+mark))
                self.assertEqual(self.source(absolute),src.read_text())
                # E must be continuous through negative/zero absolute positions
                # and preserve the retract on the third arc.
                if absolute:
                    vals=[];prev=-3
                    for line in text.splitlines():
                        g=tx._parse_move(line)
                        if g and g[4] is not None:vals.append(g[4]-prev);prev=g[4]
                    self.assertLess(min(vals),0);self.assertGreater(sum(vals),0)
                else:
                    vals=[g[4] for line in text.splitlines() if (g:=tx._parse_move(line)) and g[4] is not None]
                    self.assertLess(min(vals),0)
    def test_equivalence_to_explicit_xy_source(self):
        src=self.root/'p.gcode';src.write_text(self.source(False))
        with tx._TextureExpandedSource(src,arcs_only=True) as f:full=''.join(f)
        explicit=self.root/'e.gcode';explicit.write_text(full)
        for name in ('scale','twist','mirror'):
            args={'sx':1.2,'sy':1} if name=='scale' else ({'deg':45} if name=='twist' else {})
            a,_=getattr(pp,'apply_'+name)(str(src),out_dir=str(self.root),**args)
            b,_=getattr(pp,'apply_'+name)(str(explicit),out_dir=str(self.root),**args)
            ta=Path(a).read_text().split('G90\n',1)[1];tb=Path(b).read_text().split('G90\n',1)[1]
            self.assertEqual(ta,tb,name)
    def test_selective_mirror_keeps_other_object_partial_arc_unchanged(self):
        src=self.root/'p.gcode';src.write_text('G90\nM83\nG1 X20 Y20 Z.2\n'
          'EXCLUDE_OBJECT_START NAME=A\nG0 X20 Y20\nG3 X40 I10 J0 E1 ;a\nEXCLUDE_OBJECT_END NAME=A\n'
          'G0 X70 Y20\nEXCLUDE_OBJECT_START NAME=B\nG0 X70 Y20\nG3 X90 I10 J0 E1 ;b\nEXCLUDE_OBJECT_END NAME=B\n')
        out,_=pp.apply_mirror(str(src),obj='A',out_dir=str(self.root))
        text=Path(out).read_text();self.assertIn('G3 X90 I10 J0 E1 ;b',text)
        self.assertNotIn('G3 X40 I10 J0 E1 ;a',text)
    def test_queue_snapshots_three_jobs_and_replays(self):
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        root=self.root/'gcodes';root.mkdir();p=root/'part.gcode';p.write_text(self.source(False))
        rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
        rig.p['save_variables']['variables']['preview_file']='part.gcode'
        for command in ('SCALE_APPLY X=120 Y=100','TWIST_APPLY DEG=30','MIRROR_APPLY AXIS=X'):
            rig.cmd(command);intake.persist(*q.pending.get_nowait())
        db=DurableQueue(str(self.root))
        for jid,raw,snap in db.queued():
            kind=raw.split(':',1)[1];db.upgrade_intake(jid,kind,pp._intake_payload(kind,snap,str(root)))
        p.unlink();db.close();db=DurableQueue(str(self.root));self.addCleanup(db.close)
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<arc replay>','exec'),env)
        ids=[]
        for jid,kind,payload in db.queued():
            env['_spawn_job'](kind,jid,env['_durable_job'](kind,payload),replay_id=jid);ids.append(state['job_ids'][jid])
        with self.assertRaises(StopWorker):env['_job_worker']()
        results=[reg.get(j) for j in ids]
        self.assertEqual(['succeeded']*3,[r['state'] for r in results],results)
        self.assertTrue(all(Path(r['outputs'][0]).is_file() for r in results))
    def test_helical_arcs_interpolate_height_and_twist_and_scale_profiles(self):
        src=self.root/'helix.gcode';src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG3 X60 I10 J0 Z11 E10 F900 ;helix\n')
        for name in ('scale','twist','mirror'):
            args={'sx':1,'sy':1,'sxt':2,'syt':2} if name=='scale' else ({'deg':90} if name=='twist' else {})
            out,info=getattr(pp,'apply_'+name)(str(src),out_dir=str(self.root),**args)
            lines=[tx._parse_move(s) for s in Path(out).read_text().splitlines() if 'F900' in s]
            self.assertGreater(len(lines),5);zs=[g[3] for g in lines]
            self.assertGreater(zs[0],1);self.assertLess(zs[0],zs[-1]);self.assertAlmostEqual(11,zs[-1],places=3)
            self.assertEqual(sorted(zs),zs)
            if name=='twist':
                self.assertEqual((1.,11.),info['zrange'])
                self.assertAlmostEqual(sum(g[4] for g in lines),10,places=5)
                # top is rotated through 90 degrees about the computed center
                self.assertNotAlmostEqual(lines[-1][2],lines[0][2],places=2)
            if name=='mirror':self.assertAlmostEqual(sum(g[4] for g in lines),10,places=5)
            if name=='scale':self.assertGreater(sum(g[4] for g in lines),10)
    def test_chained_scale_twist_mirror_uses_preceding_output(self):
        import toolchain_steps
        src=self.root/'part.gcode';src.write_text(self.source(False))
        for i,(tool,params) in enumerate((('scale',{'x':120,'y':100}),('twist',{'deg':30}),('mirror',{'axis':'x'}))):
            dst=self.root/('step%d.gcode'%i)
            toolchain_steps.system_step_runner(tool,params,bed=(0,0,220,220))({},str(src),str(dst))
            self.assertTrue(dst.is_file());src=dst
        self.assertIn('R224 mirror',src.read_text())
