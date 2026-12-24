"""An unavailable part mapping must not masquerade as verified missing geometry."""
import os
import tempfile
import unittest
from unittest.mock import patch

import lego_rebrickable_ldraw_catalog as lego
import r2_frozen_catalog as frozen
import r2_practical as practical
from r2_catalog import CatalogError, CatalogSourceMissing
from r2_retry_policy import is_remote_unavailable

TRIANGLE=b'0 Author: Fixture\n3 16 0 0 0 20 0 0 0 20 0\n'
ROW={'id':'13591','color':'4','quantity':2,'data':{'part_num':'13591'}}

class Source:
    def __init__(self, error=None, mapping=None, files=None):
        self.error=error; self.mapping=mapping; self.files=files or {}; self.lookups=[]
    def json(self,url,force=False):
        self.lookups.append(url)
        if self.error: raise CatalogError(self.error)
        return {'external_ids':{'LDraw':[self.mapping]}}
    def get(self,url,force=False,missing=False):
        name=url.rsplit('/',1)[-1]
        if name in self.files:return self.files[name]
        if missing:return None
        raise CatalogError('missing fixture')

class UnknownMapping(unittest.TestCase):
    def setUp(self):
        self.home=tempfile.TemporaryDirectory();self.addCleanup(self.home.cleanup)
        self.env=patch.dict(os.environ,{'R2_PRACTICAL_HOME':self.home.name})
        self.env.start();self.addCleanup(self.env.stop)

    def test_unavailable_mapping_and_missing_same_id_are_deferred_not_missing(self):
        for message in ('Catalogue network failed - old cache retained',
                        'Catalogue HTTP 408 - old cache retained',
                        'Catalogue HTTP 425 - old cache retained',
                        'Catalogue HTTP 429 - old cache retained',
                        'Catalogue HTTP 503 - old cache retained'):
            for mode in ('practical','strict'):
                with self.subTest(message=message,mode=mode):
                    source=Source(error=message)
                    with self.assertRaises(CatalogError) as ctx:
                        if mode=='practical':practical.source_mesh(source,ROW,lambda:None)
                        else:frozen.capture_part(source,ROW,{'color_mode':'OFF'})
                    self.assertNotIsInstance(ctx.exception,CatalogSourceMissing)
                    self.assertTrue(is_remote_unavailable(ctx.exception))
                    # 13591 has a practical alternate; it must not be used when
                    # we do not know the catalogue's actual mapping.
                    self.assertEqual(1,len(source.lookups))

    def test_permanent_unknown_is_visible_but_not_an_orderable_missing_part(self):
        for error in ('Rebrickable key missing - run catalogue setup in terminal',
                      'Catalogue HTTP 404 - old cache retained'):
            for mode in ('practical','strict'):
                with self.subTest(error=error,mode=mode):
                    with self.assertRaises(CatalogError) as ctx:
                        if mode=='practical':practical.source_mesh(Source(error=error),ROW,lambda:None)
                        else:frozen.capture_part(Source(error=error),ROW,{'color_mode':'OFF'})
                    self.assertNotIsInstance(ctx.exception,CatalogSourceMissing)
                    self.assertFalse(is_remote_unavailable(ctx.exception))
                    self.assertIn('Katalogzuordnung',str(ctx.exception))

    def test_known_alternate_is_usable_with_permanent_unknown_mapping(self):
        for error in ('Rebrickable key missing - run catalogue setup in terminal',
                      'Catalogue HTTP 404 - old cache retained'):
            for requested, alternate, kind in (('13591','30088','practical-alternate-mold'),
                                                ('3001pr1','3001','practical-undecorated-base'),
                                                ('64567','64567a','ldraw-explicit-alias')):
                with self.subTest(error=error, part=requested):
                    row=dict(id=requested,color='4',quantity=1,data={'part_num':requested})
                    source=Source(error=error,files={alternate+'.dat':TRIANGLE})
                    mesh,info=practical.source_mesh(source,row,lambda:None)
                    self.assertEqual(1,len(mesh))
                    self.assertEqual(kind,info['kind'])
                    self.assertEqual((requested,alternate),(info['requested_part'],info['base_part']))
                    self.assertTrue(info['original_mapping_unverified'])
                    self.assertFalse(info['exact_source_alias'])
                    self.assertIn('catalogue mapping unavailable',info['mapping_note'])
                    self.assertEqual(2,len(source.lookups))

    def test_alternate_mapping_status_is_not_polluted_by_original_lookup(self):
        class Mixed(Source):
            def json(self,url,force=False):
                self.lookups.append(url)
                if '/parts/64567/' in url:
                    raise CatalogError('Rebrickable key missing - run catalogue setup in terminal')
                return {'external_ids':{'LDraw':['64567a']}}
        row=dict(id='64567',color='4',quantity=1,data={'part_num':'64567'})
        source=Mixed(files={'64567a.dat':TRIANGLE})
        _,info=practical.source_mesh(source,row,lambda:None)
        self.assertTrue(info['original_mapping_unverified'])
        self.assertFalse(info['exact_source_alias'])
        self.assertEqual('Catalogue mapping available',info['mapping_note'])

    def test_known_alternate_survives_real_queue_preparation_and_report(self):
        import ast,copy,json
        from pathlib import Path
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        from test_catalog_preparation_queue import SETTINGS
        surface=b'0 Author: Fixture\n3 16 0 0 0 20 0 0 0 20 20\n'
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();journal=DurableQueue(data)
            self.addCleanup(journal.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_brick_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<planner>','exec'),env)
            source=Source(error='Rebrickable key missing - setup',files={'30088.dat':surface})
            with patch.object(practical,'checked_engine',return_value=Path(data)):
                result=practical.build(source,[ROW],str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)
            report=Path(result[0]);doc=json.loads(report.read_text())
            self.assertFalse(doc['empty_job']);self.assertEqual([],doc['missing_parts'])
            self.assertEqual(1,len(doc['plates']));self.assertEqual(1,len(journal.queued()))
            geometry=doc['rows'][0]['geometry']
            self.assertEqual('practical-alternate-mold',geometry['kind'])
            self.assertTrue(geometry['original_mapping_unverified'])
            readme=(report.parent/'README.md').read_text()
            self.assertIn('2 x 13591',readme);self.assertIn('alternative Form 30088',readme)
            self.assertIn('Original-Katalogzuordnung ungeprueft',readme)
            self.assertIn('Passung nicht geprueft',readme)

    def test_unconfigured_mapping_can_create_honest_empty_jobs_in_both_planners(self):
        import ast,copy,json
        from pathlib import Path
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        from test_catalog_preparation_queue import SETTINGS
        for mode in ('practical','strict'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir();journal=DurableQueue(data)
                self.addCleanup(journal.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
                node=copy.deepcopy(FUNCTIONS['_submit_brick_plates' if mode=='practical' else '_submit_strict_source_plates'])
                exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<planner>','exec'),env)
                source=Source(error='Rebrickable key missing - run catalogue setup in terminal')
                if mode=='practical':
                    result=practical.build(source,[ROW],str(root),submit_plates=env['_submit_brick_plates'],**SETTINGS)
                else:
                    result=env['_submit_strict_source_plates'](source,[ROW],SETTINGS,lambda:None)
                report=Path(result[0]);doc=json.loads(report.read_text())
                self.assertTrue(doc['empty_job']);self.assertFalse(doc['autostart'])
                self.assertEqual('mapping-unverified',doc['missing_parts'][0]['source_status'])
                self.assertIn('Katalogzuordnung',doc['missing_parts'][0]['reason'])
                self.assertTrue((report.parent/doc['empty_gcode']).is_file())
                self.assertEqual([],journal.queued())

    def test_outage_allows_existing_exact_id_but_marks_unverified_and_freezes(self):
        for error in ('Catalogue network failed - old cache retained','Catalogue HTTP 503 - old cache retained'):
            source=Source(error=error,files={'13591.dat':TRIANGLE})
            mesh,provenance=practical.source_mesh(source,ROW,lambda:None)
            self.assertEqual(1,len(mesh));self.assertEqual('ldraw-same-id-unverified-mapping',provenance['kind'])
            raw=frozen.capture_part(source,ROW,{'color_mode':'OFF'})
            replay=frozen.Replay(raw)
            self.assertEqual(['13591'],replay.unverified_mapping)
            mesh,_=lego.part_mesh(replay,ROW['data'])
            self.assertEqual(1,len(mesh))

    def test_after_outage_real_mapping_is_used_instead_of_same_number_guess(self):
        source=Source(mapping='real-part',files={'real-part.dat':TRIANGLE})
        mesh,provenance=practical.source_mesh(source,ROW,lambda:None)
        self.assertEqual(1,len(mesh));self.assertEqual('ldraw-source',provenance['kind'])
        raw=frozen.capture_part(source,ROW,{'color_mode':'OFF'})
        self.assertEqual([],frozen.Replay(raw).unverified_mapping)

    def test_real_preparation_keeps_available_plate_and_deferred_part_after_restart(self):
        import ast,copy,json
        from pathlib import Path
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        from test_catalog_preparation_queue import SETTINGS
        class Mixed(Source):
            def json(self,url,force=False):
                if '/parts/offline/' in url:
                    raise CatalogError('Catalogue HTTP 503 - old cache retained')
                return {'external_ids':{'LDraw':['good']}}
        # Three axes, so the projected geometry has a nonzero footprint.
        mesh=b'0 Author: Fixture\n3 16 0 0 0 20 0 0 0 -20 20\n'
        rows=[dict(id='good',color='4',quantity=1,data={'part_num':'good'}),
              dict(id='offline',color='4',quantity=2,data={'part_num':'offline'})]
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir()
            journal=DurableQueue(data);self.addCleanup(journal.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_brick_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<mixed>','exec'),env)
            with patch.object(practical,'checked_engine',return_value=Path(data)):
                result=practical.build(Mixed(files={'good.dat':mesh}),rows,str(root),
                    submit_plates=env['_submit_brick_plates'],defer_remote=True,**SETTINGS)
            report=json.loads(Path(result[0]).read_text())
            self.assertEqual([],report['missing_parts'])
            self.assertEqual(1,len(report['plates']))
            self.assertEqual([('offline',2,'WAITING')],[(p['part'],p['quantity'],p['status']) for p in report['pending_parts']])
            with journal._connect() as db:
                before=db.execute("SELECT id,kind,state,detail FROM jobs ORDER BY kind").fetchall()
            self.assertEqual({'bricksplate','catalogplan'},{x[1] for x in before})
            self.assertTrue(any('503' in x[3] for x in before))
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            with journal._connect() as db:
                after=db.execute("SELECT id,kind,state,detail FROM jobs ORDER BY kind").fetchall()
            self.assertEqual(before,after)
            self.assertEqual(1,journal.retry_waiting())

    def test_strict_planner_keeps_good_source_and_waits_for_real_mapping(self):
        import ast,copy,json
        from pathlib import Path
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
        from test_catalog_preparation_queue import SETTINGS
        class Mixed(Source):
            def json(self,url,force=False):
                if '/parts/offline/' in url:
                    raise CatalogError('Catalogue HTTP 429 - old cache retained')
                return {'external_ids':{'LDraw':['good']}}
        rows=[dict(id='good',color='4',quantity=1,data={'part_num':'good'}),
              dict(id='offline',color='4',quantity=2,data={'part_num':'offline'})]
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();journal=DurableQueue(data)
            self.addCleanup(journal.close)
            state,reg,msg,env=QueueLifecycle().make_queue(root)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            node=copy.deepcopy(FUNCTIONS['_submit_strict_source_plates'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<strict-mixed>','exec'),env)
            result=env['_submit_strict_source_plates'](Mixed(files={'good.dat':TRIANGLE}),rows,SETTINGS,lambda:None)
            report=json.loads(Path(result[0]).read_text())
            self.assertEqual([],report['missing_parts']);self.assertEqual(1,len(report['plates']))
            self.assertEqual([('offline',2,'WAITING')],[(p['part'],p['quantity'],p['status']) for p in report['pending_parts']])
            journal.close();journal=DurableQueue(data);self.addCleanup(journal.close)
            with journal._connect() as db:
                rows=db.execute("SELECT kind,state,detail FROM jobs ORDER BY kind").fetchall()
            self.assertEqual({'strictsource','catalogplan'},{r[0] for r in rows})
            self.assertTrue(any('429' in r[2] for r in rows));self.assertEqual(1,journal.retry_waiting())

    def test_confirmed_mapping_with_missing_source_stays_explicit_missing(self):
        row=dict(ROW,id='2222',data={'part_num':'2222'})
        for mode in ('practical','strict'):
            with self.subTest(mode=mode),self.assertRaises(CatalogSourceMissing):
                if mode=='practical':practical.source_mesh(Source(mapping='real-part'),row,lambda:None)
                else:frozen.capture_part(Source(mapping='real-part'),row,{'color_mode':'OFF'})

if __name__=='__main__':unittest.main()
