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
    def test_obj_unknown_geometry_requires_explicit_warning_receiver(self):
        self.file.write_text('v 0 0 0\nv 1 0 0\nl 1 2\ncurv 0 1 1 2\n')
        with self.assertRaisesRegex(ValueError, 'OBJ'):
            obj_segments(self.file)
        warnings=set()
        segments=obj_segments(self.file,warnings=warnings)
        self.assertEqual(1,len(segments));self.assertTrue(warnings)

    def test_obj_metadata_remains_supported_and_malformed_geometry_fails(self):
        self.file.write_text('o part\ng mesh\ns off\nvt 0 0\nvn 0 0 1\nv 0 0 0\nv 1 0 0\nl 1 2\n')
        warnings=set(); self.assertEqual(1,len(obj_segments(self.file,warnings=warnings)))
        self.assertFalse(warnings)
        for line in ('v 0 0', 'v 1 2 3 0.5', 'f 1 2', 'l 1'):
            with self.subTest(line=line):
                self.file.write_text('v 0 0 0\nv 1 0 0\n'+line+'\n')
                with self.assertRaises(ValueError):obj_segments(self.file,warnings=set())

    def test_helical_arc_uses_extruded_chords(self):
        self.file.write_text("G90\nM83\nG1 X10 Y0 Z0.2\nG3 X0 Y10 Z1.2 I-10 J0 E2\n")
        seg,w=gcode_segments(self.file,arc_resolution=1.0)
        self.assertGreater(len(seg),10)
        self.assertEqual(seg[0][0],(10.0,0.0,0.2))
        self.assertEqual(seg[-1][1],(0.0,10.0,1.2))
        self.assertEqual(w,[])
    def test_klipper_vertical_plane_helical_arcs(self):
        # Klipper uses (X,Z) with Y helical for G18, (Y,Z) with X helical for G19.
        cases=[('G18','G1 X10 Y5 Z0','G3 X0 Y7 Z10 I-10 K0 E2',
                 (10,5,0),(0,7,10),(2**.5*5,6,2**.5*5)),
               ('G19','G1 X5 Y10 Z0','G3 X7 Y0 Z10 J-10 K0 E2',
                 (5,10,0),(7,0,10),(6,2**.5*5,2**.5*5))]
        for plane,begin,arc,start,end,mid in cases:
            with self.subTest(plane=plane):
                self.file.write_text('G90\nM83\n'+plane+'\n'+begin+'\n'+arc+'\n')
                segments,w=gcode_segments(self.file,arc_resolution=.5)
                self.assertEqual([],w);self.assertGreater(len(segments),20)
                self.assertEqual(start,segments[0][0]);self.assertEqual(end,segments[-1][1])
                nearest=min((point for segment in segments for point in segment),
                            key=lambda p:sum((p[i]-mid[i])**2 for i in range(3)))
                for actual,expected in zip(nearest,mid):self.assertAlmostEqual(expected,actual,delta=.3)
                self.assertTrue(render_png(segments,64).startswith(PNG))

    def test_klipper_full_circle_and_radius_mismatch(self):
        self.file.write_text('G90\nM83\nG18\nG1 X10 Y0 Z0\nG3 X10 Z0 I-10 K0 E1\n')
        seg,w=gcode_segments(self.file,arc_resolution=.5);self.assertEqual([],w)
        self.assertGreater(len(seg),100);self.assertEqual(seg[0][0],seg[-1][1])
        self.assertLess(min(point[0] for pair in seg for point in pair),-9.9)
        # Klipper follows start radius until the last move, not an invented
        # interpolated radius, even when target radius differs.
        self.file.write_text('G90\nM83\nG17\nG1 X10 Y0 Z1\nG3 X0 Y11 I-10 J0 E1\n')
        seg,w=gcode_segments(self.file,arc_resolution=.5);self.assertEqual([],w)
        self.assertAlmostEqual(10.,max(point[1] for pair in seg[:-1] for point in pair),delta=.03)
        self.assertEqual((0,11,1),seg[-1][1])

    def test_klipper_rejects_radius_form_and_relative_arc(self):
        for arc in ('G2 X10 Y10 R10 E1','G91\nG2 X10 Y10 I0 J10 E1'):
            with self.subTest(arc=arc):
                self.file.write_text('G90\nM83\nG1 X0 Y0 Z1\n'+arc+'\n')
                seg,w=gcode_segments(self.file);self.assertEqual([],seg);self.assertTrue(w)

    def test_helical_arc_retract_debt_only_shows_deposited_part(self):
        self.file.write_text('G90\nM83\nG18\nG1 X10 Y0 Z0\nG1 E-1\nG3 X0 Y2 Z10 I-10 K0 E2\n')
        seg,w=gcode_segments(self.file,arc_resolution=.5);self.assertEqual([],w);self.assertTrue(seg)
        self.assertAlmostEqual(2**.5*5,seg[0][0][0],delta=.15)
        self.assertAlmostEqual(1,seg[0][0][1],delta=.05)
        self.assertAlmostEqual(2**.5*5,seg[0][0][2],delta=.15)
        self.assertEqual((0,2,10),seg[-1][1])

    def test_real_pen_plot_uses_draw_height_and_keeps_taps(self):
        import r2_postproc as pp
        from r2_path_preview import plot_pen_height,pen_segments
        pp._plot_write(str(self.file),[[(10,10),(20,20)],[(30,30)]],['; pen'],values={})
        z=plot_pen_height(self.file);self.assertEqual(0,z)
        segments,warnings=pen_segments(self.file,z)
        self.assertIn(((10.,10.,0.),(20.,20.,0.)),segments)
        self.assertIn(((30.,30.,0.),(30.,30.,0.)),segments)
        self.assertFalse(any(a[:2]==(20.,20.) and b[:2]==(30.,30.) for a,b in segments))
        self.assertTrue(warnings)
    def test_filament_and_foreign_plot_never_use_pen_mode(self):
        import r2_postproc as pp
        from r2_path_preview import plot_pen_height
        pp._plot_write(str(self.file),[[(1,1),(2,2)]],['; filament'],values={},extrude=True)
        self.assertIsNone(plot_pen_height(self.file))
        self.file.write_text('; mode: PEN | draw Z 0.00 | travel capped 80mm/s\n_PLOT_START EXTRUDE=0\n')
        self.assertIsNone(plot_pen_height(self.file))

    def test_filament_calibration_shows_deposited_dots_not_travel(self):
        import r2_postproc as pp
        from r2_path_preview import plot_filament_height
        out, _ = pp.make_plot_cal(out_dir=self.temp.name, values={'plot_extrude':1}, preview=False)
        z=plot_filament_height(out); self.assertEqual(.2,z)
        seg,w=gcode_segments(out,plot_filament_z=z)
        dots=[a for a,b in seg if a==b]
        self.assertEqual(63,len(dots)); self.assertEqual(63,len(set(dots)))
        ordinary,_=gcode_segments(out)
        self.assertFalse(any(a==b for a,b in ordinary))
        self.assertGreater(len(seg),len(ordinary))

    def test_filament_no_false_dot_for_retract_recovery(self):
        self.file.write_text('G90\nM83\nG1 X3 Y4 Z0.2\nG1 E-1\nG1 Z0.2\nG1 E1\n')
        seg,_=gcode_segments(self.file,plot_filament_z=.2)
        self.assertEqual([],seg)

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
