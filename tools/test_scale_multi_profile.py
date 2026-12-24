import unittest
from r2_scale_profile import normalize_points, evaluate

class MultiProfile(unittest.TestCase):
    def test_four_points_sorted_and_hit_exact_values(self):
        p=normalize_points([dict(pos=z,x=x,y=y,curve=c) for z,x,y,c in
          [(80,1.4,.9,'linear'),(20,2,1,'bezier'),(60,1.1,1.2,'linear'),(40,.8,1.5,'bezier')]])
        for a in p:self.assertEqual((a['x'],a['y']),evaluate(p,(1,1),(1,1),a['pos']/100))
        self.assertEqual([20,40,60,80],[x['pos'] for x in p])

    def test_each_segment_selects_its_own_interpolation(self):
        p=normalize_points([{'pos':40,'x':2,'y':1,'curve':'linear'},
                            {'pos':80,'x':1,'y':2,'curve':'bezier'}])
        self.assertAlmostEqual(1.25,evaluate(p,(1,1),(1,1),.1)[0])
        self.assertAlmostEqual(1.84375,evaluate(p,(1,1),(1,1),.5)[0])
        self.assertAlmostEqual(1.5,evaluate(p,(1,1),(2,1),.9,top_curve='linear')[0])

    def test_actual_scale_reaches_every_point_and_preserves_source(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        import r2_texture as tx
        points=normalize_points([{'pos':20,'x':1.5,'y':1.2,'curve':'linear'},
            {'pos':50,'x':.8,'y':2,'curve':'bezier'},
            {'pos':80,'x':1.2,'y':1.1,'curve':'linear'}])
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'part.gcode'
            source='G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n'
            src.write_text(source)
            output,info=pp.apply_scale(str(src),out_dir=d,sx=1,sy=1,scale_xy_points=points)
            moves=[tx._parse_move(l) for l in Path(output).read_text().splitlines() if l.startswith('G1 X') and 'F900' in l]
            for p in points:
                self.assertTrue(any(abs(m[3]-(1+p['pos']/10))<=.001 for m in moves),p)
            self.assertEqual(points,info['profile_points']);self.assertEqual(source,src.read_text())

    def test_final_curve_changes_real_path_even_without_extra_points(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'part.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            xs=[]
            for curve in (None,'linear','bezier'):
                out,_=pp.apply_scale(str(src),out_dir=d,sx=1,sy=1,sxt=2,scale_xy_top_curve=curve)
                line=next(l for l in Path(out).read_text().splitlines() if l.startswith('G1 X') and 'Z3.500' in l)
                xs.append(float(line.split('X')[1].split()[0]))
            self.assertEqual(xs[0],xs[1])
            self.assertAlmostEqual(103.750,xs[1],places=3)
            self.assertAlmostEqual(104.219,xs[2],places=3)

    def test_explicit_linear_final_curve_differs_from_legacy_middle_easing(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'part.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            vals=[]
            for curve in (None,'linear'):
                out,_=pp.apply_scale(str(src),out_dir=d,sx=1,sy=1,sxt=1,
                    scale_xy_mid_x=2,scale_xy_mid_pos=50,scale_xy_curve='bezier',scale_xy_top_curve=curve)
                line=next(l for l in Path(out).read_text().splitlines() if l.startswith('G1 X') and 'Z7.250' in l)
                vals.append(float(line.split('X')[1].split()[0]))
            self.assertNotEqual(vals[0],vals[1])

    def test_queue_keeps_final_curve_without_extra_points(self):
        import tempfile
        from pathlib import Path
        import r2_queue_intake as intake
        import r2_postproc as pp
        from test_queue_intake import IntakeTests
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();src=root/'part.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            rig,q=IntakeTests().rig(root);v=rig.p['save_variables']['variables']
            v.update(preview_file=src.name,scale_xy_top_curve='bezier')
            rig.cmd('SCALE_APPLY X=100 Y=100 TOP_X=200')
            snapshot=q.pending.get_nowait();intake.persist(*snapshot)
            from r2_durable_queue import DurableQueue
            db=DurableQueue(d);self.addCleanup(db.close)
            _,_,snap=db.queued()[0];payload=pp._intake_payload('scale',snap,str(root))
            self.assertEqual('bezier',payload['args']['scale_xy_top_curve'])

    def test_toolchain_keeps_final_curve_without_extra_points(self):
        import tempfile
        from pathlib import Path
        import toolchain_steps
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'part.gcode';dst=root/'out.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            params={'x':100,'y':100,'top_x':200,'top_curve':'bezier'}
            toolchain_steps.system_step_runner('scale',params,bed=(0,0,220,220))({},str(src),str(dst))
            line=next(l for l in dst.read_text().splitlines() if l.startswith('G1 X') and 'Z3.500' in l)
            self.assertAlmostEqual(104.219,float(line.split('X')[1].split()[0]),places=3)

    def test_queue_captures_extra_points_and_restarts(self):
        import tempfile,ast,copy
        from pathlib import Path
        import r2_queue_intake as intake
        import r2_postproc as pp
        from r2_durable_queue import DurableQueue
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle,StopWorker,FUNCTIONS
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'part.gcode'
            source.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            rig,q=IntakeTests().rig(root);v=rig.p['save_variables']['variables']
            v.update(preview_file=source.name,scale_xy_point2_on=1,scale_xy_point2_x=150,
                     scale_xy_point2_y=120,scale_xy_point2_pos=25,scale_xy_point2_curve='linear',
                     scale_xy_point3_on=1,scale_xy_point3_x=80,scale_xy_point3_y=180,
                     scale_xy_point3_pos=70,scale_xy_point3_curve='bezier',scale_xy_top_curve='bezier')
            rig.cmd('SCALE_APPLY X=100 Y=100');intake.persist(*q.pending.get_nowait())
            v['scale_xy_point2_x']=300;source.unlink()
            db=DurableQueue(d);jid,_,snap=db.queued()[0];payload=pp._intake_payload('scale',snap,str(root))
            self.assertEqual([25,70],[p['pos'] for p in payload['args']['scale_xy_points']])
            self.assertEqual(1.5,payload['args']['scale_xy_points'][0]['x'])
            db.upgrade_intake(jid,'scale',payload);db.close();db=DurableQueue(d);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<scale queue>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('scale',jid,env['_durable_job'](kind,payload),replay_id=jid);rid=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            self.assertEqual('succeeded',reg.get(rid)['state'],reg.get(rid))

    def test_toolchain_snapshot_and_scale_runner_keep_extra_points(self):
        import tempfile
        from pathlib import Path
        import toolchain,toolchain_steps
        v=dict(scale_x=100,scale_y=100,scale_xy_point2_on=1,scale_xy_point2_x=150,
               scale_xy_point2_y=120,scale_xy_point2_pos=25,scale_xy_point2_curve='linear')
        params=toolchain.params_from_vars('scale',v)
        preset=toolchain.preset_from_jobs([dict(tool='scale',params=params)],'scale test')
        self.assertEqual((True,[]),toolchain.validate_preset(preset))
        jobs,err=toolchain.chain_from_string(toolchain.chain_to_string([dict(tool='scale',params=params)]))
        self.assertIsNone(err);self.assertEqual(150,jobs[0]['params']['p2_x'])
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'part.gcode';dest=root/'out.gcode'
            src.write_text('G90\nM83\nG0 X40 Y40 Z1\nG1 X60 Y40 Z11 E10 F900\n')
            toolchain_steps.system_step_runner('scale',jobs[0]['params'],bed=(0,0,220,220))({},str(src),str(dest))
            self.assertIn('R2-SCALE point Z25.00% X150.00% Y120.00% incoming linear',dest.read_text())

    def test_bed_fit_includes_all_extra_points(self):
        import tempfile
        from pathlib import Path
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'p.gcode';src.write_text('G90\nM83\nG0 X0 Y0 Z1\nG1 X100 Y10 Z11 E2\n')
            with self.assertRaisesRegex(ValueError,'bed'):
                pp.apply_scale(str(src),out_dir=d,bed=(0,0,220,220),
                    scale_xy_points=[dict(pos=30,x=3,y=1,curve='linear')])

    def test_legacy_nonce_entry_keeps_profile_values(self):
        import r2_postproc as pp
        fields={'scale_xy_point2_on':'1','scale_xy_point2_x':'140',
                'scale_xy_point2_y':'120','scale_xy_point2_pos':'25',
                'scale_xy_point2_curve':'linear','scale_xy_top_curve':'bezier'}
        args=pp._legacy_scale_profile(fields,1,1,2,1,1.5,0,60,'bezier')
        self.assertEqual([25,60],[p['pos'] for p in args['scale_xy_points']])
        self.assertEqual((0,0),(args['scale_xy_mid_x'],args['scale_xy_mid_y']))
        self.assertEqual('bezier',args['scale_xy_top_curve'])
        self.assertEqual(1.0,args['scale_xy_points'][1]['y'])

    def test_rejects_ambiguous_or_out_of_range_points(self):
        for points in [[dict(pos=0,x=1,y=1)], [dict(pos=50,x=1,y=1)]*2,
                       [dict(pos=10,x=float('nan'),y=1)],
                       [dict(pos=i,x=1,y=1) for i in range(1,6)]]:
            with self.assertRaises(ValueError):normalize_points(points)

if __name__=='__main__':unittest.main()
