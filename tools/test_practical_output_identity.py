"""Practical plates must identify their own outputs even after collisions."""
import ast
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_practical as practical
import r2_queue_intake as intake
import r2_durable_output as durable
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle, StopWorker, FUNCTIONS


def settings():
    return dict(bed=[0,0,220,220],nozzle=.4,layer_h=.2,material='PLA',max_z=220,
                max_velocity=120.,max_accel=1500.,filament=1.75,orientation='ORIGINAL',
                support_mode='MODEL',color_mode='OFF')

class PracticalIdentity(unittest.TestCase):
    def test_durable_collision_does_not_adopt_unrelated_file(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';batch='a'*32;folder=root/'BricksPractical'/('Batch-'+batch);folder.mkdir(parents=True)
            old=folder/'Plate-001-Color-4.gcode';old.write_text('unrelated valid file')
            old_info=folder/'Plate-001-Color-4B.json';old_info.write_text('external note')
            source=Path(d)/'plate.stl';source.write_text('mesh')
            payload=dict(settings=settings(),plate_name='Plate-001-Color-4',batch=batch,number=1,total=1,instances=[])
            def wrap(raw,stage,settings,instances):stage.write_text('G90\n');return {'made':True}
            with patch.object(practical,'checked_engine',return_value=Path(d)),patch.object(practical,'run_slicer') as slicer,patch.object(practical,'wrap_gcode',side_effect=wrap):
                paths,_=practical.build_plate(source,payload,root,durable_id='b'*32)
            self.assertEqual('Plate-001-Color-4B.gcode',Path(paths[0]).name)
            self.assertEqual('unrelated valid file',old.read_text());self.assertEqual('external note',old_info.read_text())
            self.assertEqual('G90\n',Path(paths[0]).read_text());slicer.assert_called_once()
            with patch.object(practical,'checked_engine',side_effect=AssertionError('receipt must avoid slicing')):
                again,info=practical.build_plate(source,payload,root,durable_id='b'*32)
            self.assertEqual(paths,again);self.assertTrue(info['recovered'])

    def test_collision_variants_appear_in_held_generated_index(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/'BricksPractical'/('Batch-'+'a'*32);folder.mkdir(parents=True)
            names=['Plate-001-Color-4B.gcode','Plate-001-Color-4BB.gcode']
            for name in names:(folder/name).write_text('G90\n')
            rels={str((folder/name).relative_to(root)) for name in names}
            self.assertTrue(all(pp._is_new_gen_path(rel) for rel in rels))
            self.assertTrue(rels.issubset(set(pp._waiting_generated_files(d))))
            for rel in rels:self.assertTrue(Path(pp._generated_delete_path(d,rel)).is_file())
            self.assertFalse(pp._is_new_gen_path('BricksPractical/Batch-'+'a'*32+'/Plate-001-Color-4BX.gcode'))

    def test_actual_plate_name_recorded_for_own_and_parent_plans(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);own='Batch-'+'a'*32;parent='Batch-'+'b'*32;plate='c'*32;pending='d'*32
            for n in (own,parent):(root/'BricksPractical'/n).mkdir(parents=True)
            own_file=root/'BricksPractical'/own/'manifest.json';parent_file=root/'BricksPractical'/parent/'manifest.json'
            own_file.write_text(json.dumps({'plates':[{'job_id':plate,'file':'Plate-001-Color-4.gcode'}],'requested_instances':2}))
            parent_file.write_text(json.dumps({'pending_parts':[{'job_id':pending}],'requested_instances':2}))
            actual=root/'BricksPractical'/own/'Plate-001-Color-4B.gcode';actual.write_text('G90\n')
            self.assertEqual((2,2),intake.mark_catalog_plate(str(root),{'folder':'BricksPractical','plan':own},plate,2,outputs=[str(actual)]))
            self.assertEqual((2,2),intake.mark_catalog_plate(str(root),{'folder':'BricksPractical','plan':parent,'job_id':pending},plate,2,outputs=[str(actual)]))
            entry=json.loads(own_file.read_text())['plates'][0];self.assertEqual(actual.name,entry['file'])
            self.assertEqual([str(actual.relative_to(root))],entry['files'])
            finished=json.loads(parent_file.read_text())['pending_parts'][0]['finished_plates'][0]
            self.assertEqual([str(actual.relative_to(root))],finished['files'])
            intake.mark_catalog_plate(str(root),{'folder':'BricksPractical','plan':parent,'job_id':pending},plate,2,outputs=[str(actual)])
            self.assertEqual(1,len(json.loads(parent_file.read_text())['pending_parts'][0]['finished_plates']))
            with self.assertRaisesRegex(ValueError,'outside gcodes'):
                intake.mark_catalog_plate(str(root),{'folder':'BricksPractical','plan':own},plate,2,outputs=['/outside.gcode'])
            other=root/'BricksPractical'/parent/'Plate-001-Color-4.gcode';other.write_text('G90\n')
            with self.assertRaisesRegex(ValueError,'does not belong'):
                intake.mark_catalog_plate(str(root),{'folder':'BricksPractical','plan':own},plate,2,outputs=[str(other)])
            alias=root/'BricksPractical'/own/'Plate-001-Color-4BB.gcode';alias.symlink_to(actual)
            with self.assertRaisesRegex(ValueError,'unsafe catalog output'):
                intake.mark_catalog_plate(str(root),{'folder':'BricksPractical','plan':own},plate,2,outputs=[str(alias)])

    def test_report_failure_retries_and_retains_output_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';batch='a'*32;folder=root/'BricksPractical'/('Batch-'+batch);folder.mkdir(parents=True)
            jid='b'*32;payload=dict(source='gone.stl',source_copy='missing',revision=[1,2,3],batch=batch,
                                    plate_name='Plate-001-Color-4',number=1,total=1,job_id=jid,instances=[{'id':'3001'}])
            manifest=folder/'manifest.json';manifest.write_text(json.dumps({'plates':[{'job_id':jid,'file':'Plate-001-Color-4.gcode'}], 'requested_instances':1}))
            db=DurableQueue(d);self.addCleanup(db.close);db.enqueue_plate_batch([(jid,payload)])
            stage=Path(d)/'stage';stage.write_text('G90\n');target=folder/'Plate-001-Color-4B.gcode'
            durable.publish(str(root),jid,[(str(stage),str(target))])
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('plate','a',env['_durable_job']('bricksplate',payload),replay_id=jid)
            with patch.object(intake,'mark_catalog_plate',side_effect=OSError('disk unavailable')):
                with self.assertRaises(StopWorker):env['_job_worker']()
            with db._connect() as sql:
                self.assertEqual('queued',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])
                sql.execute('UPDATE job_retries SET due=0 WHERE job_id=?',(jid,))
            self.assertEqual([str(target)],durable.recover(str(root),jid))
            state,reg,messages,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
            exec(compile(ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(FUNCTIONS['_durable_job'])],type_ignores=[])),'<worker>','exec'),env)
            env['_spawn_job']('plate','b',env['_durable_job']('bricksplate',payload),replay_id=jid)
            with self.assertRaises(StopWorker):env['_job_worker']()
            with db._connect() as sql:self.assertEqual('completed',sql.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()[0])
            self.assertEqual(target.name,json.loads(manifest.read_text())['plates'][0]['file'])
            self.assertFalse((root/'.r2-output-jobs'/jid).exists())

if __name__=='__main__':unittest.main()
