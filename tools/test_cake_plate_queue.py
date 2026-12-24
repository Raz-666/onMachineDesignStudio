"""Independent cake halves: atomic acceptance, snapshot ownership and recovery."""
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import r2_queue_intake as intake
from r2_durable_queue import DurableQueue
import r2_postproc as pp
import r2_cake

class CakePlateQueue(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.data=Path(self.tmp.name); self.root=self.data/'gcodes'; self.root.mkdir()
        self.source=Path(pp.make_shape(height=3,walls=1,base=3,out_dir=str(self.root))[0])
        self.original=self.source.read_bytes();self.jid='a'*32
        self.values={'cake_file':self.source.name,'pitch':0,'roll':0,'z_offset':1.5,'part':'BOTH','reorient':0}

    def test_restart_cancel_and_remaining_copy(self):
        intake.persist(str(self.root),'cake',self.values,self.jid)
        q=DurableQueue(str(self.data)); rows=q.queued(); self.assertEqual(2,len(rows))
        copies=[Path(intake.resolve_snapshot(str(self.root),r[2]['source_copy'])) for r in rows]
        self.assertNotEqual(copies[0].stat().st_ino,copies[1].stat().st_ino)
        self.source.unlink();q.close();q=DurableQueue(str(self.data));self.addCleanup(q.close)
        q.transition(rows[0][0],'queued','cancelled'); self.assertFalse(copies[0].exists())
        self.assertEqual(self.original,copies[1].read_bytes())
        payload=pp._intake_payload('cake',q.queued()[0][2],str(self.root))
        self.assertEqual('LOWER',payload['args']['part'])
        outputs,_=r2_cake.cut_cake(str(copies[1]),out_dir=str(self.root),part='LOWER',z_offset=1.5)
        self.assertEqual(1,len(outputs));self.assertTrue(Path(outputs[0]).is_file())

    def test_capacity_failure_rolls_back_both_and_cleans_snapshots(self):
        with patch.object(intake,'MAX_PENDING',1):
            with self.assertRaisesRegex(ValueError,'queue full'):
                intake.persist(str(self.root),'cake',self.values,self.jid)
        with sqlite3.connect(str(self.data/'.r2-generator-queue.sqlite3')) as db:
            self.assertEqual(0,db.execute('SELECT count(*) FROM jobs').fetchone()[0])
        child=hashlib.sha256(('cake-lower:'+self.jid).encode()).hexdigest()[:32]
        for jid in (self.jid,child):self.assertFalse((self.data/'.r2-queue-inputs'/jid).exists())

    def test_source_change_between_copies_is_rejected(self):
        copy=intake._copy_snapshot; calls=[]
        def change(*args,**kwargs):
            result=copy(*args,**kwargs); calls.append(1)
            if len(calls)==1:self.source.write_bytes(b'changed')
            return result
        with patch.object(intake,'_copy_snapshot',side_effect=change):
            with self.assertRaisesRegex(ValueError,'source changed'):
                intake.persist(str(self.root),'cake',self.values,self.jid)
        self.assertFalse((self.data/'.r2-generator-queue.sqlite3').exists())

if __name__=='__main__': unittest.main()
