"""Reconciled optional image-component filter, real stencil and collage paths."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import r2_postproc as pp
import r2_imaging


class StencilSpeckles(unittest.TestCase):
    @staticmethod
    def grid(_lum, _w, _h, cols, rows, **kw):
        g = [[0.0] * cols for _ in range(rows)]
        for r in range(10,20):
            for c in range(10,20):
                g[r][c] = 1.0
        g[rows-15][cols-15] = 1.0
        return g, 'synthetic'

    def test_small_cutout_is_optional_and_registration_is_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'dot.png'; Image.new('L',(40,40),255).save(src)
            with patch.object(pp,'_litho_grid',side_effect=self.grid), patch.object(pp,'_img_boost128',side_effect=lambda x,_:x):
                _, original=pp.make_stencil(str(src),steps=1,size_mm=40,out_dir=d)
                _, filtered=pp.make_stencil(str(src),steps=1,size_mm=40,out_dir=d,speckle_area_mm2=1)
            x,y,w,h=filtered['window']
            before=original['masks'][0][1]; after=filtered['masks'][0][1]
            count=lambda mask:sum(not mask[r][c] for r in range(y,y+h) for c in range(x,x+w))
            self.assertEqual(count(before)-count(after),1)
            self.assertEqual(original['registration_cells'],filtered['registration_cells'])
            for hx,hy in original['registration_cells']:
                self.assertEqual(before[int(hy)][int(hx)],after[int(hy)][int(hx)])
            self.assertTrue(any('not a minimum-width guarantee' in n for n in filtered['notes']))

    def test_collage_setting_reaches_private_build_and_skips_base(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'dot.png';Image.new('L',(40,40),255).save(src)
            with patch.object(pp,'_litho_grid',side_effect=self.grid), patch.object(pp,'_img_boost128',side_effect=lambda x,_:x), patch.object(r2_imaging,'min_feature',wraps=r2_imaging.min_feature) as filt:
                _, info=pp.make_stencil(str(src),mode='COLLAGE',steps=2,size_mm=40,out_dir=d,speckle_area_mm2=1)
            self.assertEqual(info['speckle_area_mm2'],1)
            self.assertEqual(filt.call_count,1)
            self.assertGreater(filt.call_args.args[1],1)

    def test_spray_collision_failure_rolls_back_new_publications(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'dot.png';Image.new('L',(40,40),255).save(src)
            existing=root/'dot-Stencil1.gcode';existing.write_bytes(b'prior output')
            link=os.link
            def fail_second(source,target,*args,**kwargs):
                if Path(target).parent == root and 'Stencil2' in Path(target).name:
                    raise OSError('injected publication failure')
                return link(source,target,*args,**kwargs)
            with patch.object(pp,'_litho_grid',side_effect=self.grid), \
                 patch.object(pp,'_img_boost128',side_effect=lambda x,_:x), \
                 patch.object(pp.os,'link',side_effect=fail_second):
                with self.assertRaisesRegex(OSError,'injected'):
                    pp.make_stencil(str(src),steps=2,size_mm=40,out_dir=d)
            self.assertEqual(existing.read_bytes(),b'prior output')
            self.assertEqual([existing],list(root.glob('*.gcode')))
            self.assertFalse(list(root.glob('.r2stencil-*')))

    def test_bad_area_does_not_produce_files(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'dot.png';Image.new('L',(40,40),255).save(src)
            with self.assertRaisesRegex(ValueError,'finite'):
                pp.make_stencil(str(src),out_dir=d,speckle_area_mm2=float('nan'))
            self.assertFalse(list(Path(d).glob('*.gcode')))

if __name__=='__main__': unittest.main()
