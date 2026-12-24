"""Direct frame output staging, multi-plate publication and naming."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
import r2_output_names as names


class FrameAtomicOutput(unittest.TestCase):
    def test_single_collision_preset_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=dict(width=50,height=60,depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            first,info=pp.make_frame(**args);first=Path(first);raw=first.read_bytes()
            self.assertEqual('Rect50x60-Frame.gcode',first.name)
            self.assertEqual([str(first)],info['all_files']);self.assertEqual([first.name],info['plates'])
            self.assertTrue(pp._is_new_gen_path('Frames/'+first.name))
            self.assertEqual(['T15','Frame'],names.split_stem(names.insert_marker(first.name,'T15'))[1])
            second,_=pp.make_frame(**args);self.assertEqual('Rect50x60-FrameB.gcode',Path(second).name)
            self.assertEqual(raw,first.read_bytes())
            preset,info=pp.make_frame(preset='MINI',depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            self.assertIn('FramePMINI',Path(preset).name)
            self.assertTrue(pp._is_new_gen_path('Frames/'+Path(preset).name))
            self.assertFalse(list(root.glob('.r2frame-build-*')))

    def test_two_plate_coherent_collision_and_visible_hint(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=dict(width=180,height=180,depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            (root/'Rect180x180-Frame2.gcode').write_bytes(b'old')
            out,info=pp.make_frame(**args)
            self.assertTrue(info['multi']);self.assertEqual(['Rect180x180-Frame1B.gcode','Rect180x180-Frame2B.gcode'],info['plates'])
            self.assertEqual(info['plates'],[Path(p).name for p in info['all_files']]);self.assertEqual(Path(out).name,info['file'])
            self.assertEqual(b'old',(root/'Rect180x180-Frame2.gcode').read_bytes())
            self.assertFalse((root/'Rect180x180-Frame1.gcode').exists())
            first=Path(out).read_text();self.assertIn('select the other frame plate',first)
            self.assertNotIn('next file: V',first)
            self.assertFalse(list(root.glob('.r2frame-build-*')))

    def test_second_link_failure_and_cancel_roll_back(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=dict(width=180,height=180,depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            actual=os.link
            def fail(src,dst,*a,**kw):
                if str(dst).endswith('Frame2.gcode'):raise OSError('link failed')
                return actual(src,dst,*a,**kw)
            with patch('r2_output_group.os.link',side_effect=fail):
                with self.assertRaisesRegex(OSError,'link failed'):pp.make_frame(**args)
            self.assertEqual([],list(root.iterdir()))
            def cancel():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_frame(**args,tick=cancel)
            self.assertEqual([],list(root.iterdir()))

    def test_failure_during_second_plate_normalization_keeps_no_partial_set(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=dict(width=180,height=180,depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            normalize=pp._gen_normalize_speeds;calls=[]
            def fail_late(path):
                calls.append(path)
                if len(calls)==2:
                    Path(path+'.nsx').write_text('partial')
                    raise OSError('normalization failed')
                return normalize(path)
            with patch.object(pp,'_gen_normalize_speeds',side_effect=fail_late):
                with self.assertRaisesRegex(OSError,'normalization failed'):pp.make_frame(**args)
            self.assertEqual(2,len(calls));self.assertEqual([],list(root.iterdir()))

    def test_individual_plates_and_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=dict(width=180,height=180,depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            _,plan=pp.make_frame(**args,plan_only=True);self.assertEqual(2,plan['plate_count'])
            self.assertEqual([],list(root.iterdir()))
            (root/'Rect180x180-Frame2.gcode').symlink_to('missing')
            out,info=pp.make_frame(**args,plate_index=1)
            self.assertEqual('Rect180x180-Frame2B.gcode',Path(out).name)
            self.assertTrue((root/'Rect180x180-Frame2.gcode').is_symlink())
            self.assertEqual([str(Path(out))],info['all_files'])
            self.assertFalse(list(root.glob('.r2frame-build-*')))

    def test_parallel_single_plate_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            args=dict(width=35,height=40,depth=4,frame_w=6,ironing=False,layer_h=.3,out_dir=d)
            with ThreadPoolExecutor(max_workers=2) as pool:
                paths=list(pool.map(lambda _:pp.make_frame(**args)[0],range(2)))
            self.assertEqual({'Rect35x40-Frame.gcode','Rect35x40-FrameB.gcode'}, {Path(x).name for x in paths})
            self.assertFalse(list(Path(d).glob('.r2frame-build-*')))

if __name__=='__main__':unittest.main()
