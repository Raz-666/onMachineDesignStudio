"""Identified preview images stay out of print input paths, not user uploads."""
import tempfile
import unittest
from pathlib import Path
from r2_path_preview import render_png
from r2_preview_data import is_preview
import r2_postproc as post
import r2_queue_intake as intake
import r2_root_links as links
from test_sd_file_guard import Guard, Command, CmdError

class Protection(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);(self.root/'Shapes').mkdir()
        self.folder=self.root/'Shapes';self.preview=self.folder/'vase.gcode.png.gcode'
        self.preview.write_bytes(render_png([((0,0,0),(1,2,3))],64))
        self.original=self.folder/'vase.gcode';self.original.write_text('G1 X1\n')
        self.foreign=self.folder/'upload.gcode.png.gcode';self.foreign.write_text('G1 X5\n')
    def test_only_marked_image_is_hidden_and_not_processed(self):
        self.assertTrue(is_preview(self.preview));self.assertFalse(is_preview(self.foreign))
        self.assertTrue(post._is_data_file(str(self.preview)));self.assertFalse(post._is_data_file(str(self.foreign)))
        rows,*_=intake.output_browser_page(str(self.root),'Shapes')
        self.assertNotIn(['F',self.preview.name],rows);self.assertIn(['F',self.foreign.name],rows)
        with self.assertRaises(ValueError):intake._revision(str(self.root),'Shapes/'+self.preview.name)
        self.assertIsNotNone(intake._revision(str(self.root),'Shapes/'+self.foreign.name))
        links.sync_root_links(self.root)
        self.assertFalse((self.root/self.preview.name).exists());self.assertTrue((self.root/self.foreign.name).is_symlink())
        self.assertEqual('foreign',post._meta_finalize(str(self.preview),force=True))
    def test_ordinary_unmarked_png_is_not_adopted(self):
        raw=self.preview.read_bytes();self.foreign.write_bytes(raw[:33]+raw[33+len(__import__('r2_preview_data').png_marker()):])
        self.assertFalse(is_preview(self.foreign))
    def test_klipper_guard_filters_only_owned_preview_and_refuses_start(self):
        case=Guard('test_clean_list_is_unchanged');case.setUp()
        try:
            target=case.root/'Shapes'/'vase.gcode.png.gcode';target.write_bytes(self.preview.read_bytes())
            foreign=case.root/'Shapes'/'upload.gcode.png.gcode';foreign.write_text('G1 X3\n')
            rows=case.sd.get_file_list(True);names=[x[0] for x in rows]
            self.assertNotIn('Shapes/'+target.name,names);self.assertIn('Shapes/'+foreign.name,names)
            with self.assertRaises(CmdError):case.sd.cmd_SDCARD_PRINT_FILE(Command('Shapes/'+target.name))
            self.assertEqual(case.resume,[])
        finally:case.doCleanups()

class PairedPublication(unittest.TestCase):
    def test_durable_collision_and_recovery_keep_sidecar_with_owner(self):
        from r2_durable_output import publish, recover
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'out').mkdir()
            src=root/'private.gcode';src.write_text('G1 X1\n')
            image=root/'image.png.gcode';image.write_bytes(render_png([((0,0,0),(1,2,3))],64))
            for name in ('part.gcode','partB.gcode.png.gcode'):(root/'out'/name).write_text('user file')
            outputs=publish(str(root),'a'*32,[(str(src),str(root/'out/part.gcode')),(str(image),str(root/'out/part.gcode.png.gcode'))])
            self.assertEqual(['partBB.gcode','partBB.gcode.png.gcode'],[Path(x).name for x in outputs])
            self.assertEqual(outputs,recover(str(root),'a'*32))
            self.assertEqual('user file',(root/'out/part.gcode').read_text())
            self.assertTrue(is_preview(outputs[1]))
    def test_obj_collision_keeps_obj_and_sidecar_names(self):
        from r2_durable_output import publish
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'out').mkdir()
            src=root/'part';src.write_text('v 0 0 0\n')
            image=root/'image.png.gcode';image.write_bytes(render_png([((0,0,0),(1,2,3))],64))
            (root/'out/p.obj.gcode.png.gcode').write_text('foreign')
            out=publish(str(root),'b'*32,[(str(src),str(root/'out/p.obj.gcode')),(str(image),str(root/'out/p.obj.gcode.png.gcode'))])
            self.assertEqual(['pB.obj.gcode','pB.obj.gcode.png.gcode'],[Path(x).name for x in out])

    def test_obj_history_collision_keeps_newest_marker_and_preview(self):
        from r2_durable_output import publish
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'out').mkdir()
            src=root/'part';src.write_text('v 0 0 0\n')
            image=root/'image.png.gcode';image.write_bytes(render_png([((0,0,0),(1,2,3))],64))
            (root/'out/part-Obj-S110.obj.gcode.png.gcode').write_text('foreign')
            out=publish(str(root),'d'*32,[(str(src),str(root/'out/part-Obj-S110.obj.gcode')),
                                         (str(image),str(root/'out/part-Obj-S110.obj.gcode.png.gcode'))])
            self.assertEqual(['part-ObjB-S110.obj.gcode','part-ObjB-S110.obj.gcode.png.gcode'],
                             [Path(x).name for x in out])
            self.assertEqual('foreign',(root/'out/part-Obj-S110.obj.gcode.png.gcode').read_text())

    def test_interrupted_publication_recovers_both_files(self):
        import os
        from unittest.mock import patch
        from r2_durable_output import publish, recover
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'out').mkdir();src=root/'private';src.write_text('G1 X1\n')
            image=root/'image.png.gcode';image.write_bytes(render_png([((0,0,0),(1,2,3))],64))
            real=os.link; calls=[]
            def interrupted(*args,**kwargs):
                calls.append(args)
                if len(calls)==2:raise OSError('simulated interruption')
                return real(*args,**kwargs)
            with patch('r2_durable_output.os.link',side_effect=interrupted):
                with self.assertRaises(OSError):
                    publish(str(root),'c'*32,[(str(src),str(root/'out/part.gcode')),(str(image),str(root/'out/part.gcode.png.gcode'))])
            outputs=recover(str(root),'c'*32)
            self.assertEqual(['part.gcode','part.gcode.png.gcode'],[Path(x).name for x in outputs])
            self.assertTrue(is_preview(outputs[1]));self.assertEqual(outputs,recover(str(root),'c'*32))
