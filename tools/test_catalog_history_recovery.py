"""Bounded idle reconciliation reaches beyond the recent startup window."""
import json
import tempfile
import unittest
from pathlib import Path
from r2_durable_queue import DurableQueue


class CatalogHistoryRecovery(unittest.TestCase):
    def test_old_receipts_beyond_recent_window_are_repaired_in_batches(self):
        with tempfile.TemporaryDirectory() as data:
            root = Path(data) / 'gcodes'
            plan = root / 'Bricks' / ('Teileplan-' + 'b' * 32)
            plan.mkdir(parents=True)
            first = 'a' * 32
            doc = {'schema': 'r2-strict-source-plates/1', 'plates': [
                {'job_id': first, 'number': 1, 'status': 'QUEUED'}],
                'pending_parts': [], 'missing_parts': [], 'complete_requested_bom': False}
            manifest = plan / 'manifest.json'
            manifest.write_text(json.dumps(doc))
            db = DurableQueue(data)
            self.addCleanup(db.close)
            source = {'schema': 1, 'data': {'plan': plan.name, 'plan_root': 'gcodes', 'number': 1}}
            with db._connect() as sql:
                sql.execute("INSERT INTO jobs VALUES(?,?,?,'completed',0,0,'')", (first, 'strictsource', json.dumps(source)))
                rows = [('%032x' % (i + 1), 'bricksplate', json.dumps({'schema':1,'data':{'batch':'c'*32, 'instances':[{}]}}), 1.0)
                        for i in range(1001)]
                sql.executemany("INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,'completed',?,?)",
                                [(jid,kind,payload,t,t) for jid,kind,payload,t in rows])
            db.reconcile_catalog_completed()
            self.assertEqual('QUEUED', json.loads(manifest.read_text())['plates'][0]['status'])
            cursor, done = db.reconcile_catalog_history(0, 64)
            self.assertFalse(done)
            self.assertEqual('DONE', json.loads(manifest.read_text())['plates'][0]['status'])
            seen = cursor
            while not done:
                cursor, done = db.reconcile_catalog_history(cursor, 64)
                self.assertGreaterEqual(cursor, seen)
                seen = cursor
            self.assertEqual(1002, cursor)

    def test_invalid_cursor_and_limit_are_rejected(self):
        with tempfile.TemporaryDirectory() as data:
            db = DurableQueue(data)
            self.addCleanup(db.close)
            for args in [(-1, 10), (0, 0), (0, 257), (True, 1)]:
                with self.assertRaises(ValueError):
                    db.reconcile_catalog_history(*args)

    def test_idle_rescan_repairs_a_later_transient_report_failure_without_restart(self):
        from unittest.mock import patch
        import r2_postproc as pp
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';plan=root/'Bricks'/('Teileplan-'+'b'*32);plan.mkdir(parents=True)
            jid='a'*32;manifest=plan/'manifest.json'
            manifest.write_text(json.dumps({'plates':[{'job_id':jid,'number':1,'status':'QUEUED'}],
                'pending_parts':[],'missing_parts':[],'complete_requested_bom':False}))
            db=DurableQueue(data);self.addCleanup(db.close);state={};history=[0,False,0]
            self.assertTrue(pp._catalog_history_tick(db,state,history,now=0))
            self.assertTrue(history[1]);self.assertEqual(300,history[2])
            payload={'schema':1,'data':{'plan':plan.name,'plan_root':'gcodes','number':1}}
            with db._connect() as sql:
                sql.execute("INSERT INTO jobs VALUES(?,?,?,'completed',0,0,'')",(jid,'strictsource',json.dumps(payload)))
            self.assertFalse(pp._catalog_history_tick(db,state,history,now=299))
            # A real receipt update can fail while its reconciliation code
            # catches the filesystem error. The following sweep must revisit it.
            with patch.object(intake,'sync_catalog_completed',return_value=None):
                pp._catalog_history_tick(db,state,history,now=300)
            self.assertEqual('QUEUED',json.loads(manifest.read_text())['plates'][0]['status'])
            pp._catalog_history_tick(db,state,history,now=600)
            self.assertEqual('DONE',json.loads(manifest.read_text())['plates'][0]['status'])

    def test_scan_errors_do_not_advance_cursor_and_later_retry(self):
        import r2_postproc as pp
        class Journal:
            calls=0
            def reconcile_catalog_history(self,cursor):
                self.calls+=1
                if self.calls==1:raise OSError('temporary disk error')
                return 42,True
        journal=Journal();history=[7,False,0];state={}
        with self.assertRaises(OSError):pp._catalog_history_tick(journal,state,history,now=10)
        self.assertEqual([7,False,0],history)
        self.assertTrue(pp._catalog_history_tick(journal,state,history,now=15))
        self.assertEqual([42,True,315],history)

    def test_power_loss_after_top_level_commit_recovers_latest_pointer(self):
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();db=DurableQueue(data);self.addCleanup(db.close)
            def add(ident,created):
                name='Teileplan-'+ident*32;folder=root/'Bricks'/name;folder.mkdir(parents=True)
                (folder/'manifest.json').write_text(json.dumps({'plates':[],'missing_parts':[{'part':ident,'quantity':1}]}))
                rel='gcodes/Bricks/'+name+'/manifest.json'
                with db._connect() as sql:
                    sql.execute("INSERT INTO jobs VALUES(?,?,?,'completed',0,0,'')",(ident*32,'catalogplan',json.dumps({'schema':1,'data':{'action':'gcode'}})))
                    sql.execute('INSERT INTO plate_batches(parent_id,created,receipt) VALUES(?,?,?)',(ident*32,created,rel))
                return name
            old=add('a',1);new=add('b',2)
            state={};history=[0,False,0]
            pp._catalog_history_tick(db,state,history,now=10)
            pointer=Path(data)/'.r2-catalog-current.json'
            self.assertEqual('Bricks/'+new+'/manifest.json',json.loads(pointer.read_text())['plan'])
            # An older sweep candidate must not overwrite a newer committed pointer.
            db._catalog_history_latest=(1,1,'gcodes/Bricks/'+old+'/manifest.json')
            self.assertFalse(db.reconcile_catalog_pointer())
            self.assertEqual('Bricks/'+new+'/manifest.json',json.loads(pointer.read_text())['plan'])
            # An intentionally removed latest plan is not recreated or selected.
            pointer.unlink();(root/'Bricks'/new/'manifest.json').unlink()
            history=[0,False,0];pp._catalog_history_tick(db,state,history,now=400)
            self.assertFalse(pointer.exists())

