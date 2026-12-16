"""Page every waiting/missing catalog position without large LCD variables."""
import json
import shlex
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

import r2_queue_intake as intake
from test_release43_flow_sd import Rig


class CatalogDisplayPaging(unittest.TestCase):
    def make_plan(self,root):
        key='Teileplan-'+'a'*32
        folder=root/'Bricks'/key;folder.mkdir(parents=True)
        pending=[dict(job_id='%032x'%(i+1),part='P%d'%i,color='4',quantity=i+1,status='WAITING') for i in range(300)]
        missing=[dict(part='M%d'%i,color='2',quantity=2) for i in range(300)]
        (folder/'manifest.json').write_text(json.dumps(dict(pending_parts=pending,missing_parts=missing,plates=[])))
        (root.parent/'.r2-catalog-current.json').write_text(json.dumps(dict(root=root.name,plan='Bricks/'+key+'/manifest.json')))
        return key,folder

    def test_later_and_last_pages_and_status(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=self.make_plan(root)
            offset,total,rows=intake.catalog_page(str(root),key,'pending',256)
            self.assertEqual((256,300,8),(offset,total,len(rows)))
            self.assertEqual('257x P256 C4',rows[0][1])
            offset,total,rows=intake.catalog_page(str(root),key,'missing',9999)
            self.assertEqual((296,300,4),(offset,total,len(rows)))
            self.assertEqual('2x M299 C2',rows[-1])
            doc=json.loads((folder/'manifest.json').read_text())
            doc['pending_parts'][256]['part']='x";M112\n'
            doc['pending_parts'][256]['status']='FAILED'
            (folder/'manifest.json').write_text(json.dumps(doc))
            row=intake.catalog_page(str(root),key,'pending',256)[2][0][1]
            self.assertEqual('Fehl 257x xM112 C4',row)

    def test_real_parser_and_macro_apply_and_stale_plan(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=self.make_plan(root)
            offset,total,rows=intake.catalog_page(str(root),key,'pending',256)
            rig=Rig(root);ui=rig.p['gcode_macro _CATALOG_UI'];ui['progress_key']=key
            rig.register('CATALOG_PAGE_APPLY',lambda c:rig.render('CATALOG_PAGE_APPLY',c),extended=True)
            script='CATALOG_PAGE_APPLY KEY=%s REV=0 KIND=pending OFFSET=%d TOTAL=%d ROWS=%s'%(key,offset,total,shlex.quote(json.dumps(rows,separators=(',',':'))))
            rig.cmd(script)
            self.assertEqual(rows,ui['pending_parts'])
            self.assertEqual((256,300,0),(ui['pending_parts_offset'],ui['pending_parts_total'],ui['pending_parts_page']))
            ui['pending_parts']=[['new','newer']];ui['page_revision']=1
            rig.cmd(script)
            self.assertEqual([['new','newer']],ui['pending_parts'])
            ui['progress_key']='Teileplan-'+'b'*32
            rig.cmd(script)
            self.assertEqual('Teileplan-'+'b'*32,ui['progress_key'])
            self.assertEqual([['new','newer']],ui['pending_parts'])

    def test_display_requests_next_and_previous_windows(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=self.make_plan(root)
            rig=Rig(root);ui=rig.p['gcode_macro _CATALOG_UI'];ui.update(
                progress_key=key,pending_parts=[['a'*32,str(i)] for i in range(256)],
                pending_parts_page=31,pending_parts_offset=0,pending_parts_total=300)
            requests=[]
            rig.register('CATALOG_PENDING_PARTS',lambda c:rig.render('CATALOG_PENDING_PARTS',c),extended=True)
            rig.register('_GEN_CATALOG_PAGE',lambda c:requests.append(c.get_command_parameters()),extended=True)
            rig.cmd('CATALOG_PENDING_PARTS ACTION=next')
            self.assertEqual('256',requests[-1]['OFFSET'])
            ui.update(pending_parts=[['a'*32,str(i)] for i in range(8)],pending_parts_page=0,pending_parts_offset=256)
            rig.cmd('CATALOG_PENDING_PARTS ACTION=prev')
            self.assertEqual('248',requests[-1]['OFFSET'])

    def test_async_loading_preserves_page_after_refresh(self):
        class Done(BaseException): pass
        class OnceQueue:
            def __init__(self):self.items=[]
            def put_nowait(self,item):self.items.append(item)
            def get(self):
                if not self.items:raise Done()
                return self.items.pop(0)
            def task_done(self):pass
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=self.make_plan(root)
            rig=Rig(root);ui=rig.p['gcode_macro _CATALOG_UI']
            ui.update(progress_key=key,pending_parts_offset=256,pending_parts_page=0,page_revision=0)
            service=object.__new__(intake.QueueIntake);service.root=str(root);service.pending=OnceQueue()
            service.gcode=rig.g;service.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0))
            rig.register('_GEN_CATALOG_PAGE',service.cmd_catalog_page,extended=True)
            for name in ('CATALOG_PAGE_REVISION','CATALOG_PRESERVE_WINDOW','CATALOG_PAGE_APPLY'):
                rig.register(name,lambda c,n=name:rig.render(n,c),extended=True)
            rig.cmd('CATALOG_PAGE_REVISION')
            rig.cmd('CATALOG_PRESERVE_WINDOW KEY=%s KIND=pending'%key)
            ui.update(pending_parts_offset=0,pending_parts=[])
            with patch.object(intake.os,'nice'):
                with self.assertRaises(Done):service.worker()
            self.assertEqual(256,ui['pending_parts_offset'])
            self.assertEqual('257x P256 C4',ui['pending_parts'][0][1])

    def test_large_valid_manifest_and_bounded_oversize(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=self.make_plan(root)
            manifest=folder/'manifest.json'
            with manifest.open('ab') as stream:stream.write(b' '*(16*1024*1024))
            self.assertEqual('257x P256 C4',intake.catalog_page(str(root),key,'pending',256)[2][0][1])
            import r2_postproc as pp
            with patch.object(pp,'_moonraker_gcode',return_value=True) as send:
                self.assertTrue(pp._restore_catalog_progress(str(root)))
            self.assertIn('CATALOG_PRESERVE_WINDOW KEY='+key,send.call_args.args[0])
            with manifest.open('r+b') as stream:stream.truncate(intake.MAX_CATALOG_REPORT_BYTES+1)
            with self.assertRaisesRegex(ValueError,'oversized'):
                intake.catalog_page(str(root),key,'pending',256)

    def test_pointer_and_symlink_are_not_followed(self):
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=self.make_plan(root)
            with self.assertRaises(ValueError):intake.catalog_page(str(root),'Teileplan-'+'b'*32,'pending',0)
            (folder/'manifest.json').unlink();(folder/'manifest.json').symlink_to(root.parent/'outside.json')
            with self.assertRaises(OSError):intake.catalog_page(str(root),key,'pending',0)

class RetryPageStatus(unittest.TestCase):
    def test_retry_countdown_is_read_from_persistent_journal_after_restart(self):
        import time
        from r2_durable_queue import DurableQueue
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();key,folder=CatalogDisplayPaging().make_plan(root)
            jid='%032x'%257
            db=DurableQueue(data)
            with db._connect() as sql:
                sql.execute("INSERT INTO jobs VALUES(?,?,?,'queued',0,0,?)",(jid,'catalogplan','{}','Catalogue network failed - old cache retained'))
                sql.execute('INSERT INTO job_retries(job_id,attempts,due) VALUES(?,?,?)',(jid,2,time.time()+90))
            db.close()
            label=intake.catalog_page(str(root),key,'pending',256)[2][0][1]
            self.assertTrue(label.startswith('Netz 257x P256 C4 '),label)
            self.assertRegex(label,r' C4 8[89]s$| C4 90s$')
