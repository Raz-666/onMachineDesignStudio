"""Source-free generators use canonical collision-safe direct publication."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_output_names as names
import r2_postproc as pp

CASES=[('shape',pp.make_shape,dict(height=3,walls=1,base=3),'Shape','Shapes'),
       ('seal',pp.make_seal,dict(od=40,id_=20,height=1.2),'Seal','Gaskets'),
       ('ties',pp.make_cable_ties,dict(count=1,length=60,width=5,layers=3),'Ties','CableTies'),
       ('angles',pp.make_angles,dict(count=1,leg_a=30,leg_b=30,width=15,layers=4),'Angle','Angles')]

class StandaloneNames(unittest.TestCase):
    def test_direct_generators_are_selectable_and_collision_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for label,maker,kwargs,tag,folder in CASES:
                with self.subTest(label=label):
                    dest=root/folder;dest.mkdir()
                    out,info=maker(out_dir=str(dest),**kwargs)
                    path=Path(out);raw=path.read_bytes()
                    self.assertEqual(path.name,info['file'])
                    self.assertEqual(tag,names.split_stem(path.name)[1][0])
                    self.assertNotIn('_',path.name)
                    self.assertTrue(pp._is_new_gen_path(folder+'/'+path.name))
                    out2,info2=maker(out_dir=str(dest),**kwargs)
                    self.assertEqual(tag+'B',names.split_stem(Path(out2).name)[1][0])
                    self.assertEqual(raw,path.read_bytes())
                    self.assertEqual(Path(out2).name,info2['file'])
                    self.assertFalse(list(dest.glob('.r2pending-*')))

    def test_concurrent_writers_keep_original_and_publish_unique_names(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/'Cylinder40x40x3Vase-Shape.gcode';source.write_bytes(b'existing')
            with ThreadPoolExecutor(max_workers=3) as pool:
                paths=list(pool.map(lambda _:pp.make_shape(height=3,walls=1,base=3,out_dir=d)[0], range(3)))
            self.assertEqual(3,len(set(paths)));self.assertEqual(b'existing',source.read_bytes())
            self.assertEqual({'ShapeB','ShapeBB','ShapeBBB'}, {names.split_stem(Path(p).name)[1][0] for p in paths})
            self.assertFalse(list(root.glob('.r2pending-*')))

    def test_normalization_and_publication_failures_leave_no_partial_file(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def broken(path):
                Path(path+'.nsx').write_text('partial')
                raise OSError('injected normalization failure')
            with patch.object(pp,'_gen_normalize_speeds',side_effect=broken):
                with self.assertRaises(OSError):pp.make_shape(height=3,walls=1,base=3,out_dir=d)
            self.assertEqual([],list(root.iterdir()))
            with patch('r2_output_names.os.link',side_effect=OSError('injected link failure')):
                with self.assertRaises(OSError):pp.make_shape(height=3,walls=1,base=3,out_dir=d)
            self.assertEqual([],list(root.iterdir()))

    def test_stringart_direct_publication_and_collision(self):
        with tempfile.TemporaryDirectory() as d:
            from PIL import Image
            root=Path(d);img=root/'Mein_Bild.png'
            Image.new('RGB',(8,8),(100,100,100)).save(img)
            args=dict(out_dir=d,diameter=70,anchors=24,lines=50,arc=0)
            for source,pattern,stem in ((None,'SPIRAL','Spiral'),(str(img),'PHOTO','Mein-Bild')):
                with self.subTest(pattern=pattern):
                    path,info=pp.make_string_art(src=source,pattern=pattern,**args)
                    self.assertEqual(stem+'-StringArt.gcode',Path(path).name)
                    original=Path(path).read_bytes()
                    second,_=pp.make_string_art(src=source,pattern=pattern,**args)
                    self.assertEqual(stem+'-StringArtB.gcode',Path(second).name)
                    self.assertEqual(original,Path(path).read_bytes())
                    self.assertEqual(Path(path).name,info['file'])
            self.assertFalse(list(root.glob('.r2pending-*')))

    def test_modifier_inserts_new_marker_before_original_generator_marker(self):
        with tempfile.TemporaryDirectory() as d:
            source,_=pp.make_shape(height=3,walls=1,base=3,out_dir=d)
            result,_=pp.apply_twist(source,deg=15,out_dir=d)
            self.assertEqual(['T15','Shape'],names.split_stem(Path(result).name)[1])
            self.assertTrue(Path(source).is_file());self.assertTrue(Path(result).is_file())

if __name__=='__main__':unittest.main()
