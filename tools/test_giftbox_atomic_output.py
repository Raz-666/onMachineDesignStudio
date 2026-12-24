"""Direct gift box results are staged and collision safe."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import r2_postproc as pp
import r2_output_names as names


class GiftboxAtomicOutput(unittest.TestCase):
    def test_repeat_descriptive_name_and_marker_history(self):
        with tempfile.TemporaryDirectory() as d:
            first,info=pp.make_giftbox(out_dir=d);path=Path(first);raw=path.read_bytes()
            self.assertEqual('Box30x30x30-Giftbox.gcode',path.name);self.assertEqual(path.name,info['file'])
            second,_=pp.make_giftbox(out_dir=d);self.assertEqual('Box30x30x30-GiftboxB.gcode',Path(second).name)
            self.assertEqual(raw,path.read_bytes());self.assertTrue(pp._is_new_gen_path('Giftbox/'+path.name))
            self.assertEqual(['T15','Giftbox'],names.split_stem(names.insert_marker(path.name,'T15'))[1])
            self.assertFalse(list(Path(d).glob('.r2generator-build-*')))

    def test_failures_and_cancellation_leave_no_partial(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def fail(path,**kwargs):
                Path(path+'.nsx').write_text('partial');raise OSError('normalization failed')
            with patch.object(pp,'_gen_normalize_speeds',side_effect=fail):
                with self.assertRaisesRegex(OSError,'normalization failed'):pp.make_giftbox(out_dir=d)
            self.assertEqual([],list(root.iterdir()))
            with patch('r2_output_group.os.link',side_effect=OSError('publish failed')):
                with self.assertRaisesRegex(OSError,'publish failed'):pp.make_giftbox(out_dir=d)
            self.assertEqual([],list(root.iterdir()))
            def stop():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_giftbox(out_dir=d,tick=stop)
            self.assertEqual([],list(root.iterdir()))

    def test_parallel_with_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);alias=root/'Box30x30x30-Giftbox.gcode';alias.symlink_to('missing')
            with ThreadPoolExecutor(max_workers=2) as pool:paths=list(pool.map(lambda _:pp.make_giftbox(out_dir=d)[0],range(2)))
            self.assertEqual({'Box30x30x30-GiftboxB.gcode','Box30x30x30-GiftboxBB.gcode'},{Path(p).name for p in paths})
            self.assertTrue(alias.is_symlink());self.assertFalse(list(root.glob('.r2generator-build-*')))

if __name__=='__main__':unittest.main()
