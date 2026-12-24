"""Direct built-in bricks and figures publish complete no-clobber sets."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch
import r2_postproc as pp
import r2_output_names as names


class PartsAtomicOutput(unittest.TestCase):
    def test_brick_multi_plate_shared_collision_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);older=root/'B1x11More-Bricks2.gcode';older.write_bytes(b'old')
            args=dict(jobs=[('B1x1',1),('B2x2',1)],colors=2,mode='BY_LAYER',layer_h=.32,out_dir=d)
            out,info=pp.make_bricks(**args)
            self.assertEqual(['B1x11More-Bricks1B.gcode','B1x11More-Bricks2B.gcode'],info['plate_files'])
            self.assertEqual(info['file'],Path(out).name);self.assertEqual(b'old',older.read_bytes())
            self.assertFalse((root/'B1x11More-Bricks1.gcode').exists())
            self.assertEqual(['T15','Bricks1B'],names.split_stem(names.insert_marker(info['file'],'T15'))[1])
            self.assertTrue(all(pp._is_new_gen_path('Bricks/'+n) for n in info['plate_files']))
            self.assertFalse(list(root.glob('.r2parts-build-*')))

    def test_one_generic_code_supports_100_parts_but_not_121(self):
        with tempfile.TemporaryDirectory() as d:
            args=dict(jobs=[('B1x1',100)],layer_h=.32,nozzle=.6,bed=(0,0,220,220),out_dir=d)
            path,info=pp.make_bricks(**args)
            self.assertEqual(100,info['count'])
            self.assertIn('GENERIC substitute geometry; not verified original parts',Path(path).read_text())
            before=Path(path).read_bytes()
            with self.assertRaises(ValueError):pp.make_bricks(**dict(args,jobs=[('B1x1',121)]))
            self.assertEqual(before,Path(path).read_bytes())
            self.assertEqual(1,len(list(Path(d).glob('*.gcode'))))

    def test_figures_multi_plate_and_selected_plate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);alias=root/'Figure100-Figures2.gcode';alias.symlink_to('missing')
            args=dict(count=1,scale=100,layer_h=.32,mode='PARTS',colors=2,colormode='BY_LAYER',out_dir=d)
            out,info=pp.make_figures(**args)
            self.assertEqual(['Figure100-Figures1B.gcode','Figure100-Figures2B.gcode'],info['plate_files'])
            self.assertEqual(info['file'],Path(out).name);self.assertTrue(alias.is_symlink())
            selected,selected_info=pp.make_figures(**args,plate_index=1)
            self.assertEqual('Figure100-Figures2BB.gcode',Path(selected).name)
            self.assertEqual([Path(selected).name],selected_info['plate_files'])
            self.assertTrue(all(pp._is_new_gen_path('Figures/'+n) for n in info['plate_files']))
            self.assertFalse(list(root.glob('.r2parts-build-*')))

    def test_rollback_second_link_and_late_normalization_error(self):
        args=dict(jobs=[('B1x1',1),('B2x2',1)],colors=2,mode='BY_LAYER',layer_h=.32)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);real=os.link
            def fail(src,dst,*a,**kw):
                if Path(dst).parent==root and str(dst).endswith('-Bricks2.gcode'):raise OSError('link failure')
                return real(src,dst,*a,**kw)
            with patch('r2_output_group.os.link',side_effect=fail):
                with self.assertRaisesRegex(OSError,'link failure'):pp.make_bricks(**args,out_dir=d)
            self.assertEqual([],list(root.iterdir()))
            normal=pp._gen_normalize_speeds;calls=[]
            def fail_late(path,*a,**kw):
                calls.append(path)
                if len(calls)==2:
                    Path(path+'.nsx').write_text('partial')
                    raise OSError('normalization failure')
                return normal(path,*a,**kw)
            with patch.object(pp,'_gen_normalize_speeds',side_effect=fail_late):
                with self.assertRaisesRegex(OSError,'normalization failure'):pp.make_bricks(**args,out_dir=d)
            self.assertEqual(2,len(calls));self.assertEqual([],list(root.iterdir()))

    def test_iterator_input_remains_supported(self):
        with tempfile.TemporaryDirectory() as d:
            out,info=pp.make_bricks(iter([('B1x1',1)]),layer_h=.32,out_dir=d)
            self.assertEqual('B1x11-Bricks.gcode',Path(out).name)
            self.assertEqual(1,info['count'])

    def test_parallel_and_cancellation(self):
        with tempfile.TemporaryDirectory() as d:
            args=dict(jobs=[('B1x1',1)],layer_h=.32,out_dir=d)
            with ThreadPoolExecutor(max_workers=2) as pool:paths=list(pool.map(lambda _:pp.make_bricks(**args)[0],range(2)))
            self.assertEqual({'B1x11-Bricks.gcode','B1x11-BricksB.gcode'}, {Path(p).name for p in paths})
            before={p.name for p in Path(d).iterdir()}
            def stop():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_bricks(**args,tick=stop)
            self.assertEqual(before,{p.name for p in Path(d).iterdir()})

if __name__=='__main__':unittest.main()
