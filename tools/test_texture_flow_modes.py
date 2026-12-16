"""Deep texture E-coordinate continuity and queue regressions."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_texture as tx


def grouped_deltas(text):
    rel=False;current=0.;totals={};group='init'
    for line in text.splitlines():
        if line.startswith(';GROUP '):group=line[7:];totals[group]=0.;continue
        code=line.split(';',1)[0].strip()
        if code=='M82':rel=False
        elif code=='M83':rel=True
        elif code.startswith('G92 E'):current=float(code[5:])
        else:
            m=tx._parse_move(code) or tx._parse_arc(code)
            if m:
                e=m[4] if m[0] in ('G0','G1') else m[7]
                if e is not None:
                    delta=e if rel else e-current
                    current=current+delta;totals[group]=totals.get(group,0)+delta
    return totals

class TextureFlowModes(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def render(self,absolute,mode='DISPLACE'):
        src=self.root/('abs.gcode' if absolute else 'rel.gcode')
        def ev(a,b):return a if absolute else b
        lines=['G90', 'M82' if absolute else 'M83','G92 E0','G0 X20 Y20 Z0.2',';TYPE:External perimeter',
          ';GROUP first','G1 X60 Y20 E%s F1200'%ev(1,1),
          ';GROUP arc','G3 X60 Y40 I0 J10 E%s F1200'%ev(2,1),
          ';GROUP second','G1 X20 Y40 E%s F1200'%ev(3,1),
          ';GROUP retract','G1 E%s'%ev(2.5,-.5),
          ';GROUP prime','G1 E%s'%ev(3,.5),
          ';TYPE:Sparse infill',';GROUP other','G1 X25 Y30 E%s'%ev(3.5,.5),
          'G92 E0',';GROUP reset','G1 X30 Y30 E0.2', 'PRINT_END']
        src.write_text('\n'.join(lines)+'\n')
        out,info=tx.apply_texture(str(src),out_dir=str(self.root),mode=mode,bump_amp=2,bump_pattern='RIDGES')
        return grouped_deltas(Path(out).read_text()),info
    def test_absolute_and_relative_have_the_same_actual_extrusion(self):
        for mode in ('BUMPS','DISPLACE','FUZZY'):
            absolute,info=self.render(True,mode);relative,_=self.render(False,mode)
            self.assertGreater(info['deep_e_chords'],0);self.assertGreater(info['arcs_flattened'],0)
            for group in ('first','arc','second','retract','prime','other','reset'):
                self.assertAlmostEqual(absolute[group],relative[group],delta=.0001,msg=(mode,group,absolute,relative))
            self.assertAlmostEqual(-.5,absolute['retract'],places=5)
            self.assertAlmostEqual(.5,absolute['prime'],places=5)
            self.assertAlmostEqual(.5,absolute['other'],places=5)
            self.assertAlmostEqual(.2,absolute['reset'],places=5)
    def test_writer_mode_switches_preserve_offset_until_reset(self):
        out=io.StringIO();relative=[True];w=tx._ExtrusionOffsetWriter(out,lambda:relative[0])
        w.record(1,1.25);w.write('G1 X1 Y1 E1\n');relative[0]=False
        w.write('G1 E2 ; comment E9\n');w.write('G0 X4 ; marker E9\n');w.write('G92 E0\n');w.write('G1 E1\n')
        self.assertEqual('G1 X1 Y1 E1\nG1 E2.25000 ; comment E9\nG0 X4 ; marker E9\nG92 E0\nG1 E1\n',out.getvalue())
    def test_written_path_length_drives_each_mode(self):
        import math
        for mode in ('BUMPS','DISPLACE','FUZZY'):
            src=self.root/(mode+'.gcode')
            src.write_text('G90\nM83\nG0 X20 Y20 Z0.2\n;TYPE:External perimeter\n;GROUP wall\nG1 X60 Y20 E1 F1200\n;GROUP end\nG1 X60 Y40 E.5\nG1 X20 Y40 E.5\nG1 X20 Y30 E.1\nG1 X20 Y20 E.1\nG1 X30 Y20 E.1\nG1 X40 Y20 E.1\nG1 X50 Y20 E.1\nG1 X60 Y20 E.1\nPRINT_END\n')
            out,_=tx.apply_texture(str(src),out_dir=str(self.root),mode=mode,bump_amp=.35,seed=12)
            part=Path(out).read_text().split(';GROUP wall\n')[1].split(';GROUP end\n')[0]
            px,py=20.,20.;length=extruded=0.
            for line in part.splitlines():
                m=tx._parse_move(line)
                if m and m[1] is not None and m[2] is not None:
                    length+=math.hypot(m[1]-px,m[2]-py);px,py=m[1],m[2]
                    extruded+=m[4] or 0
            self.assertAlmostEqual(extruded,length/40,delta=.00003,msg=mode)
    def test_recovery_on_textured_move_is_not_multiplied(self):
        src=self.root/'retract.gcode'
        src.write_text('G90\nM83\nG0 X20 Y20 Z.2\n;TYPE:External perimeter\nG1 E-1\n;GROUP recovery\nG1 X60 Y20 E1 F1200\n;GROUP end\nG1 X60 Y40 E.5\nG1 X20 Y40 E.5\nG1 X20 Y30 E.1\nG1 X20 Y20 E.1\nG1 X30 Y20 E.1\nG1 X40 Y20 E.1\nG1 X50 Y20 E.1\nG1 X60 Y20 E.1\nPRINT_END\n')
        for mode in ('FUZZY','BUMPS','DISPLACE'):
            out,_=tx.apply_texture(str(src),out_dir=str(self.root),mode=mode,bump_amp=2,seed=12)
            self.assertAlmostEqual(1,grouped_deltas(Path(out).read_text())['recovery'],places=5,msg=mode)
    def test_texture_queue_replays_frozen_absolute_source(self):
        import ast,copy
        from test_queue_intake import IntakeTests
        import r2_queue_intake as intake
        import r2_postproc as pp
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        root=self.root/'gcodes';root.mkdir()
        source=root/'part.gcode'
        source.write_text('G90\nM82\nG92 E0\nG0 X20 Y20 Z.2\n;TYPE:External perimeter\n;GROUP wall\nG1 X60 Y20 E1\nG3 X60 Y40 I0 J10 E2\n;GROUP retract\nG1 E1.5\n;GROUP prime\nG1 E2\nPRINT_END\n')
        rig,q=IntakeTests().rig(root);rig.register('_PACE',lambda c:None,extended=True)
        rig.p['save_variables']['variables']['preview_file']='part.gcode'
        rig.cmd('TEXTURE_APPLY FILE=part.gcode MODE=DISPLACE PATTERN=RIDGES DELTA=2 SEED=0')
        intake.persist(*q.pending.get_nowait());db=DurableQueue(str(self.root))
        jid,_,snap=db.queued()[0];payload=pp._intake_payload('texture',snap,str(root));db.upgrade_intake(jid,'texture',payload)
        source.unlink();db.close();db=DurableQueue(str(self.root));self.addCleanup(db.close)
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<texture replay>','exec'),env)
        jid,kind,payload=db.queued()[0];env['_spawn_job']('Texture',jid,env['_durable_job'](kind,payload),replay_id=jid);job=state['job_ids'][jid]
        with self.assertRaises(StopWorker):env['_job_worker']()
        result=reg.get(job);self.assertEqual('succeeded',result['state'],result)
        groups=grouped_deltas(Path(result['outputs'][0]).read_text())
        self.assertAlmostEqual(-.5,groups['retract'],places=5);self.assertAlmostEqual(.5,groups['prime'],places=5)

    def test_few_wall_moves_and_unmarked_extrusions_are_accepted(self):
        src=self.root/'small.gcode'
        for type_tag in (';TYPE:External perimeter',';TYPE:Sparse infill',''):
            src.write_text('G90\nM83\nG0 X20 Y20 Z.2\n'+type_tag+'\nG1 X40 Y20 E1\nG1 X40 Y40 E1\n')
            out,info=tx.apply_texture(str(src),out_dir=str(self.root),mode='BUMPS')
            self.assertTrue(Path(out).exists());self.assertGreater(info['outer_moves'],0)
    def test_helical_arc_z_progresses_to_the_end(self):
        src=self.root/'helix.gcode'
        src.write_text('G90\nM83\nG0 X20 Y20 Z.2\n;TYPE:External perimeter\n;GROUP arc\nG3 X40 Y20 Z1.2 I10 J0 E1\n;GROUP end\nPRINT_END\n')
        out,_=tx.apply_texture(str(src),out_dir=str(self.root),mode='DISPLACE',bump_amp=2)
        block=Path(out).read_text().split(';GROUP arc\n')[1].split(';GROUP end\n')[0]
        zs=[m[3] for line in block.splitlines() if (m:=tx._parse_move(line)) and m[3] is not None]
        self.assertGreater(len(zs),2);self.assertGreater(zs[-1],zs[0]);self.assertAlmostEqual(1.2,zs[-1],places=4)
