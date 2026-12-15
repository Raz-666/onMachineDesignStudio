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
            rig.cmd('GIFTBOX_CREATE');rig.cmd('GIFTBOX_CREATE')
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
