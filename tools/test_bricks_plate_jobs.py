"""A planned Bricks plate owns its bytes and fails independently of siblings."""
import ast, copy, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_practical as practical
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


def mesh():
    a=(0.,0.,0.);b=(8.,0.,0.);c=(8.,8.,0.);d=(0.,8.,0.)
    e=(0.,0.,3.);f=(8.,0.,3.);g=(8.,8.,3.);h=(0.,8.,3.)
    return [(a,c,b),(a,d,c),(e,f,g),(e,g,h),(a,b,f),(a,f,e),(b,c,g),(b,g,f),(c,d,h),(c,h,g),(d,a,e),(d,e,h)]

class BricksPlateJobs(unittest.TestCase):
    def test_batch_is_atomic_when_queue_is_full(self):
        with tempfile.TemporaryDirectory() as data:
            db=DurableQueue(data);self.addCleanup(db.close)
            db.MAX_PENDING=2
            existing=db.enqueue('range', {'source':'existing'})
            with self.assertRaisesRegex(ValueError, 'queue full'):
                db.enqueue_plate_batch([('a'*32,{'source':'a'}),('b'*32,{'source':'b'})])
            self.assertEqual([existing], [jid for jid,_,_ in db.queued()])

    def test_held_index_includes_nested_plate(self):
        with tempfile.TemporaryDirectory() as data:
            rel='BricksPractical/Batch-'+'c'*32+'/Plate-001-Color-4.gcode'
            file=Path(data)/rel;file.parent.mkdir(parents=True);file.write_text('G1 X1\n')
            self.assertIn(rel,pp._waiting_generated_files(data))

    def test_plan_restart_and_individual_failure(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data)
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_brick_plates','_durable_job')]
            exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<watcher>','exec'),env)
            settings=dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=220,
                          max_velocity=120.,max_accel=1500.,filament=1.75,orientation='ORIGINAL',support_mode='MODEL',color_mode='OFF')
            rows=[dict(id='3001',color='4',quantity=9,data={'part_num':'3001'})]
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',return_value=(mesh(),{'kind':'fixture'})):
                result=practical.build(None,rows,str(root),submit_plates=env['_submit_brick_plates'],**settings)
            self.assertTrue(Path(result[0]).is_file());queued=db.queued();self.assertEqual(len(queued),2)
            self.assertTrue(all(kind=='bricksplate' for _,kind,_ in queued))
            self.assertFalse(list(root.rglob('.praxis-*')))
            db.close();db=DurableQueue(data);state['durable_journal']=db;self.addCleanup(db.close)
            calls=[]
            def slicer(engine,stl,raw,settings,tick):
                calls.append(stl)
                if len(calls)==2:raise RuntimeError('deliberate plate failure')
                lines=[';LAYER_COUNT:1',';LAYER:0']
                for item in queued[0][2]['instances']:
                    pos=item['placement'];x=pos['x']+pos['width']/2;y=pos['y']+pos['height']/2
                    lines += ['G0 F600 X%g Y%g Z0.2'%(x,y),'G1 X%g Y%g E0.1'%(x+.1,y)]
                raw.write_text('\n'.join(lines)+'\n')
            state['_dummy']=None
            ids=[]
            for i,(jid,kind,payload) in enumerate(db.queued()):
                env['_spawn_job']('Bricks plate %d/%d'%(i+1,2),str(i),env['_durable_job'](kind,payload),replay_id=jid)
                ids.append(state['job_ids'][str(i)])
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'run_slicer',side_effect=slicer):
                with self.assertRaises(StopWorker):env['_job_worker']()
            records=[registry.get(i) for i in ids]
            self.assertEqual(['succeeded','failed'],[r['state'] for r in records],records)
            self.assertTrue(Path(records[0]['outputs'][0]).is_file())
            with patch.object(practical,'checked_engine',side_effect=AssertionError('must reuse plate')):
                restored,info=practical.build_plate('unused',queued[0][2],str(root))
            self.assertTrue(info['recovered']);self.assertEqual(records[0]['outputs'],restored)
            self.assertTrue(any('_SELECT_FILE FILE=' in m for m in messages))
            self.assertEqual([],db.queued())

