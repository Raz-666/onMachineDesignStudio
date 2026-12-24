"""Accepted queue copies must be the exact revisions that passed preflight."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue

class QueueSourceConsistency(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'gcodes';self.root.mkdir()
        (self.root/'part.gcode').write_text('G1 X1 E1\n')
        (self.root/'map.png').write_bytes(b'old map')
        (self.root/'preset.json').write_text('{"steps":[]}')

    def _replace_during_copy(self,role,changes):
        original=intake._copy_snapshot
        def replace(root,relative,jid,actual_role,*args,**kwargs):
            if actual_role==role:
                p=self.root/relative; replacement=p.with_name(p.name+'.replacement')
                replacement.write_bytes(changes);os.replace(replacement,p)
            return original(root,relative,jid,actual_role,*args,**kwargs)
        return patch.object(intake,'_copy_snapshot',side_effect=replace)

    def _reject(self,kind,values,role,changes):
        jid='a'*32
        with self._replace_during_copy(role,changes), self.assertRaisesRegex(ValueError,'changed'):
            intake.persist(str(self.root),kind,values,jid)
        self.assertFalse((Path(self.tmp.name)/'.r2-queue-inputs'/jid).exists())
        dbfile=Path(self.tmp.name)/'.r2-generator-queue.sqlite3'
        if dbfile.exists():
            db=DurableQueue(self.tmp.name);self.addCleanup(db.close);self.assertEqual([],db.queued())

    def test_selected_image_replacement_is_not_silently_accepted(self):
        st=(self.root/'map.png').stat()
        rev=':'.join(map(str,(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)))
        self._reject('litho',{'litho_file':'map.png','litho_file_rev':rev},'source',b'new map')

    def test_gcode_replacement_during_acceptance_is_rejected(self):
        self._reject('twist',{'twist_file':'part.gcode','deg':15},'source',b'different')

    def test_texture_map_replacement_is_rejected(self):
        self._reject('texture',{'texture_file':'part.gcode','texture_mode':'DISPLACE',
                     'texture_pattern':'MAP','texture_map':'map.png'},'map',b'different')

    def test_preset_replacement_is_rejected(self):
        self._reject('toolchain',{'toolchain_file':'part.gcode','toolchain_preset':'preset.json'},
                     'preset',b'{"steps":[{}]}')

    def test_empty_database_from_interrupted_initialization_is_reusable(self):
        import sqlite3
        db=sqlite3.connect(str(Path(self.tmp.name)/'.r2-generator-queue.sqlite3'));db.close()
        intake.persist(str(self.root),'twist',{'twist_file':'part.gcode','deg':15},'f'*32)
        db=DurableQueue(self.tmp.name);self.addCleanup(db.close)
        self.assertEqual(1,len(db.queued()))

    def test_lost_ack_retry_does_not_reopen_or_replace_frozen_source(self):
        jid='e'*32;values={'twist_file':'part.gcode','deg':15}
        intake.persist(str(self.root),'twist',values,jid)
        db=DurableQueue(self.tmp.name);self.addCleanup(db.close)
        snap=db.queued()[0][2]
        frozen=Path(intake.resolve_snapshot(str(self.root),snap['source_copy']))
        content=frozen.read_bytes();(self.root/'part.gcode').unlink()
        self.assertEqual(jid,intake.persist(str(self.root),'twist',values,jid))
        self.assertEqual(content,frozen.read_bytes());self.assertEqual(1,len(db.queued()))
        with self.assertRaisesRegex(ValueError,'already used'):
            intake.persist(str(self.root),'twist',dict(values,deg=20),jid)
        with self.assertRaisesRegex(ValueError,'already used'):
            intake.persist(str(self.root),'scale',values,jid)

    def test_cake_pair_lost_ack_retry_after_source_deleted(self):
        jid='1'*32;values={'cake_file':'part.gcode','part':'BOTH'}
        intake.persist(str(self.root),'cake',values,jid)
        db=DurableQueue(self.tmp.name);self.addCleanup(db.close)
        self.assertEqual(2,len(db.queued()));(self.root/'part.gcode').unlink()
        self.assertEqual(jid,intake.persist(str(self.root),'cake',values,jid))
        self.assertEqual(2,len(db.queued()))
        with self.assertRaisesRegex(ValueError,'already used'):
            intake.persist(str(self.root),'cake',dict(values,z=8),jid)

    def test_cake_pair_copy_failure_cleans_partial_inputs(self):
        with patch.object(intake,'_snapshot_chunks',side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError,'disk full'):
                intake.persist(str(self.root),'cake',{'cake_file':'part.gcode','part':'BOTH'},'c'*32)
        base=Path(self.tmp.name)/'.r2-queue-inputs'
        self.assertFalse((base/('c'*32)).exists())

    def test_cake_pair_replacement_rejected_and_both_cleaned(self):
        import hashlib
        jid='d'*32;child=hashlib.sha256(('cake-lower:'+jid).encode()).hexdigest()[:32]
        original=intake._copy_snapshot
        def replace(root,relative,job,role,*args,**kwargs):
            if job==child:
                replacement=self.root/'new.gcode';replacement.write_text('different')
                os.replace(replacement,self.root/relative)
            return original(root,relative,job,role,*args,**kwargs)
        with patch.object(intake,'_copy_snapshot',side_effect=replace), self.assertRaisesRegex(ValueError,'changed'):
            intake.persist(str(self.root),'cake',{'cake_file':'part.gcode','part':'BOTH'},jid)
        base=Path(self.tmp.name)/'.r2-queue-inputs'
        self.assertFalse((base/jid).exists());self.assertFalse((base/child).exists())

    def test_map_larger_than_limit_never_copied(self):
        with open(self.root/'map.png','wb') as f:f.truncate(16*1024*1024+1)
        with patch.object(intake,'_copy_snapshot',wraps=intake._copy_snapshot) as copy:
            with self.assertRaisesRegex(ValueError,'16 MiB'):
                intake.persist(str(self.root),'texture',{'texture_file':'part.gcode',
                    'texture_mode':'DISPLACE','texture_pattern':'MAP','texture_map':'map.png'},'b'*32)
            self.assertFalse(copy.called)

if __name__=='__main__':unittest.main()
