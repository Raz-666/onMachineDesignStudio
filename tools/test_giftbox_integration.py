"""Bounded offline checks for the in-progress gift-package implementation."""
import ast
import copy
from pathlib import Path
import tempfile
import unittest

import r2_postproc as pp
import r2_queue_intake as intake
from r2_giftbox_geometry import blank_mask
from r2_giftbox_plan import VARIANTS, fit_dimensions
from r2_durable_queue import DurableQueue
from test_queue_intake import IntakeTests
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


class GiftboxTests(unittest.TestCase):
    def test_variants_presets_connected_and_bed_fit(self):
        bed=(0,-3,220,217)
        for variant, data in VARIANTS.items():
            self.assertGreaterEqual(len(data['presets']),3)
            for dims in data['presets']:
                fit=fit_dimensions(*dims,bed,variant=variant,margin=7,brim=4)
                geo=blank_mask(fit['width'],fit['depth'],fit['height'],variant)
                self.assertTrue(any(any(row) for row in geo['folds']))
                self.assertGreaterEqual(len(geo['holes']),2)
                self.assertLessEqual(geo['width'],fit['usable_bed'][1 if fit['rotated'] else 0]+.01)
                self.assertLessEqual(geo['height'],fit['usable_bed'][0 if fit['rotated'] else 1]+.01)

    def test_lock_variants_have_distinct_connected_features(self):
        from r2_giftbox_geometry import _layout
        for pitch in (.4, .6, .8):
            for dims in ((30., 30., 30.), (45., 20., 50.)):
                box=_layout(*dims,'BOX',pitch); locked=_layout(*dims,'BOXLOCK',pitch)
                bag=_layout(*dims,'BAG',pitch); baglock=_layout(*dims,'BAGLOCK',pitch)
                self.assertGreater(len(locked['holes']),len(box['holes']))
                self.assertGreater(len(baglock['holes']),len(bag['holes']))
                self.assertGreater(len(baglock['solids']),len(bag['solids']))
                for variant in ('BOX','BOXLOCK','BAG','BAGLOCK'):
                    geo=blank_mask(*dims,variant,pitch=pitch,fold_width=max(1.2,pitch))
                    self.assertTrue(any(any(row) for row in geo['mask']))
                    self.assertEqual(2,len(geo['seam_finger_centers']))

    def test_latest_dimension_priority_and_rotation(self):
        bed=(0,0,140,200)
        a=fit_dimensions(80,60,80,bed,priority=('width','depth','height'))
        b=fit_dimensions(80,60,80,bed,priority=('depth','width','height'))
        self.assertGreaterEqual(a['width'],b['width'])
        self.assertGreaterEqual(b['depth'],a['depth'])
        self.assertTrue(a['rotated'] or b['rotated'])

    def test_queue_macro_snapshot_restart_real_worker_and_collision(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();rig,queue=IntakeTests().rig(root)
            rig.cmd('GIFTBOX_PRESET N=2');rig.cmd('GIFTBOX_DIM AXIS=depth VALUE=22')
            for _ in range(2):rig.cmd('GIFTBOX_CREATE');rig.cmd('GIFTBOX_CREATE CONFIRM=1')
            reqs=[queue.pending.get_nowait() for _ in range(2)]
            self.assertEqual('depth,width,height',reqs[0][2]['giftbox_priority'])
            for req in reqs:intake.persist(*req)
            journal=DurableQueue(data)
            for jid,_,snap in journal.queued():
                journal.upgrade_intake(jid,'giftbox',pp._intake_payload('giftbox',snap,str(root)))
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),
                         '<giftbox worker>','exec'),env)
            ids=[]
            for n,(jid,kind,payload) in enumerate(journal.queued()):
                key='gift%d'%n;env['_spawn_job']('Giftbox',key,env['_durable_job'](kind,payload),replay_id=jid)
                ids.append(state['job_ids'][key])
            with self.assertRaises(StopWorker):env['_job_worker']()
            jobs=[registry.get(jid) for jid in ids]
            self.assertTrue(all(j['state']=='succeeded' for j in jobs),jobs)
            names=[Path(j['outputs'][0]).name for j in jobs]
            self.assertEqual(['Box45x22x25-Giftbox.gcode','Box45x22x25-GiftboxB.gcode'],names)
            self.assertTrue(all(pp._is_new_gen_path('Giftbox/'+name) for name in names))
            text=Path(jobs[0]['outputs'][0]).read_text()
            self.assertIn('SPEED_FIRST=30',text);self.assertIn('APPLY_TYPE TYPE=WALL-OUTER',text)
            self.assertIn('PRINT_END',text)
            self.assertEqual(2,sum('_SELECT_FILE FILE=' in msg for msg in messages))

    def test_bag_brim_and_ironing_generate(self):
        with tempfile.TemporaryDirectory() as d:
            output,info=pp.make_giftbox(30,15,35,variant='BAG',layers=3,
                                        adhesion='BRIM',ironing=True,out_dir=d)
            text=Path(output).read_text()
            self.assertEqual('BAG',info['variant'])
            self.assertEqual(3,text.count(';LAYER_CHANGE'))
            self.assertIn('APPLY_TYPE TYPE=BRIM',text)
            self.assertIn('APPLY_TYPE TYPE=IRONING',text)
            self.assertIn('SPEED_FIRST=30',text)

if __name__=='__main__':unittest.main()