class DurablePlateReplay(unittest.TestCase):
    def test_power_loss_after_link_reuses_frozen_output_without_slicing(self):
        from unittest.mock import patch
        import r2_durable_output as durable
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes'; batch='b'*32; folder=root/'BricksPractical'/('Batch-'+batch);folder.mkdir(parents=True)
            payload={'settings':dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=220,
                       max_velocity=120.,max_accel=1500.,filament=1.75,orientation='ORIGINAL',support_mode='MODEL',color_mode='OFF'),
                     'plate_name':'Plate-001-Color-4','batch':batch,'number':1,'total':1,'instances':[]}
            source=Path(data)/'source.stl';source.write_text('source')
            def wrap(raw,stage,settings,instances):stage.write_text('G90\nM83\nG1 X0 Y0 Z1\nG1 X1 Y1 E1\n');return {}
            real=durable.publish
            def crash(*args,**kwargs):real(*args,**kwargs);raise OSError('power loss after link')
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'run_slicer'),patch.object(practical,'wrap_gcode',side_effect=wrap),patch.object(durable,'publish',side_effect=crash):
                with self.assertRaises(OSError):practical.build_plate(source,payload,root,durable_id='a'*32)
            with patch.object(practical,'checked_engine',side_effect=AssertionError('replayed plate must not slice')):
                paths,info=practical.build_plate(source,payload,root,durable_id='a'*32)
            import hashlib
            self.assertTrue(info['recovered'])
            self.assertEqual('; R2-PRACTICAL source-stl-sha256: '+hashlib.sha256(b'source').hexdigest()+'\n'
                             'G90\nM83\nG1 X0 Y0 Z1\nG1 X1 Y1 E1\n',Path(paths[0]).read_text())
            from r2_preview_data import is_preview
            self.assertEqual(1,len(paths));self.assertTrue(is_preview(paths[0]+'.png.gcode'))


class PlateSourceProvenance(unittest.TestCase):
    def setup_plate(self, data):
        root=Path(data)/'gcodes';batch='b'*32
        folder=root/'BricksPractical'/('Batch-'+batch);folder.mkdir(parents=True)
        source=Path(data)/'source.stl';source.write_bytes(b'frozen mesh bytes')
        payload={'settings':dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=220,
                   max_velocity=120.,max_accel=1500.,filament=1.75,orientation='ORIGINAL',support_mode='MODEL',color_mode='OFF'),
                 'plate_name':'Plate-001-Color-4','batch':batch,'number':1,'total':1,'instances':[]}
        return root,folder,source,payload

    @staticmethod
    def wrap(raw,stage,settings,instances):
        stage.write_text('G90\nM83\nG1 X0 Y0 Z1\nG1 X1 Y1 E1\n')
        return {'checked':True}

    def test_slicer_uses_snapshot_and_output_and_receipt_name_its_bytes(self):
        import hashlib,json
        with tempfile.TemporaryDirectory() as data:
            root,folder,source,payload=self.setup_plate(data)
            original=source.read_bytes();digest=hashlib.sha256(original).hexdigest()
            def slice_it(engine,stl,raw,settings,tick):
                self.assertNotEqual(source,stl);self.assertEqual(original,stl.read_bytes())
                source.write_bytes(b'later edit')
            with patch.object(practical,'checked_engine',return_value=Path(data)),\
                 patch.object(practical,'run_slicer',side_effect=slice_it),\
                 patch.object(practical,'wrap_gcode',side_effect=self.wrap),\
                 patch('r2_preview_publish.ensure_sibling',return_value=[]):
                outputs,_=practical.build_plate(source,payload,root)
            self.assertEqual(b'later edit',source.read_bytes())
            self.assertIn('source-stl-sha256: '+digest,Path(outputs[0]).read_text())
            self.assertEqual(digest,json.loads((folder/'Plate-001-Color-4.json').read_text())['source_sha256'])
            self.assertFalse(list(folder.glob('.plate-*')))

    def test_mutated_private_input_rejected_without_publication(self):
        with tempfile.TemporaryDirectory() as data:
            root,folder,source,payload=self.setup_plate(data)
            def slice_it(engine,stl,raw,settings,tick):stl.write_bytes(b'changed')
            with patch.object(practical,'checked_engine',return_value=Path(data)),\
                 patch.object(practical,'run_slicer',side_effect=slice_it):
                with self.assertRaisesRegex(practical.CatalogError,'beim Slicen geaendert'):
                    practical.build_plate(source,payload,root)
            self.assertFalse(list(folder.glob('*.gcode')))
            self.assertFalse(list(folder.glob('.plate-*')))

    def test_cancel_during_copy_does_not_publish(self):
        with tempfile.TemporaryDirectory() as data:
            root,folder,source,payload=self.setup_plate(data)
            def cancel(): raise RuntimeError('cancelled')
            with patch.object(practical,'checked_engine',return_value=Path(data)),\
                 patch.object(practical,'run_slicer') as slicer:
                with self.assertRaisesRegex(RuntimeError,'cancelled'):
                    practical.build_plate(source,payload,root,tick=cancel)
                slicer.assert_not_called()
            self.assertEqual([],list(folder.iterdir()))

    def test_stale_accepted_revision_rejected_before_slicing(self):
        with tempfile.TemporaryDirectory() as data:
            root,folder,source,payload=self.setup_plate(data)
            st=source.stat();payload['revision']=['',str(source.resolve()),st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns]
            source.write_bytes(b'newer source')
            with patch.object(practical,'checked_engine',return_value=Path(data)),\
                 patch.object(practical,'run_slicer') as slicer:
                with self.assertRaisesRegex(practical.CatalogError,'seit Annahme geaendert'):
                    practical.build_plate(source,payload,root)
                slicer.assert_not_called()
            self.assertFalse(list(folder.glob('*.gcode')))


if __name__=='__main__': unittest.main()
