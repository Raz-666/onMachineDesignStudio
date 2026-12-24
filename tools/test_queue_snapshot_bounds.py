"""Input snapshot copying and duplicate comparisons use fixed revisions."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import r2_queue_intake as intake

class SnapshotBounds(unittest.TestCase):
    def test_reads_only_the_original_size_even_if_stream_grows(self):
        class Growing:
            def __init__(self):self.calls=0
            def read(self,n):self.calls+=1;return b'x'*n
        stream=Growing();self.assertEqual(b'x'*33,b''.join(intake._snapshot_chunks(stream,33)))
        self.assertEqual(1,stream.calls)
        with self.assertRaisesRegex(ValueError,'shortened'):
            list(intake._snapshot_chunks(io.BytesIO(b'abc'),4))

    def test_source_growing_during_copy_never_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'part.gcode';source.write_bytes(b'original')
            original=intake._snapshot_chunks;called=[]
            def mutate(stream,size):
                for block in original(stream,size):
                    if not called:
                        called.append(1)
                        with source.open('ab') as f:f.write(b'new data')
                    yield block
            with patch.object(intake,'_snapshot_chunks',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'source changed'):
                    intake._copy_snapshot(str(root),'part.gcode','a'*32,'source')
            dest=Path(d)/'.r2-queue-inputs'/('a'*32)/'source'/'part.gcode'
            self.assertFalse(dest.exists());self.assertFalse(list(dest.parent.glob('.pending-*')))
            ref,revision,_=intake._copy_snapshot(str(root),'part.gcode','a'*32,'source')
            self.assertEqual(source.read_bytes(),Path(intake.resolve_snapshot(str(root),ref)).read_bytes())

    def test_duplicate_retry_detects_replaced_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();source=root/'part.gcode';source.write_text('original')
            ref,_,_=intake._copy_snapshot(str(root),'part.gcode','b'*32,'source')
            saved=Path(intake.resolve_snapshot(str(root),ref));saved.write_text('different')
            with self.assertRaisesRegex(ValueError,'different source'):
                intake._copy_snapshot(str(root),'part.gcode','b'*32,'source')
            self.assertEqual('original',source.read_text())

if __name__=='__main__':unittest.main()
