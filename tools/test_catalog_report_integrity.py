"""Catalog status reports stay bounded and never follow an escaping alias."""
import json
import os
import socket
import tempfile
import unittest
from pathlib import Path
import r2_queue_intake as intake
from r2_retry_policy import is_remote_unavailable

class CatalogReportIntegrity(unittest.TestCase):
    def test_deferred_child_symlink_parent_rejected(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as ext:
            root=Path(d);plan='Teileplan-'+'a'*32;jid='b'*32;folder=root/'Bricks'/plan;folder.mkdir(parents=True)
            (folder/'manifest.json').write_text(json.dumps({'pending_parts':[{'job_id':jid,'status':'WAITING'}]}))
            external=Path(ext)/'manifest.json';external.write_text('{"plates": []}')
            (root/'alias').symlink_to(ext,target_is_directory=True)
            with self.assertRaisesRegex(ValueError,'unsafe deferred plan path'):
                intake.complete_pending_part(str(root),{'folder':'Bricks','plan':plan,'job_id':jid},[str(root/'alias'/'manifest.json')])
            self.assertEqual('WAITING',json.loads((folder/'manifest.json').read_text())['pending_parts'][0]['status'])

    def test_bounded_and_regular_report_required(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);report=root/'manifest.json'
            with report.open('wb') as f:f.truncate(intake.MAX_CATALOG_REPORT_BYTES+1)
            with self.assertRaisesRegex(ValueError,'unsafe catalog report'):intake._read_catalog_report(report)
            report.unlink();report.write_text('[]')
            with self.assertRaisesRegex(ValueError,'invalid catalog report'):intake._read_catalog_report(report)
            report.unlink();target=root/'target';target.write_text('{}');report.symlink_to(target)
            with self.assertRaises(OSError):intake._read_catalog_report(report)

    def test_temporary_dns_failure_is_remote_not_local_disk(self):
        self.assertTrue(is_remote_unavailable(socket.gaierror(socket.EAI_AGAIN,'temporary DNS error')))
        self.assertFalse(is_remote_unavailable(socket.gaierror(socket.EAI_NONAME,'no host')))
        self.assertFalse(is_remote_unavailable(OSError(28,'disk full')))


class CatalogReceiptFsync(unittest.TestCase):
    def test_retry_syncs_already_written_deferred_report(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p='Teileplan-'+'a'*32;c='Teileplan-'+'b'*32;jid='c'*32
            parent=root/'Bricks'/p;child=root/'Bricks'/c;parent.mkdir(parents=True);child.mkdir()
            (parent/'manifest.json').write_text(json.dumps({'pending_parts':[{'job_id':jid,'status':'WAITING'}]}))
            (child/'manifest.json').write_text(json.dumps({'plates':[{'file':'plate.gcode'}]}))
            ref={'folder':'Bricks','plan':p,'job_id':jid}
            with patch.object(intake,'_catalog_fsync_dir',side_effect=OSError('fsync failed')):
                with self.assertRaises(OSError):intake.complete_pending_part(str(root),ref,[str(child/'manifest.json')])
            self.assertEqual('PLANNED',json.loads((parent/'manifest.json').read_text())['pending_parts'][0]['status'])
            actual=intake._catalog_fsync_dir
            with patch.object(intake,'_catalog_fsync_dir',wraps=actual) as sync:
                self.assertEqual('PLANNED',intake.complete_pending_part(str(root),ref,[str(child/'manifest.json')]))
                sync.assert_called_once_with(str(parent))

if __name__=='__main__':unittest.main()
