"""Height-varying scale geometry and area-flow oracles."""
import tempfile
import unittest
from pathlib import Path
import r2_postproc as pp
import r2_texture as tx

class ScaleHeightProfile(unittest.TestCase):
    def make(self,text,**kwargs):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        src=root/'part.gcode';src.write_text(text)
        out,info=pp.apply_scale(str(src),out_dir=str(root),**kwargs)
        self.assertEqual(text,src.read_text())
        return Path(out).read_text(),info

    def test_linear_taper_integrates_area_and_segments_curve(self):
        for reverse in (False,True):
            with self.subTest(reverse=reverse):
                z0,z1=(11,1) if reverse else (1,11)
                text,info=self.make(f'G90\nM83\nG0 X40 Y40 Z{z0}\nG1 X60 Y40 Z{z1} E10 F900 ; rise\n',sx=1,sy=1,sxt=2,syt=2)
                moves=[tx._parse_move(line) for line in text.splitlines() if line.startswith('G1 X') and 'F900' in line]
                self.assertGreater(len(moves),20)
                self.assertAlmostEqual(sum(m[4] for m in moves),10*7/3,delta=.01)
                self.assertEqual(1,text.count('; rise'))
                self.assertAlmostEqual(z1,moves[-1][3],places=3)
                self.assertTrue(info['taper'])

    def test_middle_point_with_extreme_positions_is_integrated(self):
        for pos in (.1,20,80,99.9):
            with self.subTest(pos=pos):
                text,_=self.make('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n',
                    sx=1,sy=1,scale_xy_mid_x=2,scale_xy_mid_y=2,scale_xy_mid_pos=pos,scale_xy_curve='linear')
                moves=[tx._parse_move(line) for line in text.splitlines() if line.startswith('G1 X') and 'F900' in line]
                self.assertAlmostEqual(sum(m[4] for m in moves),10*7/3,delta=.02)
                peak=1+10*pos/100
                self.assertTrue(any(abs(m[3]-peak)<=.001 for m in moves))

    def test_bezier_profile_area_integral_and_retraction(self):
        text,_=self.make('G90\nM83\nG0 X40 Y40 Z1\nG1 E-1\nG1 X60 Y40 Z11 E3 F900\n',
            sx=1,sy=1,scale_xy_mid_x=2,scale_xy_mid_y=2,scale_xy_mid_pos=50,scale_xy_curve='bezier')
        moves=[tx._parse_move(line) for line in text.splitlines() if line.startswith('G1 X') and 'F900' in line]
        debt=1.;expected=0.;zprevious=1.;total=len(moves)
        for m in moves:
            t=((zprevious+m[3])/2-1)/10;u=t*2 if t<=.5 else (1-t)*2
            f=1+u*u*(3-2*u);amount=3/total;recovery=min(debt,amount);debt-=recovery
            expected+=recovery+(amount-recovery)*f*f;zprevious=m[3]
        self.assertAlmostEqual(sum(m[4] for m in moves),expected,delta=.02)
        self.assertIn('G1 E-1.00000',text)

    def test_helix_integrates_local_area_and_absolute_e_resets(self):
        source=('G90\nM82\nG92 E0\nG0 X40 Y40 Z1\nG3 X60 I10 J0 Z11 E10 F900\n'
                'G1 E9 F100\nG1 E10 F100\nG92 E0\nG1 X40 Y40 E2 F800\n')
        text,_=self.make(source,sx=1,sy=1,sxt=2,syt=2)
        arc=[tx._parse_move(line) for line in text.splitlines() if line.startswith('G1 X') and 'F900' in line]
        self.assertGreater(len(arc),40);self.assertAlmostEqual(arc[-1][4],10*7/3,delta=.015)
        rest=[tx._parse_move(line)[4] for line in text.splitlines() if line.startswith('G1 E') and 'F100' in line]
        self.assertAlmostEqual(arc[-1][4]-rest[0],1,places=5);self.assertAlmostEqual(rest[1]-rest[0],1,places=5)
        last=[tx._parse_move(line) for line in text.splitlines() if line.startswith('G1 X') and 'F800' in line]
        self.assertAlmostEqual(last[-1][4],8,places=5)

    def test_z_only_realigns_before_following_wall(self):
        source='G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 E1\nG1 Z11 E-.5 F600\nG1 X40 Y40 E1 F800\n'
        text,_=self.make(source,sx=1,sy=1,sxt=2,syt=2)
        self.assertRegex(text,r'G1 Z11\.000 E-0\.50000 F600\nG0 X[\d.]+ Y[\d.]+ ; R2 scale height alignment\n')
        last=[tx._parse_move(line) for line in text.splitlines() if line.startswith('G1 X') and 'F800' in line]
        self.assertAlmostEqual(last[-1][4],2.5,places=5)
    def test_queue_restart_and_toolchain_keep_profile(self):
        import ast,copy
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'part.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            rig,q=IntakeTests().rig(root);v=rig.p['save_variables']['variables']
            v.update(preview_file=src.name,scale_xy_mid_x=200,scale_xy_mid_y=200,scale_xy_mid_pos=20,scale_xy_mid_curve='linear')
            rig.cmd('SCALE_APPLY X=100 Y=100');intake.persist(*q.pending.get_nowait())
            v.update(scale_xy_mid_x=0,scale_xy_mid_y=0)
            db=DurableQueue(d);jid,raw,snap=db.queued()[0];payload=pp._intake_payload('scale',snap,str(root));db.upgrade_intake(jid,'scale',payload)
            src.unlink();db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<scale queue>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('scale',jid,env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            output=Path(result['outputs'][0]);moves=[tx._parse_move(line) for line in output.read_text().splitlines() if line.startswith('G1 X') and 'F900' in line]
            self.assertGreater(len(moves),40);self.assertAlmostEqual(sum(m[4] for m in moves),10*7/3,delta=.02)
            import toolchain_steps
            final=root/'chain.gcode';toolchain_steps.system_step_runner('twist',{'deg':30},bed=(0,0,220,220))({},str(output),str(final))
            self.assertTrue(final.is_file());self.assertIn('R216 twist',final.read_text())

    def test_failure_and_cancel_do_not_publish_or_modify_input(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'part.gcode';source='G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10\n';src.write_text(source)
            with patch.object(pp,'_job_tick',side_effect=RuntimeError('cancelled')):
                with self.assertRaisesRegex(RuntimeError,'cancelled'):
                    pp.apply_scale(str(src),sx=1,sy=1,sxt=2,syt=2,out_dir=str(root))
            self.assertEqual(source,src.read_text());self.assertEqual(['part.gcode'],[p.name for p in root.iterdir()])
