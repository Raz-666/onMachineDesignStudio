import tempfile, unittest
from pathlib import Path
from r2_path_preview import gcode_segments, obj_segments, render_png, PNG

class PathPreview(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.file=Path(self.temp.name)/'input'
    def test_extrusion_and_retract(self):
        self.file.write_text('G90\nM83\nG1 X0 Y0 Z0.2\nG1 X10 E1\nG1 E-1\nG1 X20 E1.5\n')
        segments,warnings=gcode_segments(self.file)
        self.assertEqual(len(segments),2); self.assertAlmostEqual(segments[1][0][0], 10+10/1.5)
        self.assertTrue(render_png(segments,128).startswith(PNG))
    def test_unknown_does_not_invent_path(self):
        self.file.write_text('G90\nM83\nG1 X0 Y0 Z0.2\nMYSTERY\nG1 X10 E1\n')
        seg,w=gcode_segments(self.file);self.assertEqual(seg,[]);self.assertTrue(w)
    def test_obj_faces_and_negative_indices(self):
        self.file.write_text('v 0 0 0\nv 1 0 0\nv 0 1 1\nf -3 -2 -1\n')
        seg=obj_segments(self.file);self.assertEqual(len(seg),3);self.assertTrue(render_png(seg,64).startswith(PNG))
    def test_helical_arc_uses_extruded_chords(self):
        self.file.write_text("G90\nM83\nG1 X10 Y0 Z0.2\nG3 X0 Y10 Z1.2 I-10 J0 E2\n")
        seg,w=gcode_segments(self.file)
        self.assertGreater(len(seg),10)
        self.assertEqual(seg[0][0],(10.0,0.0,0.2))
        self.assertEqual(seg[-1][1],(0.0,10.0,1.2))
        self.assertEqual(w,[])
    def test_limit(self):
        self.file.write_text('v 0 0 0\nv 1 0 0\nl 1 2\n')
        with self.assertRaises(ValueError):obj_segments(self.file,max_segments=0)

class LargePreview(unittest.TestCase):
    def test_more_than_old_segment_limit_streams_and_renders(self):
        from r2_path_preview import SegmentSpool
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'many.gcode'
            with src.open('w') as stream:
                stream.write('G90\nM83\nG1 X0 Y0 Z1\n')
                for i in range(150010):stream.write('G1 X%d E0.01\n'%(i%2))
            with SegmentSpool(d) as segments:
                actual,w=gcode_segments(src,segments=segments)
                self.assertIs(actual,segments);self.assertGreater(len(segments),150000)
                self.assertTrue(render_png(segments,size=32).startswith(PNG))
                self.assertEqual(len(list(segments)),len(segments))
    def test_obj_old_vertices_can_be_used_after_old_vertex_limit(self):
        from r2_path_preview import SegmentSpool
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'many.obj'
            with src.open('w') as stream:
                for i in range(300010):stream.write('v %d 0 0\n'%i)
                stream.write('f 1 2 300010\n')
            with SegmentSpool(d) as seg:
                obj_segments(src,segments=seg,spool_dir=d)
                self.assertEqual(3,len(seg));a=list(seg)
                self.assertEqual((0.,0.,0.),a[0][0]);self.assertEqual((300009.,0.,0.),a[1][1])
                self.assertTrue(render_png(seg,size=32).startswith(PNG))
