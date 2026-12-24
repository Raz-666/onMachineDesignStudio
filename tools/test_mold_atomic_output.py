"""Direct mold/blank publication: private intermediates, no clobber."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
import r2_output_names as names
from r270_mold_check import write_shape


class MoldAtomicOutput(unittest.TestCase):
    def source(self, root):
        return Path(write_shape(str(root),'Model-S110-Shape.gcode',lambda z:10,n_lay=20))

    def test_blank_creates_own_private_body_and_no_visible_intermediate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);args=dict(dia=30,thick=6,pocket_t=0,part='TOP',out_dir=d)
            _,plan=pp.make_mold_blank(**args,plan_only=True)
            self.assertEqual(1,plan['plate_count']);self.assertEqual([],list(root.iterdir()))
            path,info=pp.make_mold_blank(**args)
            self.assertEqual('Medallion-Mold.gcode',Path(path).name)
            self.assertEqual('MEDALLION',info['blank']['shape']);self.assertIsNone(info['blank']['file'])
            self.assertEqual('parametric blank',info['source']);self.assertEqual([Path(path)],list(root.iterdir()))
            raw=Path(path).read_bytes();again,_=pp.make_mold_blank(**args)
            self.assertEqual('Medallion-MoldB.gcode',Path(again).name);self.assertEqual(raw,Path(path).read_bytes())
            self.assertTrue(pp._is_new_gen_path('Molds/'+Path(path).name))

    def test_blank_two_plates_share_collision_generation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);prior=root/'Medallion-Mold2.gcode';prior.write_bytes(b'old')
            args=dict(dia=30,thick=6,pocket_t=0,part='BOTH',plane='OFF',out_dir=d)
            _,plan=pp.make_mold_blank(**args,plan_only=True);self.assertEqual(2,plan['plate_count'])
            first,info=pp.make_mold_blank(**args)
            self.assertEqual(['Medallion-Mold1B.gcode','Medallion-Mold2B.gcode'],info['files'])
            self.assertEqual(info['files'][0],Path(first).name);self.assertEqual(b'old',prior.read_bytes())
            self.assertEqual(set(info['files']+[prior.name]),{p.name for p in root.iterdir()})

    def test_source_mold_coherent_collision_and_marker_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=self.source(root);old=src.read_bytes()
            prior=root/'Model-Mold2-S110-Shape.gcode';prior.write_bytes(b'old')
            args=dict(part='BOTH',plane='MID',layout='FLAT',out_dir=d)
            _,plan=pp.make_mold(str(src),plan_only=True,**args);self.assertEqual(2,plan['plate_count'])
            self.assertEqual({src.name,prior.name},{p.name for p in root.iterdir()})
            out,info=pp.make_mold(str(src),**args)
            self.assertEqual(['Model-Mold1B-S110-Shape.gcode','Model-Mold2B-S110-Shape.gcode'],info['files'])
            self.assertEqual(info['files'][0],Path(out).name);self.assertEqual(old,src.read_bytes())
            self.assertEqual(b'old',prior.read_bytes())
            self.assertEqual(['T15','Mold1B','S110','Shape'],names.split_stem(names.insert_marker(Path(out).name,'T15'))[1])
            self.assertFalse(list(root.glob('.r2mold-build-*')))

    def test_independent_selected_plate_and_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=self.source(root);args=dict(part='BOTH',plane='MID',layout='FLAT',out_dir=d)
            alias=root/'Model-Mold2-S110-Shape.gcode';alias.symlink_to('missing')
            path,info=pp.make_mold(str(src),plate_index=1,**args)
            self.assertEqual('Model-Mold2B-S110-Shape.gcode',Path(path).name)
            self.assertEqual([Path(path).name],info['files']);self.assertTrue(alias.is_symlink())
            self.assertFalse(list(root.glob('.r2mold-build-*')))

    def test_handled_second_link_error_leaves_no_result(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=self.source(root);actual=os.link
            def fail(a,b,*args,**kw):
                if str(b).endswith('Mold2-S110-Shape.gcode'):raise OSError('publish failure')
                return actual(a,b,*args,**kw)
            with patch('r2_output_group.os.link',side_effect=fail):
                with self.assertRaisesRegex(OSError,'publish failure'):
                    pp.make_mold(str(src),part='BOTH',plane='MID',layout='FLAT',out_dir=d)
            self.assertEqual([src.name],[p.name for p in root.iterdir()])

    def test_changed_source_rejects_all_results(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=self.source(root);normal=pp._gen_normalize_speeds;seen=[]
            def mutate(path,*a,**kw):
                result=normal(path,*a,**kw)
                if not seen:src.write_bytes(src.read_bytes()+b'\n; changed\n');seen.append(1)
                return result
            with patch.object(pp,'_gen_normalize_speeds',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'source changed'):
                    pp.make_mold(str(src),part='BOTH',plane='MID',layout='FLAT',out_dir=d)
            self.assertTrue(seen);self.assertEqual([src.name],[p.name for p in root.iterdir()])

    def test_blank_failure_and_cancellation_leave_no_reference(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch.object(pp,'make_mold',side_effect=OSError('build failed')):
                with self.assertRaisesRegex(OSError,'build failed'):
                    pp.make_mold_blank(dia=30,thick=6,pocket_t=0,out_dir=d)
            self.assertEqual([],list(root.iterdir()))
            def stop():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_mold_blank(dia=30,thick=6,pocket_t=0,out_dir=d,tick=stop)
            self.assertEqual([],list(root.iterdir()))

if __name__=='__main__':unittest.main()
