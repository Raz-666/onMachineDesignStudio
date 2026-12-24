"""MAP background must never receive a full-depth displacement."""
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
import r2_texture as tx

class MapBackground(unittest.TestCase):
    def image(self, background, foreground):
        im=Image.new('L',(100,100),background)
        ImageDraw.Draw(im).rectangle((35,35,65,65),fill=foreground)
        return tx._map_prepare(im)

    def test_both_background_polarities_and_placement(self):
        for colors in ((255,0),(0,255)):
            for mode in ('TILE','ONCE'):
                with self.subTest(colors=colors,mode=mode):
                    image=self.image(*colors)
                    fn=tx._build_patterns(1,1,91,image,map_mode=mode,map_pos='CENTER',map_frac=.5)['MAP']
                    middle=.25 if mode=='TILE' else .5
                    self.assertEqual(0.0,fn(0.02,middle))
                    self.assertGreater(fn(middle,middle),0.5)
                    if mode=='ONCE':
                        self.assertEqual(0.0,fn(.5,.1))
                        self.assertEqual(0.0,fn(.5,.9))
                    else:
                        self.assertEqual(fn(.2,.3),fn(.8,.3))
                        self.assertEqual(fn(.3,.2),fn(.3,.8))

    def test_uniform_image_is_untouched(self):
        for value in (0,127,255):
            image=tx._map_prepare(Image.new('L',(32,32),value))
            fn=tx._build_patterns(1,1,91,image)['MAP']
            self.assertTrue(all(fn(x/10,y/10)==0 for x in range(10) for y in range(10)))

    def test_soft_edge_and_bounds(self):
        image=self.image(255,0)
        fn=tx._build_patterns(1,1,91,image,map_mode='ONCE')['MAP']
        values=[fn(x/100,.5) for x in range(100)]
        self.assertTrue(all(0<=v<=1 for v in values))
        self.assertTrue(any(0<v<.5 for v in values))
        self.assertEqual(values[0],0)

    def test_generated_moves_are_unchanged_for_blank_map(self):
        from test_transform_relative_xyz import RELATIVE
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'part.gcode';source.write_text(RELATIVE)
            im=root/'blank.png';Image.new('L',(32,32),255).save(im)
            for mode in ('BUMPS','DISPLACE'):
                result,info=tx.apply_texture(str(source),out_dir=d,mode=mode,
                     bump_pattern='MAP',map_file=str(im),bump_amp=2.0,map_mode='ONCE')
                self.assertEqual(info['shifted'],0,mode)
                self.assertEqual(source.read_text(),RELATIVE)
                self.assertTrue(Path(result).exists())
            im2=root/'motif.png'; shape=Image.new('L',(96,96),255)
            ImageDraw.Draw(shape).rectangle((20,20,75,75),fill=0);shape.save(im2)
            for mode in ('BUMPS','DISPLACE'):
                _,info=tx.apply_texture(str(source),out_dir=d,mode=mode,
                    bump_pattern='MAP',map_file=str(im2),bump_amp=1.0,map_mode='TILE')
                self.assertGreater(info['shifted'],0,mode)

if __name__=='__main__':unittest.main()