class GiftboxAdjustmentTests(unittest.TestCase):
    def test_slot_clearance_variants_and_fold_width_are_real_geometry(self):
        from r2_giftbox_geometry import _layout
        for variant in ('BOX','BOXLOCK','BAG','BAGLOCK'):
            tight=_layout(40,20,35,variant,.4,clearance=0)
            loose=_layout(40,20,35,variant,.4,clearance=2)
            self.assertGreater(loose['slot_width'],tight['slot_width'])
            self.assertGreater(sum((x1-x0)*(y1-y0) for x0,y0,x1,y1 in loose['holes']),
                               sum((x1-x0)*(y1-y0) for x0,y0,x1,y1 in tight['holes']))
            thin=blank_mask(40,20,35,variant,.4,fold_width=.4,clearance=.5)
            wide=blank_mask(40,20,35,variant,.4,fold_width=2,clearance=.5)
            self.assertEqual(thin['mask'],wide['mask'])
            self.assertGreater(sum(map(sum,wide['folds'])),sum(map(sum,thin['folds'])))

    def test_lcd_limits_match_geometry_solver_with_other_axes_at_minimum(self):
        from r2_giftbox_plan import fit_dimensions
        for style in ('BOX','BOXLOCK','BAG','BAGLOCK'):
            for adhesion in ('OFF','BRIM'):
                with tempfile.TemporaryDirectory() as data:
                    rig,_=IntakeTests().rig(Path(data));v=rig.p['save_variables']['variables']
                    v.update(giftbox_variant=style,giftbox_adhesion=adhesion)
                    rig.cmd('_GIFTBOX_FIT')
                    out=rig.p['gcode_macro _GIFTBOX_LIMITS'];bed=(0,0,235,235);nozzle=.4
                    for axis in ('width','depth','height'):
                        dims={k:(200 if k==axis else 10) for k in ('width','depth','height')}
                        fit=fit_dimensions(dims['width'],dims['depth'],dims['height'],bed,variant=style,
                            margin=6+nozzle,brim=(4 if adhesion!='OFF' else 0),priority=(axis,)+tuple(k for k in dims if k!=axis))
                        self.assertAlmostEqual(fit[axis],out['max_'+axis],delta=.11,msg=(style,adhesion,axis,fit,out))

    def test_queue_freezes_clearance_and_fold_across_restart(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();rig,q=IntakeTests().rig(root)
            v=rig.p['save_variables']['variables'];v.update(giftbox_variant='BOXLOCK',giftbox_fold_width=2,giftbox_clearance=1.3)
            rig.cmd('GIFTBOX_CREATE');rig.cmd('GIFTBOX_CREATE CONFIRM=1');req=q.pending.get_nowait();v.update(giftbox_fold_width=0,giftbox_clearance=0)
            intake.persist(*req);db=DurableQueue(data);jid,kind,snap=db.queued()[0]
            payload=pp._intake_payload('giftbox',snap,str(root));self.assertEqual((2,1.3),(payload['args']['fold_width'],payload['args']['clearance']))
            db.upgrade_intake(jid,'giftbox',payload);db.close();db=DurableQueue(data);self.addCleanup(db.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<gift fit>','exec'),env)
            jid,kind,payload=db.queued()[0];env['_spawn_job']('Giftbox',jid,env['_durable_job'](kind,payload),replay_id=jid);id_=state['job_ids'][jid]
            with self.assertRaises(StopWorker):env['_job_worker']()
            result=reg.get(id_);self.assertEqual('succeeded',result['state'],result)
            self.assertIn('Fold band 2.00 mm, slot clearance 1.30 mm',Path(result['outputs'][0]).read_text())
            self.assertTrue(any('fold 2.00 mm, slot add 1.30 mm' in m for m in msg))

    def test_cancel_during_mask_build_and_bad_parameters(self):
        def cancelled():raise RuntimeError('cancelled')
        with self.assertRaisesRegex(RuntimeError,'cancelled'):
            blank_mask(30,30,30,'BOX',tick=cancelled)
        for fold,clearance in ((-1,.5),(0,-1),(0,2.1),(float('nan'),.5)):
            with self.assertRaises(ValueError):pp.make_giftbox(fold_width=fold,clearance=clearance)

    def test_largest_axis_edit_may_shrink_other_axes_instead_of_blocking(self):
        with tempfile.TemporaryDirectory() as d:
            rig,_=IntakeTests().rig(Path(d));variables=rig.p['save_variables']['variables']
            variables.update(giftbox_variant='BAG',giftbox_width=45,giftbox_depth=20,giftbox_height=60)
            rig.cmd('_GIFTBOX_FIT')
            max_width=rig.p['gcode_macro _GIFTBOX_LIMITS']['max_width']
            self.assertGreater(max_width,variables['giftbox_width'])
            rig.cmd('GIFTBOX_DIM AXIS=width VALUE=%s'%int(max_width))
            self.assertGreater(variables['giftbox_width'],45)
            self.assertLess(variables['giftbox_depth'],20)
            self.assertTrue(variables['giftbox_priority'].startswith('width,'))

    def test_material_settings_do_not_change_legacy_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            from pathlib import Path
            a,b=Path(d)/'a',Path(d)/'b';a.mkdir();b.mkdir()
            first,info=pp.make_giftbox(out_dir=str(a))
            second,info2=pp.make_giftbox(out_dir=str(b),fold_width=0,clearance=.5)
            self.assertEqual(Path(first).read_bytes(),Path(second).read_bytes())
            self.assertEqual((1.2,.5),(info['fold_width'],info['clearance']))

    def test_minimum_fold_always_marks_grid_boundary(self):
        geo=blank_mask(30,30,30,'BOX',pitch=.5,fold_width=.5)
        y0,y1=geo['body_y'];row=int(((y0+y1)/2)/.5)
        for x in geo['folds_x']:
            col=int(x/.5)
            self.assertTrue(geo['mask'][row][col]);self.assertTrue(geo['folds'][row][col],x)
        col=int(15/.5)
        for y in geo['folds_y']:
            row=int(y/.5)
            if geo['mask'][row][col]:self.assertTrue(geo['folds'][row][col],y)