class CatalogPointerRace(unittest.TestCase):
    def test_pointer_replaced_during_read_is_preserved(self):
        import os
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';plan=root/'Bricks'/('Teileplan-'+'a'*32)
            plan.mkdir(parents=True);(plan/'manifest.json').write_text('{}')
            db=DurableQueue(data);self.addCleanup(db.close)
            db._catalog_history_latest=(10,10,'gcodes/Bricks/'+plan.name+'/manifest.json')
            pointer=Path(data)/'.r2-catalog-current.json'
            pointer.write_text(json.dumps({'root':'gcodes','plan':'Bricks/Teileplan-'+'b'*32+'/manifest.json'}))
            replacement=Path(data)/'replacement';replacement.write_text('user selection')
            real_stat=os.stat;replaced=[]
            def swap(path,*args,**kwargs):
                if str(path)==str(pointer) and kwargs.get('follow_symlinks') is False and not replaced:
                    replaced.append(True);os.replace(replacement,pointer)
                return real_stat(path,*args,**kwargs)
            with patch('r2_durable_queue.os.stat',side_effect=swap):
                self.assertFalse(db.reconcile_catalog_pointer())
            self.assertTrue(replaced);self.assertEqual('user selection',pointer.read_text())

class BotanicalPointerRecovery(unittest.TestCase):
    def test_completed_botanical_plan_restores_current_pointer(self):
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';plan=root/'Bricks'/('Teileplan-'+'a'*32);plan.mkdir(parents=True)
            (plan/'manifest.json').write_text(json.dumps({'plates':[],'missing_parts':[]}))
            db=DurableQueue(data);self.addCleanup(db.close)
            with db._connect() as sql:
                sql.execute("INSERT INTO jobs VALUES(?,?,?,'completed',0,0,'')",('a'*32,'botanicals',json.dumps({'schema':1,'data':{'values':{'botanical_export_mode':'PARTS'}}})))
                sql.execute('INSERT INTO plate_batches(parent_id,created,receipt) VALUES(?,?,?)',('a'*32,1,'gcodes/Bricks/'+plan.name+'/manifest.json'))
            pp._catalog_history_tick(db,{},[0,False,0],now=10)
            self.assertEqual('Bricks/'+plan.name+'/manifest.json',json.loads((Path(data)/'.r2-catalog-current.json').read_text())['plan'])
