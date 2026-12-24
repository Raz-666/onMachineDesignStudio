"""Scale profile, retraction and queue regressions."""
import re
import ast
import copy
import tempfile
import unittest
from pathlib import Path

import r2_postproc as pp
import toolchain
from r2_transform_safety import RetractionBalance
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS
from r2_durable_queue import DurableQueue
import r2_queue_intake as intake

class ScaleProfile(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.src=self.root/'vase.gcode'
        self.src.write_text('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 Y0 E1\nG1 Z1.2\nG1 X10 Y10 E1\nG1 Z2.2\nG1 X0 Y10 E1\n')
    def test_100_percent_is_a_real_repeatable_chain_step(self):
        one,info=pp.apply_scale(str(self.src),sx=1,sy=1,out_dir=str(self.root))
        two,_=pp.apply_scale(one,sx=1,sy=1,out_dir=str(self.root))
        self.assertTrue(Path(two).is_file());self.assertIn('S100-S100',Path(two).name)
        self.assertEqual('vase-S100-S100',toolchain.output_stem('vase.gcode',[
            {'tool':'scale','params':{'x':100,'y':100}}, {'tool':'scale','params':{'x':100,'y':100}}]))
    def test_middle_only_name_and_geometry_match_chain(self):
        out,info=pp.apply_scale(str(self.src),sx=1,sy=1,scale_xy_mid_x=1.65,scale_xy_mid_y=1.65,out_dir=str(self.root))
        self.assertEqual('vase-S100165100.gcode',Path(out).name)
        self.assertTrue(info['taper']);self.assertEqual('vase-S100165100',toolchain.output_stem('vase.gcode',[
            {'tool':'scale','params':{'x':100,'y':100,'mid_x':165,'mid_y':165}}]))
        self.assertIn('E2.72250',Path(out).read_text())
    def test_mid_at_zero_and_hundred_hits_selected_factor(self):
        for position,expected in ((0,'E2.25000'),(100,'E2.25000')):
            out,_=pp.apply_scale(str(self.src),sx=1,sy=1,scale_xy_mid_x=1.5,scale_xy_mid_y=1.5,
                                 scale_xy_mid_pos=position,scale_xy_curve='linear',out_dir=str(self.root))
            lines=[s for s in Path(out).read_text().splitlines() if ' E' in s and s.startswith('G1 ')]
            self.assertIn(expected,lines[0 if position==0 else -1])
    def test_explicit_retract_recovery_remains_unscaled_relative_absolute_and_reset(self):
        for mode,lines,expect in [
          ('M83','G1 E-1\nG92 E0\nG1 X10 E1.5\n', 'E2.00000'),
          ('M82','G92 E0\nG1 E-1\nG92 E0\nG1 X10 E1.5\n','E2.00000')]:
            self.src.write_text('G90\n'+mode+'\nG1 X0 Y0 Z0.2\n'+lines)
            out,_=pp.apply_scale(str(self.src),sx=2,sy=1,out_dir=str(self.root))
            self.assertIn(expect,Path(out).read_text().splitlines()[-1])
    def test_retract_recovery_is_split_on_arc_chords(self):
        self.src.write_text('G90\nM83\nG1 X0 Y0 Z0.2\nG1 E-1\nG3 X10 Y0 I5 J0 E2 F900\n')
        out,_=pp.apply_scale(str(self.src),sx=2,sy=1,out_dir=str(self.root))
        arc=[x for x in Path(out).read_text().splitlines() if 'F900' in x]
        self.assertGreater(len(arc),2)
        self.assertAlmostEqual(sum(float(re.search(r' E([-\d.]+)',s)[1]) for s in arc),3,places=5)
    def test_retract_balance_prime_without_xy_and_wipe(self):
        b=RetractionBalance();self.assertEqual(-1,b.scale(-1,2));self.assertEqual(.4,b.scale(.4,2,False))
        self.assertAlmostEqual(1.4,b.scale(1,2));self.assertEqual(0,b.debt)
    def test_queue_freezes_middle_profile_even_if_saved_values_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'vase.gcode').write_text(self.src.read_text())
            rig,q=IntakeTests().rig(root);v=rig.p['save_variables']['variables']
            v.update(preview_file='vase.gcode',scale_xy_mid_x=165,scale_xy_mid_y=165,scale_xy_mid_pos=0,scale_xy_mid_curve='linear')
            rig.cmd('SCALE_APPLY X=100 Y=100');req=q.pending.get_nowait()
            v.update(scale_xy_mid_x=0,scale_xy_mid_y=0,scale_xy_mid_pos=50)
            intake.persist(*req);db=DurableQueue(d);self.addCleanup(db.close)
            _,_,snap=db.queued()[0];payload=pp._intake_payload('scale',snap,str(root))
            self.assertEqual((1.65,1.65,0,'linear'),tuple(payload['args'][k] for k in
                ('scale_xy_mid_x','scale_xy_mid_y','scale_xy_mid_pos','scale_xy_curve')))
            jid,_,_=db.queued()[0];db.upgrade_intake(jid,'scale',payload);db.close()
            db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<scale replay>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('Scale',jid,env['_durable_job'](kind,payload),replay_id=jid)
            job=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(job);self.assertEqual('succeeded',result['state'],result)
            self.assertIn('S100165100',Path(result['outputs'][0]).name)
            lines=Path(result['outputs'][0]).read_text();self.assertIn('E2.72250',lines)
