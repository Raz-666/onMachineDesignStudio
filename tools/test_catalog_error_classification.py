"""Missing source, transient transport and processing faults are distinct."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box
import r2_catalog
import r2_queue_intake as intake
import r2_practical as practical
import r2_frozen_catalog as frozen
import lego_rebrickable_ldraw_catalog as lego
from r2_catalog import CatalogError,CatalogSourceMissing
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
from test_catalog_preparation_queue import SETTINGS
from test_bricks_plate_jobs import mesh
from test_release49_bricks_gcode import prism,source

class CatalogErrorClassification(unittest.TestCase):
    def setup_queue(self,root,db):
        state,reg,msg,env=QueueLifecycle().make_queue(root);state.update(durable_journal=db,durable_jobs={},durable_ready=True)
        nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_submit_brick_plates')]
        exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<classification>','exec'),env)
        return msg,env
    def rows(self):
        return [dict(id=k,color='4',quantity=i,data={'part_num':k}) for i,k in enumerate(('good','absent','invalid','offline'),1)]
    def check_report(self,report,db):
        self.assertEqual([('absent',2)],[(x['part'],x['quantity']) for x in report['missing_parts']])
        states={x['part']:x for x in report['pending_parts']}
        self.assertEqual('FAILED',states['invalid']['status']);self.assertEqual(3,states['invalid']['quantity'])
        self.assertIn('ambiguous',states['invalid']['reason']);self.assertEqual('WAITING',states['offline']['status'])
        self.assertEqual(4,states['offline']['quantity']);self.assertFalse(report['complete_requested_bom'])
        self.assertEqual(1,len(report['plates']));self.assertEqual(1,db.retry_waiting())
    def test_practical_partial_report_and_paging_distinguish_source_and_processing_failure(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close);msg,env=self.setup_queue(root,db)
            def load(http,row,tick):
                if row['id']=='absent':raise CatalogSourceMissing('original geometry unavailable')
                if row['id']=='invalid':raise CatalogError('ambiguous mapping')
                if row['id']=='offline':raise CatalogError('Catalogue network failed - old cache retained')
                return mesh(),{'kind':'fixture'}
            with patch.object(practical,'checked_engine',return_value=Path(data)),patch.object(practical,'source_mesh',side_effect=load):
                result=practical.build(None,self.rows(),str(root),submit_plates=env['_submit_brick_plates'],defer_remote=True,**SETTINGS)
            report=json.loads(Path(result[0]).read_text());self.check_report(report,db)
            offset,total,items=intake.catalog_page(str(root),Path(result[0]).parent.name,'pending',0)
            self.assertEqual(2,total);self.assertTrue(any('Fehl 3x invalid' in row[1] for row in items))
            self.assertTrue(any('4x offline' in row[1] for row in items))
            self.assertTrue(any('1 Positionen werden automatisch nachgeholt' in x for x in msg))
    def test_strict_partial_preserves_available_and_only_real_missing_in_bom(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close);msg,env=self.setup_queue(root,db)
            fake=source(prism(box(0,0,8,8)));actual=frozen.capture_part
            def capture(http,row,config,tick):
                if row['id']=='absent':raise CatalogSourceMissing('original geometry unavailable')
                if row['id']=='invalid':raise CatalogError('ambiguous mapping')
                if row['id']=='offline':raise CatalogError('Catalogue network failed - old cache retained')
                return actual(http,dict(row,id='fixture',data={'part_num':'fixture'}),config,tick)
            with patch.object(frozen,'capture_part',side_effect=capture):
                result=env['_submit_strict_source_plates'](fake,self.rows(),SETTINGS,lambda:None)
            report=json.loads(Path(result[0]).read_text());self.check_report(report,db)
    def test_deferred_child_processing_failure_propagates_to_parent_not_missing(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';parent=root/'Bricks'/('Teileplan-'+'a'*32);child=root/'Bricks'/('Teileplan-'+'b'*32)
            parent.mkdir(parents=True);child.mkdir(parents=True);jid='c'*32
            (parent/'manifest.json').write_text(json.dumps({'requested_instances':3,'pending_parts':[{'job_id':jid,'part':'123','color':'4','quantity':3,'status':'WAITING'}],'missing_parts':[],'plates':[]}))
            (child/'manifest.json').write_text(json.dumps({'missing_parts':[],'plates':[],'pending_parts':[{'status':'FAILED','reason':'ambiguous mapping'}]}))
            status=intake.complete_pending_part(str(root),{'folder':'Bricks','plan':parent.name,'job_id':jid},[str(child/'manifest.json')])
            report=json.loads((parent/'manifest.json').read_text())
            self.assertEqual('FAILED',status);self.assertEqual('ambiguous mapping',report['pending_parts'][0]['reason'])
            self.assertEqual([],report['missing_parts']);self.assertFalse(report['complete_requested_bom'])
            self.assertEqual('FAILED',intake.complete_pending_part(str(root),{'folder':'Bricks','plan':parent.name,'job_id':jid},[str(child/'manifest.json')]))
    def test_network_error_does_not_trigger_practical_alternate(self):
        row=dict(id='13591',data={'part_num':'13591'},color='4',quantity=1)
        with tempfile.TemporaryDirectory() as data,patch.dict('os.environ',{'R2_PRACTICAL_HOME':data}):
            with patch.object(lego,'part_mesh',side_effect=CatalogError('Catalogue network failed - old cache retained')) as query:
                with self.assertRaisesRegex(CatalogError,'network'):practical.source_mesh(None,row,lambda:None)
                self.assertEqual(1,query.call_count)
            with patch.object(lego,'part_mesh',side_effect=[CatalogSourceMissing('original missing'),(mesh(),{'dependencies':{}})]) as query:
                _,info=practical.source_mesh(None,row,lambda:None)
                self.assertEqual(2,query.call_count);self.assertEqual('practical-alternate-mold',info['kind'])
    def test_ldraw_missing_uses_explicit_missing_type(self):
        class NoSource:
            def get(self,*a,**k):return None
        with self.assertRaises(CatalogSourceMissing):lego.LDraw(NoSource()).load('missing.dat')

    def test_whole_job_reports_processing_fault_separately_from_missing_source(self):
        import r2_bricks_gcode as strict
        fake=source(prism(box(0,0,8,8)))
        fake.pages[lego.BASE+'parts/absent/']={'external_ids':{'LDraw':['absent']}}
        actual=lego.part_mesh
        def load(http,row,tick):
            if row['part_num']=='invalid':raise CatalogError('ambiguous mapping')
            return actual(http,row,tick)
        rows=[dict(id='fixture',color='4',quantity=1,data={'part_num':'fixture'}),
              dict(id='absent',color='4',quantity=2,data={'part_num':'absent'}),
              dict(id='invalid',color='4',quantity=3,data={'part_num':'invalid'})]
        with tempfile.TemporaryDirectory() as data,patch.object(lego,'part_mesh',side_effect=load):
            result=strict.build(fake,rows,data,**SETTINGS)
            report=json.loads(Path(result[-1]).read_text())
            self.assertEqual(['absent'],[x['part'] for x in report['missing_parts']])
            self.assertEqual(['invalid'],[x['part'] for x in report['failed_parts']])
            self.assertEqual(6,report['quantity_check']['requested_instances'])
            self.assertEqual(1,report['quantity_check']['generated_instances'])
            bom=(Path(result[-1]).parent/'BOM.csv').read_text()
            self.assertIn('failure_reason',bom);self.assertIn('missing_reason',bom)
