"""Stencil and collage direct outputs are revision-bound coherent plate sets."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw

import r2_postproc as pp
import r2_output_names as names


def image(root):
    src=root/'Mein_Bild.png';im=Image.new('L',(64,64),255)
    draw=ImageDraw.Draw(im);draw.rectangle((6,6,40,54),fill=130);draw.ellipse((26,20,56,50),fill=0)
    im.save(src);return src


class StencilAtomicOutput(unittest.TestCase):
    def test_multi_plate_collision_is_coherent_for_spray_and_collage(self):
        for mode,marker,folder in (('SPRAY','Stencil','Stencil'),('COLLAGE','Collage','Collage')):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as d:
                root=Path(d);src=image(root);dest=root/folder;dest.mkdir()
                existing=dest/('Mein-Bild-%s2.gcode'%marker);existing.write_bytes(b'old')
                out,info=pp.make_stencil(str(src),mode=mode,steps=2,size_mm=40,thick=.4,out_dir=str(dest))
                self.assertEqual(['Mein-Bild-%s1B.gcode'%marker,'Mein-Bild-%s2B.gcode'%marker],info['files'])
                self.assertEqual(info['files'][0],Path(out).name);self.assertEqual(b'old',existing.read_bytes())
                self.assertFalse((dest/('Mein-Bild-%s1.gcode'%marker)).exists())
                for n in info['files']:self.assertTrue(pp._is_new_gen_path(folder+'/'+n))
                derived=names.insert_marker(info['files'][0],'T15')
                self.assertEqual(['T15',marker+'1B'],names.split_stem(derived)[1])
                self.assertFalse(list(dest.glob('.r2stencil-*')))

    def test_single_selected_plate_and_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=image(root);dest=root/'Stencil';dest.mkdir()
            alias=dest/'Mein-Bild-Stencil2.gcode';alias.symlink_to('missing')
            out,info=pp.make_stencil(str(src),steps=2,size_mm=40,thick=.4,out_dir=str(dest),plate_index=1)
            self.assertEqual('Mein-Bild-Stencil2B.gcode',Path(out).name)
            self.assertEqual([Path(out).name],info['files']);self.assertTrue(alias.is_symlink())

    def test_second_link_failure_rolls_back(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=image(root);dest=root/'Stencil';dest.mkdir();real=os.link
            def fail(a,b,*args,**kwargs):
                if Path(b).parent==dest and str(b).endswith('-Stencil2.gcode'):raise OSError('injected link error')
                return real(a,b,*args,**kwargs)
            with patch('r2_output_group.os.link',side_effect=fail):
                with self.assertRaisesRegex(OSError,'injected link'):
                    pp.make_stencil(str(src),steps=2,size_mm=40,thick=.4,out_dir=str(dest))
            self.assertEqual([],list(dest.iterdir()))

    def test_changed_source_after_build_is_not_published(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=image(root);dest=root/'Stencil';dest.mkdir();old=src.read_bytes()
            real=pp._finalize_before_ready
            def mutate(paths,*args,**kwargs):
                result=real(paths,*args,**kwargs);src.write_bytes(old+b'changed');return result
            with patch.object(pp,'_finalize_before_ready',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'image changed'):
                    pp.make_stencil(str(src),steps=2,size_mm=40,thick=.4,out_dir=str(dest))
            self.assertEqual([],list(dest.iterdir()))

    def test_plan_rejects_changed_source_and_has_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=image(root);old=src.read_bytes();real=pp._img_luma
            def mutate(*args,**kwargs):
                result=real(*args,**kwargs);src.write_bytes(old+b'changed');return result
            with patch.object(pp,'_img_luma',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'image changed during planning'):
                    pp.make_stencil(str(src),steps=2,size_mm=40,plan_only=True,out_dir=str(root))
            self.assertEqual([src.name],[p.name for p in root.iterdir()])

    def test_parallel_single_plates_and_cancel(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=image(root);dest=root/'Stencil';dest.mkdir()
            def go(_):return pp.make_stencil(str(src),steps=1,size_mm=40,thick=.4,out_dir=str(dest))[0]
            with ThreadPoolExecutor(max_workers=2) as pool:outs=list(pool.map(go,range(2)))
            self.assertEqual({'Mein-Bild-Stencil.gcode','Mein-Bild-StencilB.gcode'},{Path(x).name for x in outs})
            before={x.name for x in dest.iterdir()}
            with patch.object(pp,'_job_tick',side_effect=pp._JobCancelled('SKIP')):
                with self.assertRaises(pp._JobCancelled):go(0)
            self.assertEqual(before,{x.name for x in dest.iterdir()})

if __name__=='__main__':unittest.main()
