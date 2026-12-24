"""Fault injection for direct groups and owned strict output replay."""
import errno
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_output_group as group
import r2_strict_plate_recovery as strict

class GroupStrictIntegrity(unittest.TestCase):
    def test_duplicate_targets_never_publish(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a';b=p/'b';a.write_text('a');b.write_text('b');target=p/'out.gcode'
            for coherent in (False,True):
                with self.assertRaisesRegex(ValueError,'duplicate output target'):
                    group.publish_group([(a,target),(b,target)],collision=lambda x:str(x)+'B',coherent=coherent)
            self.assertFalse(target.exists())

    def test_cancel_during_noncoherent_set_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a';b=p/'b';a.write_text('a');b.write_text('b');calls=[]
            def tick():
                calls.append(1)
                if len(calls)==2:raise InterruptedError('stop')
            with self.assertRaises(InterruptedError):group.publish_group([(a,p/'x'),(b,p/'y')],tick=tick)
            self.assertFalse((p/'x').exists());self.assertFalse((p/'y').exists())

    def test_rollback_failure_is_explicit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'a';b=p/'b';a.write_text('a');b.write_text('b');real=os.link
            def fail(src,dst,**kw):
                if str(dst).endswith('/y'):raise OSError(errno.ENOSPC,'link failed')
                return real(src,dst,**kw)
            with patch.object(group.os,'link',side_effect=fail),patch.object(group.os,'unlink',side_effect=OSError(errno.EACCES,'rollback failed')):
                with self.assertRaisesRegex(OSError,'rollback incomplete'):
                    group.publish_group([(a,p/'x'),(b,p/'y')])
            self.assertTrue((p/'x').exists())

    def strict_fixture(self,root):
        plan='Teileplan-'+'a'*32;jid='b'*32
        folder=root/'Bricks'/plan/'Platte-00001'/'Bricks'/'OriginalGcode-V1';folder.mkdir(parents=True)
        path=folder/'V1_Bricks_C4_P1.gcode';path.write_bytes(b'G90\n')
        record={'file':path.name,'gcode_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
        manifest=folder/'manifest.json';manifest.write_text(json.dumps({'plates':[record]}))
        return {'plan':plan,'number':1,'job_id':jid},path,manifest,record

    def test_duplicate_strict_receipt_does_not_report_twice(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);payload,path,manifest,record=self.strict_fixture(root)
            manifest.write_text(json.dumps({'plates':[record,record]}))
            with patch('r2_job_service.validate_job_output',return_value={'ok':True}):
                with self.assertRaisesRegex(ValueError,'duplicate strict plate'):
                    strict.recover(d,payload)
            self.assertTrue(path.is_file())

    def test_changed_strict_file_during_hash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);payload,path,manifest,record=self.strict_fixture(root);calls=[]
            def tick():
                calls.append(1)
                if len(calls)==2:
                    with path.open('ab') as f:f.write(b'change')
            with self.assertRaisesRegex(ValueError,'changed during recovery'):
                strict.recover(d,payload,tick=tick)
            self.assertTrue(path.read_bytes().endswith(b'change'))

if __name__=='__main__':unittest.main()
