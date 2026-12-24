"""Direct labels and stamp sets publish completely without clobbering."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
import r2_output_names as names


class LabelAtomicOutput(unittest.TestCase):
    def test_single_and_split_sets_and_marker_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            path,info=pp.make_labels(['Hallo Welt'],color2=False,brim=False,out_dir=d)
            self.assertEqual('HalloWelt-Labels.gcode',Path(path).name)
            old=Path(path).read_bytes()
            again,info2=pp.make_labels(['Hallo Welt'],color2=False,brim=False,out_dir=d)
            self.assertEqual('HalloWelt-LabelsB.gcode',Path(again).name)
            self.assertEqual(old,Path(path).read_bytes())
            self.assertEqual(['T15','Labels'],names.split_stem(names.insert_marker(Path(path).name,'T15'))[1])
            first,info=pp.make_labels(['A','B','C','D','E'],w=100,h=100,color2=False,brim=False,out_dir=d)
            self.assertGreater(info['parts'],1)
            for i,n in enumerate(info['files'],1):
                self.assertEqual('A-Labels%d.gcode'%i,n)
                self.assertTrue((root/n).is_file())
                self.assertTrue(pp._is_new_gen_path('Labels/'+n))
            self.assertEqual(Path(first).name,info['files'][0])
            repeated,again_info=pp.make_labels(['A','B','C','D','E'],w=100,h=100,color2=False,brim=False,out_dir=d)
            self.assertEqual(['A-Labels%dB.gcode'%i for i in range(1,info['parts']+1)],again_info['files'])
            self.assertEqual(Path(repeated).name,again_info['files'][0])
            self.assertFalse(list(root.glob('.r2labels-build-*')))

    def test_stamp_handle_and_shared_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Stamp-Handle.gcode').write_bytes(b'previous')
            path,info=pp.make_labels(['Stamp'],stamp=1,handle=2,color2=False,brim=False,out_dir=d)
            self.assertEqual('Stamp-StampB.gcode',Path(path).name)
            self.assertEqual('Stamp-HandleB.gcode',info['handle_file'])
            self.assertTrue((root/info['handle_file']).is_file())
            self.assertEqual(b'previous',(root/'Stamp-Handle.gcode').read_bytes())
            path,info=pp.make_labels(['Stamp'],stamp=1,handle=3,out_dir=d)
            self.assertEqual('Stamp-HandleBB.gcode',Path(path).name)
            self.assertEqual('stamp-handle',info['kind'])

    def test_group_error_and_cancel_never_leave_partial_result(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);link=os.link
            def fail(src,dst,*a,**kw):
                if str(dst).endswith('-Handle.gcode'):raise OSError('injected')
                return link(src,dst,*a,**kw)
            with patch('r2_output_group.os.link',side_effect=fail):
                with self.assertRaisesRegex(OSError,'injected'):
                    pp.make_labels(['Stamp'],stamp=1,handle=2,color2=False,brim=False,out_dir=d)
            self.assertEqual([],list(root.iterdir()))
            def stop():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_labels(['A'],tick=stop,out_dir=d)
            self.assertEqual([],list(root.iterdir()))

    def test_punctuation_only_text_has_usable_name(self):
        with tempfile.TemporaryDirectory() as d:
            path,info=pp.make_labels(['---'],color2=False,brim=False,out_dir=d)
            self.assertEqual('Labels-Labels.gcode',Path(path).name)
            self.assertTrue(pp._is_new_gen_path('Labels/'+info['file']))

    def test_parallel_and_symlink_collision(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'A-Labels.gcode').symlink_to('missing')
            with ThreadPoolExecutor(max_workers=3) as pool:
                paths=list(pool.map(lambda _: pp.make_labels(['A'],color2=False,brim=False,out_dir=d)[0],range(3)))
            self.assertEqual({'A-LabelsB.gcode','A-LabelsBB.gcode','A-LabelsBBB.gcode'}, {Path(x).name for x in paths})
            self.assertTrue((root/'A-Labels.gcode').is_symlink())
            self.assertFalse(list(root.glob('.r2labels-build-*')))

if __name__=='__main__':unittest.main()
