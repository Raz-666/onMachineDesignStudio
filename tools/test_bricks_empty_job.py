"""All-missing source job is explicit, collision-safe and cancellable."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from r2_catalog import CatalogError, CatalogSourceMissing
import r2_bricks_gcode as gcode
import r2_bricks_job as job
from test_release49_bricks_gcode import settings


def rows():
    return [dict(id='absent', color='4', quantity=3,
                 data={'part_num': 'absent'})]


def unavailable(*args, **kwargs):
    raise CatalogSourceMissing('source missing')


class EmptyBricksJob(unittest.TestCase):
    def test_missing_only_normal_start_and_end_no_fabricated_part(self):
        with tempfile.TemporaryDirectory() as d, patch.object(gcode, '_build_batch', side_effect=unavailable):
            files = gcode.build(None, rows(), d, **settings())
            path, manifest = map(Path, files)
            text = path.read_text()
            data = json.loads(manifest.read_text())
            self.assertEqual(1, text.count('PRINT_START MATERIAL='))
            self.assertEqual(1, sum(x == 'PRINT_END' for x in text.splitlines()))
            self.assertNotIn('EXCLUDE_OBJECT_', text)
            self.assertNotIn('_PURGE_SMART', text)  # invoked by PRINT_START
            self.assertTrue(data['empty_job'])
            self.assertFalse(data['autostart'])
            self.assertFalse(data['complete_parts_list'])
            self.assertEqual(0, data['quantity_check']['generated_instances'])
            self.assertEqual(3, data['quantity_check']['requested_instances'])
            self.assertEqual('absent', data['missing_parts'][0]['part'])
            self.assertEqual(data['plates'][0]['gcode_sha256'], gcode.file_sha256(path))
            self.assertIn('absent', (path.parent/'DRUCKPLAN.md').read_text())
            old = {p.name: p.read_bytes() for p in path.parent.iterdir()}
            again = gcode.build(None, rows(), d, **settings())
            self.assertNotEqual(path.parent, Path(again[0]).parent)
            self.assertEqual(old, {p.name: p.read_bytes() for p in path.parent.iterdir()})
            self.assertFalse(list((Path(d)/'Bricks').glob('.original-gcode-*')))

    def test_practical_empty_needs_no_slicer_but_real_parts_do(self):
        import r2_practical as practical
        from test_bricks_plate_jobs import mesh
        with tempfile.TemporaryDirectory() as d:
            with patch.object(practical, 'checked_engine', side_effect=CatalogError('slicer unavailable')) as engine, \
                 patch.object(practical, 'source_mesh', side_effect=unavailable):
                files=practical.build(None,rows(),d,**settings())
                self.assertTrue(json.loads(Path(files[-1]).read_text())['empty_job'])
                engine.assert_not_called()
            with patch.object(practical, 'checked_engine', side_effect=CatalogError('slicer unavailable')), \
                 patch.object(practical, 'source_mesh', return_value=(mesh(),{'kind':'fixture'})):
                with self.assertRaisesRegex(CatalogError,'slicer unavailable'):
                    practical.build(None,rows(),d,**settings())

    def test_unknown_inventory_sets_are_requests_not_invented_parts(self):
        import ast,copy
        import lego_rebrickable_ldraw_catalog as lego
        import r2_practical as practical
        import r2_catalog as core
        from r2_durable_queue import DurableQueue
        from test_catalog_preparation_queue import SETTINGS
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        class Offline:
            def tick(self):pass
            def json(self,*args,**kwargs):raise CatalogError('Rebrickable key missing - setup')
        for number in ('10371-1','11515-1','11516-1','11519-1','11522-1'):
            with self.subTest(number=number), tempfile.TemporaryDirectory() as d:
                root=Path(d)/'gcodes';root.mkdir();store=core.Store(Path(d)/'catalog')
                self.addCleanup(store.close)
                result=lego.add_set(store,Offline(),number,2)
                self.assertTrue(result['inventory_unknown'])
                basket=store.basket('bricks');self.assertEqual(1,len(basket))
                self.assertEqual('SET-'+number,basket[0]['id']);self.assertEqual(2,basket[0]['quantity'])
                self.assertTrue(basket[0]['data']['inventory_unavailable'])
                # Both direct builders reject a marker as geometry but permit a
                # clearly labelled start/end job for the explicit request.
                for build in (gcode.build,practical.build):
                    files=build(Offline(),basket,str(root),**SETTINGS)
                    doc=json.loads(Path(files[-1]).read_text())
                    self.assertTrue(doc['empty_job']);self.assertEqual([],doc['parts'])
                    self.assertEqual('inventory-unknown',doc['missing_parts'][0]['source_status'])
                    self.assertEqual('sets',doc['missing_parts'][0]['quantity_unit'])
                    self.assertEqual(2,doc['quantity_check']['unknown_inventory_sets'])
                    self.assertTrue(doc['quantity_check']['requested_count_is_mixed_units'])
                db=DurableQueue(d);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_submit_brick_plates')]
                exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<unknown>','exec'),env)
                for make in (lambda:env['_submit_strict_source_plates'](Offline(),basket,SETTINGS,lambda:None),
                             lambda:practical.build(Offline(),basket,str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)):
                    path=Path(make()[0]);doc=json.loads(path.read_text())
                    self.assertTrue(doc['empty_job']);self.assertEqual('sets',doc['missing_parts'][0]['quantity_unit'])
                    self.assertEqual(2,doc['unknown_inventory_sets']);self.assertTrue((path.parent/doc['empty_gcode']).is_file())
                self.assertFalse(db.queued())

    def test_strict_mode_and_invalid_settings_still_fail(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(job.BricksJobError):
                job.build(None, rows(), d, unavailable, settings(), allow_partial=False)
            bad = dict(settings(), max_z=-1)
            with self.assertRaises(CatalogError):
                job.build(None, rows(), d, unavailable, bad)
            self.assertEqual([], list(Path(d).rglob('*.gcode')))

    def test_cancel_before_publication_removes_staging_and_keeps_old_bytes(self):
        class Stop(Exception): pass
        with tempfile.TemporaryDirectory() as d:
            initial = job._publish_missing_only_job(d, rows(), settings(),
                      [dict(position=1,part='absent',color='4',quantity=3,reason='missing')], lambda:None)
            path = Path(initial[0]); before = path.read_bytes(); count = [0]
            def tick():
                count[0] += 1
                if count[0] == 2: raise Stop()
            with self.assertRaises(Stop):
                job._publish_missing_only_job(d, rows(), settings(),
                    [dict(position=1,part='absent',color='4',quantity=3,reason='missing')], tick)
            self.assertEqual(before, path.read_bytes())
            self.assertFalse(list((Path(d)/'Bricks').glob('.original-gcode-*')))
            self.assertEqual(1, len(list((Path(d)/'Bricks').glob('OriginalGcode-*'))))


if __name__ == '__main__':
    unittest.main()
