"""Frame list user settings survive expanded generator internals and cancellation."""
import tempfile, unittest
from pathlib import Path
import r2_frame_plate as frame

class FrameListCompatibility(unittest.TestCase):
    def job(self):
        return frame.snapshot(dict(frame_w=30,frame_h=40,frame_depth=3,frame_border=5,
                                   frame_hang='OFF',frame_ironing=False),.4)
    def test_saved_old_internal_defaults_do_not_block_frames(self):
        job=self.job()
        for key in ('tick','plan_only','plate_index'):self.assertNotIn(key,job)
        old=dict(job,tick='None',plate_index='None',plan_only=False)
        with tempfile.TemporaryDirectory() as d:
            path=Path(frame.build([old],(0,0,180,130),d)[0])
            self.assertTrue(path.is_file());self.assertIn('PRINT_END',path.read_text())
    def test_cancel_propagates_into_renderer(self):
        class Cancel(Exception):pass
        calls=[]
        def tick():
            calls.append(1)
            if len(calls)>2:raise Cancel()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(Cancel):frame.build([self.job()],(0,0,180,130),d,tick=tick)
            self.assertFalse(list(Path(d).rglob('*.gcode')))
