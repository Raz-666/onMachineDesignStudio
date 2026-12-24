"""Direct image generators publish complete files without clobbering originals."""
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
import r2_postproc as pp

class ImageAtomicOutput(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.src=self.root/'Meine_Foto.png'
        image=Image.new('RGB',(12,12),'white')
        ImageDraw.Draw(image).rectangle((3,3,8,8),fill='black')
        image.save(self.src);self.original=self.src.read_bytes()

    def litho(self,**kwargs):
        return pp.make_lithophane(str(self.src),height_mm=30,layer_h=.2,
                                  brim_loops=1,stands=0,out_dir=str(self.root),**kwargs)
    def color(self):
        return pp.make_colorpic(str(self.src),width_mm=30,layer_h=.2,bands=2,
                                band_h=.4,brim_loops=1,swap=False,out_dir=str(self.root))

    def test_standing_flat_stamp_handle_and_color_names_and_repeat(self):
        cases=[('Litho',lambda:self.litho()),
               ('Stamp',lambda:self.litho(orient='FLAT',stamp=1,stamp_base=2)),
               ('Handle',lambda:self.litho(orient='FLAT',handle=3)),
               ('ColorPic',self.color)]
        for marker,call in cases:
            with self.subTest(marker=marker):
                first,info=call();old=Path(first).read_bytes()
                self.assertEqual('Meine-Foto-'+marker+'.gcode',Path(first).name)
                self.assertEqual(Path(first).name,info['file'])
                second,info2=call()
                self.assertEqual('Meine-Foto-'+marker+'B.gcode',Path(second).name)
                self.assertEqual(old,Path(first).read_bytes());self.assertEqual(Path(second).name,info2['file'])
        # A flat litho is the same semantic tool as a standing litho, and
        # shares its collision series rather than overwriting either file.
        flat,info=self.litho(orient='FLAT')
        self.assertEqual('Meine-Foto-LithoBB.gcode',Path(flat).name)
        self.assertEqual(self.original,self.src.read_bytes())
        self.assertFalse(list(self.root.glob('.r2image-build-*')))

    def test_stamp_and_handle_coherent_collision_and_info(self):
        (self.root/'Meine-Foto-Handle.gcode').write_bytes(b'old handle')
        out,info=self.litho(orient='FLAT',stamp=1,handle=2,stamp_base=2)
        self.assertEqual('Meine-Foto-StampB.gcode',Path(out).name)
        self.assertEqual('Meine-Foto-HandleB.gcode',info['handle_file'])
        self.assertTrue((self.root/info['handle_file']).is_file())
        self.assertEqual(b'old handle',(self.root/'Meine-Foto-Handle.gcode').read_bytes())
        self.assertTrue(any(info['handle_file'] in note for note in info['notes']))
        self.assertFalse((self.root/'Meine-Foto-Stamp.gcode').exists())

    def test_handled_second_link_failure_rolls_back_first_and_stage(self):
        actual=os.link
        def failing(source,target,*args,**kw):
            if str(target).endswith('-Handle.gcode'):raise OSError('injected link error')
            return actual(source,target,*args,**kw)
        with patch('r2_output_group.os.link',side_effect=failing):
            with self.assertRaisesRegex(OSError,'injected'):
                self.litho(orient='FLAT',stamp=1,handle=2,stamp_base=2)
        self.assertEqual([self.src.name],sorted(p.name for p in self.root.iterdir()))
        self.assertEqual(self.original,self.src.read_bytes())

    def test_changed_source_is_not_published(self):
        real=pp._gen_normalize_speeds
        def changed(path,*args,**kwargs):
            result=real(path,*args,**kwargs)
            self.src.write_bytes(self.original+b'changed')
            return result
        with patch.object(pp,'_gen_normalize_speeds',side_effect=changed):
            with self.assertRaisesRegex(ValueError,'image changed'):
                self.color()
        self.assertEqual([self.src.name],sorted(p.name for p in self.root.iterdir()))

    def test_dangling_symlink_is_never_overwritten(self):
        alias=self.root/'Meine-Foto-ColorPic.gcode';alias.symlink_to('not-present')
        out,_=self.color()
        self.assertTrue(alias.is_symlink())
        self.assertEqual('Meine-Foto-ColorPicB.gcode',Path(out).name)
        self.assertFalse((self.root/'not-present').exists())

if __name__=='__main__':unittest.main()
