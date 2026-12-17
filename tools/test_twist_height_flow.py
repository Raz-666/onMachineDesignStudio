"""Independent geometric flow and retraction checks for height-varying Twist."""
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_texture as tx

def parse(line):
    move=tx._parse_move(line)
    return (*move,tx._tok(line,'F')) if move else None

class TwistHeightFlow(unittest.TestCase):
    def run_twist(self,text,deg=90):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        src=root/'part.gcode';src.write_text(text)
        out,info=pp.apply_twist(str(src),deg=deg,out_dir=str(root))
        return Path(out).read_text(),info,root,src

    def test_zero_and_fractional_angles_are_real_reusable_results(self):
        from r2_output_names import insert_marker
        import toolchain_steps
        text='G90\nM83\nG0 X10 Y20 Z1\nG1 X210 Y20 E1\nG1 X210 Y200 Z2 E1\n'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'wide.gcode';src.write_text(text)
            # The rectangle fits but its diagonal exceeds this bed.
            result,info=pp.apply_twist(str(src),deg=0,out_dir=d,bed=(0,0,220,220))
            self.assertEqual('wide-T0.gcode',Path(result).name)
            self.assertEqual(text,src.read_text())
            second,_=pp.apply_twist(result,deg=0,out_dir=d,bed=(0,0,220,220))
            self.assertEqual('wide-T0-T0.gcode',Path(second).name)
            small=root/'small.gcode';small.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10\n')
            for deg,marker in ((.1,'T0p1'),(-.1,'Tm0p1'),(.5,'T0p5')):
                out,_=pp.apply_twist(str(small),deg=deg,out_dir=d)
                self.assertEqual('small-'+marker+'.gcode',Path(out).name)
                self.assertEqual('small-Mx-'+marker,insert_marker(Path(out).stem,'Mx'))
            final=root/'chain.gcode'
            toolchain_steps.system_step_runner('twist',{'deg':0},bed=(0,0,220,220))({},str(small),str(final))
            self.assertTrue(final.is_file())

    def test_zero_angle_persists_through_real_macro_intake(self):
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'part.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10\n')
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables']['preview_file']=src.name
            rig.cmd('TWIST_APPLY DEG=0');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(d);self.addCleanup(db.close)
            jid,_,snap=db.queued()[0];payload=pp._intake_payload('twist',snap,str(root))
            self.assertEqual(0,payload['args']['deg'])
            db.upgrade_intake(jid,'twist',payload);db.close();src.unlink()
            db=DurableQueue(d);self.addCleanup(db.close)
            import ast,copy
            from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS['_durable_job'])]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<twist zero restart>','exec'),env)
            jid,kind,payload=db.queued()[0]
            env['_spawn_job']('twist',jid,env['_durable_job'](kind,payload),replay_id=jid)
            rid=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            self.assertEqual('part-T0.gcode',Path(result['outputs'][0]).name)
            from r2_preview_data import is_preview
            self.assertTrue(is_preview(result['outputs'][0]+'.png.gcode'))

    def test_diagonal_height_changing_move_follows_curve_and_xy_flow(self):
        for deg in (90,-90,360):
            with self.subTest(deg=deg):
                text,info,_,_=self.run_twist('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900 ; spiral\n',deg)
                moves=[parse(line) for line in text.splitlines()]
                points=[m for m in moves if m and m[1] is not None and m[2] is not None]
                start=points[0];segments=[m for m in points if m[5]==900]
                self.assertGreater(len(segments),10)
                self.assertAlmostEqual(1,info['zrange'][0]);self.assertAlmostEqual(11,info['zrange'][1])
                xy=[(start[1],start[2])]+[(m[1],m[2]) for m in segments]
                distance=sum(math.dist(a,b) for a,b in zip(xy,xy[1:]))
                self.assertAlmostEqual(sum(m[4] for m in segments),10*distance/20,delta=.025)
                self.assertEqual(1,text.count('; spiral'))
                self.assertAlmostEqual(11,segments[-1][3],places=3)

    def test_relative_retract_and_partial_recovery_stay_unscaled(self):
        text,_,_,_=self.run_twist('G90\nM83\nG0 X40 Y40 Z1\nG1 E-1 F100\nG1 X60 Y40 Z11 E3 F900\n')
        points=[m for line in text.splitlines() if (m:=parse(line)) and m[1] is not None and m[2] is not None]
        start=points[0];moves=[m for m in points if m[5]==900];n=len(moves)
        positions=[(start[1],start[2])]+[(m[1],m[2]) for m in moves]
        lengths=[math.dist(a,b) for a,b in zip(positions,positions[1:])]
        debt=1.0;expected=0.0
        for length in lengths:
            amount=3/n;recovery=min(amount,debt);debt-=recovery
            expected+=recovery+(amount-recovery)*length/(20/n)
        self.assertAlmostEqual(sum(m[4] for m in moves),expected,delta=.025)
        self.assertIn('G1 E-1.00000',text)

    def test_absolute_e_keeps_offset_until_g92_and_retract(self):
        text,_,_,_=self.run_twist('G90\nM82\nG92 E0\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\nG1 E9 F100\nG1 E10 F100\nG92 E0\nG1 X40 Y40 E2 F800\n')
        vals=[m for line in text.splitlines() if (m:=parse(line)) and m[4] is not None]
        spiral=[m for m in vals if m[5]==900];self.assertGreater(spiral[-1][4],10)
        retr=[m[4] for m in vals if m[5]==100];self.assertAlmostEqual(retr[1]-retr[0],1,places=5)
        self.assertAlmostEqual(spiral[-1][4]-retr[0],1,places=5)
        self.assertAlmostEqual([m for m in vals if m[5]==800][-1][4],2,places=5)

    def test_helix_conserves_extrusion_per_changed_xy_chord(self):
        src='G90\nM83\nG0 X40 Y40 Z1\nG3 X60 I10 J0 Z11 E10 F900\n'
        text,_,_,_=self.run_twist(src)
        points=[m for line in text.splitlines() if (m:=parse(line)) and m[1] is not None and m[2] is not None]
        start=points[0];moves=[m for m in points if m[5]==900]
        dest=[(start[1],start[2])]+[(m[1],m[2]) for m in moves]
        new_length=sum(math.dist(a,b) for a,b in zip(dest,dest[1:]))
        orig=[(40,40)]+tx._arc_points(40,40,60,40,10,0,cw=False)
        old_length=sum(math.dist(a,b) for a,b in zip(orig,orig[1:]))
        self.assertAlmostEqual(sum(m[4] for m in moves),10*new_length/old_length,delta=.025)

    def test_unknown_start_uses_unscaled_e_and_cancel_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'part.gcode';src.write_text('G90\nM83\nG1 X30 Y30 Z1 E1\n')
            out,_=pp.apply_twist(str(src),deg=90,out_dir=str(root))
            result=Path(out).read_text()
            self.assertIn('E1.00000',result)
            self.assertEqual('G90\nM83\nG1 X30 Y30 Z1 E1\n',src.read_text())
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'part.gcode';src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10\n')
            with patch.object(pp,'_job_tick',side_effect=RuntimeError('cancelled')):
                with self.assertRaisesRegex(RuntimeError,'cancelled'):pp.apply_twist(str(src),deg=90,out_dir=str(root))
            self.assertEqual(['part.gcode'],[p.name for p in root.iterdir()])
    def test_height_only_realigns_as_travel_before_next_wall(self):
        source=('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 E1 F800\n'
                'G1 Z11 E-.5 F600\nG1 X40 Y40 E1 F800\n')
        text,_,_,_=self.run_twist(source)
        self.assertRegex(text,r'G1 Z11\.000 E-0\.50000 F600\nG0 X[\d.]+ Y[\d.]+ ; R2 twist height alignment\n')
        last=[parse(line) for line in text.splitlines() if line.startswith('G1 X') and 'F800' in line]
        # The first 0.5 mm is unretract, and rigid rotation leaves the rest unchanged.
        self.assertAlmostEqual(last[-1][4],1,places=5)

    def test_queue_restart_and_chain_use_corrected_twist(self):
        import ast,copy
        import r2_queue_intake as intake
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'part.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
            rig.p['save_variables']['variables']['preview_file']=src.name
            rig.cmd('TWIST_APPLY DEG=90');intake.persist(*q.pending.get_nowait())
            db=DurableQueue(d);jid,raw,snap=db.queued()[0];payload=pp._intake_payload('twist',snap,str(root));db.upgrade_intake(jid,'twist',payload)
            src.unlink();db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<twist queue>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('twist',jid,env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(rid);self.assertEqual('succeeded',result['state'],result)
            output=Path(result['outputs'][0]);moves=[parse(line) for line in output.read_text().splitlines() if 'F900' in line]
            self.assertGreater(len(moves),10)
            import toolchain_steps
            final=root/'chain.gcode';toolchain_steps.system_step_runner('mirror',{'axis':'x'},bed=(0,0,220,220))({},str(output),str(final))
            self.assertTrue(final.is_file());self.assertIn('R224 mirror',final.read_text())
    def test_vertical_path_with_explicit_same_xy_distributes_e(self):
        text,_,_,_=self.run_twist('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 E1\nG1 X60 Y40 Z11 E2 F900\n')
        moves=[parse(line) for line in text.splitlines() if line.startswith('G1 X') and 'F900' in line]
        self.assertGreater(len(moves),10)
        self.assertAlmostEqual(sum(m[4] for m in moves),2,places=5)
        self.assertGreater(min(m[4] for m in moves),0)
