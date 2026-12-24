"""A committed empty catalog plan survives a lost commit acknowledgement."""
import ast,copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import r2_postproc as pp
import r2_frozen_catalog as frozen
from r2_catalog import CatalogError, CatalogSourceMissing
from r2_durable_queue import DurableQueue
from test_queue_lifecycle_block import QueueLifecycle,FUNCTIONS
from test_catalog_preparation_queue import SETTINGS

class CatalogReceiptCommit(unittest.TestCase):
    def test_empty_plans_keep_report_and_missing_list_after_commit_ack_loss(self):
        for mode in ('strict','practical'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as data:
                root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
                state,reg,msg,env=QueueLifecycle().make_queue(root)
                state.update(durable_journal=db,durable_jobs={},durable_ready=True)
                nodes=[copy.deepcopy(FUNCTIONS[n]) for n in ('_submit_strict_source_plates','_submit_brick_plates')]
                exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'<receipt>','exec'),env)
                # A durable planner exists and has been claimed by the worker.
                jid=db.enqueue('shape',{});db.transition(jid,'queued','running')
                actual=db.enqueue_plate_batch
                def lost_ack(*args,**kwargs):
                    actual(*args,**kwargs)
                    raise OSError('commit acknowledgement lost')
                row={'id':'missing123','color':'4','quantity':2,'data':{'part_num':'missing123'}}
                missing=[{'position':1,'part':'missing123','color':'4','quantity':2,'reason':'not found'}]
                with patch.object(pp._JOB_REPORT_CONTEXT,'durable_id',jid,create=True),patch.object(db,'enqueue_plate_batch',side_effect=lost_ack):
                    with self.assertRaises(OSError):
                        if mode=='strict':
                            with patch.object(frozen,'capture_part',side_effect=CatalogSourceMissing('not found')):
                                env['_submit_strict_source_plates'](None,[row],SETTINGS,lambda:None)
                        else:
                            env['_submit_brick_plates']([],SETTINGS,[],lambda:None,missing_parts=missing,requested_instances=2)
                with db._connect() as sql:receipt=sql.execute('SELECT receipt FROM plate_batches WHERE parent_id=?',(jid,)).fetchone()[0]
                report=Path(data)/receipt
                self.assertTrue(report.is_file())
                self.assertEqual(2,json.loads(report.read_text())['missing_parts'][0]['quantity'])
                pointer=json.loads((Path(data)/'.r2-catalog-current.json').read_text())
                self.assertTrue(str(report).endswith(pointer['plan']))
                self.assertEqual(('completed',0),db.defer(jid,'lost acknowledgement'))
                db.close();db=DurableQueue(data);self.addCleanup(db.close)
                self.assertTrue(report.is_file());self.assertEqual([],db.queued())
