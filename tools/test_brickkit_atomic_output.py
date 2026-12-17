"""Direct kit plans and publication preserve source and output revisions."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import os
import tempfile
import unittest
import r2_postproc as pp
import r2_output_names as names


class BrickkitAtomic(unittest.TestCase):
    def source(self, root):
        path,_=pp.make_shape(shape='SQUARE',size_x=25,size_y=25,height=7,walls=2,base=2,layer_h=.32,out_dir=str(root))
        source=root/'source object.gcode';Path(path).rename(source)
        return source

    def test_multi_plate_collision_history_and_selected_plate(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=self.source(root)
            args=dict(src=str(source),detail='BIG',colors=2,layer_h=.32,out_dir=d)
            out,plan=pp.make_brick_kit(**args,plan_only=True)
            self.assertIsNone(out);self.assertEqual(2,plan['plate_count'])
            old=root/'source-object-Kit2.gcode';old.write_bytes(b'old')
            out,info=pp.make_brick_kit(**args)
            self.assertEqual(['source-object-Kit1B.gcode','source-object-Kit2B.gcode'],info['plates'])
            self.assertEqual(Path(out).name,info['file']);self.assertEqual(b'old',old.read_bytes())
            self.assertFalse((root/'source-object-Kit1.gcode').exists())
            self.assertEqual(['T15','Kit1B'],names.split_stem(names.insert_marker(info['file'],'T15'))[1])
            self.assertTrue(all(pp._is_new_gen_path('Kit/'+x) for x in info['plates']))
            selected,_=pp.make_brick_kit(**args,plate_index=1)
            self.assertEqual('source-object-Kit2BB.gcode',Path(selected).name)
            self.assertFalse(list(root.glob('.r2kit-build-*')))

    def test_mutation_during_plan_or_generation_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=self.source(root);real=pp._kit_voxelize
            def mutate(*a,**kw):
                result=real(*a,**kw)
                with source.open('a') as f:f.write('; changed\n')
                return result
            with patch.object(pp,'_kit_voxelize',side_effect=mutate):
                for plan in (True,False):
                    with self.assertRaisesRegex(ValueError,'source changed'):
                        pp.make_brick_kit(str(source),detail='BIG',colors=2,layer_h=.32,out_dir=d,plan_only=plan)
            self.assertEqual([source],list(root.iterdir()))

    def test_failure_and_cancellation_leave_no_partial_plates(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=self.source(root);args=dict(src=str(source),detail='BIG',colors=2,layer_h=.32,out_dir=d)
            link=os.link
            def fail(src,dst,*a,**kw):
                if str(dst).endswith('Kit2.gcode'):raise OSError('link failure')
                return link(src,dst,*a,**kw)
            with patch('r2_output_group.os.link',side_effect=fail):
                with self.assertRaisesRegex(OSError,'link failure'):pp.make_brick_kit(**args)
            self.assertEqual([source],list(root.iterdir()))
            normalize=pp._gen_normalize_speeds;calls=[]
            def late(path):
                calls.append(path)
                if len(calls)==2:
                    Path(path+'.nsx').write_text('partial')
                    raise OSError('normalize failure')
                return normalize(path)
            with patch.object(pp,'_gen_normalize_speeds',side_effect=late):
                with self.assertRaisesRegex(OSError,'normalize failure'):pp.make_brick_kit(**args)
            self.assertEqual(2,len(calls));self.assertEqual([source],list(root.iterdir()))
            def cancel():raise pp._JobCancelled('SKIP')
            with self.assertRaises(pp._JobCancelled):pp.make_brick_kit(**args,tick=cancel)
            self.assertEqual([source],list(root.iterdir()))

    def test_parallel_and_symlink_target(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=self.source(root);args=dict(src=str(source),detail='BIG',colors=1,layer_h=.32,out_dir=d)
            target=root/'source-object-Kit.gcode';target.symlink_to('missing')
            with ThreadPoolExecutor(max_workers=2) as pool:
                paths=list(pool.map(lambda _:pp.make_brick_kit(**args)[0],range(2)))
            self.assertEqual({'source-object-KitB.gcode','source-object-KitBB.gcode'},{Path(p).name for p in paths})
            self.assertTrue(target.is_symlink());self.assertFalse(list(root.glob('.r2kit-build-*')))

    def test_by_object_splits_when_only_a_small_prefix_fits(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=self.source(root)
            _,plan=pp.make_brick_kit(str(source),detail='BIG',mode='BY_OBJECT',bed=(0,0,45,45),layer_h=.32,out_dir=d,plan_only=True)
            self.assertGreater(plan['plate_count'],2)
            self.assertEqual(plan['parts'],sum(plan['parts_per_plate']))
            self.assertTrue(all(x == 1 for x in plan['parts_per_plate']))
            self.assertEqual([source],list(root.iterdir()))

    def test_by_object_part_larger_than_bed_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=self.source(root)
            with self.assertRaisesRegex(ValueError,'single part does not fit'):
                pp.make_brick_kit(str(source),detail='BIG',mode='BY_OBJECT',bed=(0,0,14,14),out_dir=d)
            self.assertEqual([source],list(root.iterdir()))

if __name__=='__main__':unittest.main()
