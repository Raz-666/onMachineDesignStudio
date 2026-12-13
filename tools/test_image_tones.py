#!/usr/bin/env python3
"""Tone quantization, inversion and black/white map regressions."""
from pathlib import Path
import tempfile
import unittest
from PIL import Image, ImageDraw
import r2_postproc as pp
import r2_texture as tex

class ToneTests(unittest.TestCase):
    def test_nearest_tones_balanced_and_monotonic(self):
        self.assertEqual([0,1,2,3],[pp._tone_level(v,4) for v in (0,.333,.667,1)])
        self.assertEqual([0,0,1,1],[pp._tone_level(v,2) for v in (0,.49,.5,1)])
        for n in (2,3,4,8):
            self.assertEqual(list(range(n)), [pp._tone_level(i/(n-1),n) for i in range(n)])
    def test_edge_smoothing_preserves_strong_boundary(self):
        im = [[0.0 if x < 8 else 1.0 for x in range(16)] for y in range(16)]
        old,_=pp._litho_grid(im,16,16,16,16,mirror=False)
        edge,_=pp._litho_grid(im,16,16,16,16,mirror=False,edge_aware=True)
        self.assertGreater(edge[8][7]-edge[8][8],old[8][7]-old[8][8])
    def test_binary_map_dark_and_light_background(self):
        for bg,fg in ((0,255),(255,0)):
            img=Image.new('L',(40,40),bg);ImageDraw.Draw(img).rectangle((10,10,30,30),fill=fg)
            out=tex._map_prepare(img)
            self.assertLess(out.getpixel((0,0)),10)
            self.assertGreater(out.getpixel((20,20)),150)
    def test_uniform_map_has_no_artificial_relief(self):
        for level in (0,64,127,128,200,255):
            self.assertEqual((0,0),tex._map_prepare(Image.new('L',(20,20),level)).getextrema())

    def test_colorpic_and_litho_invert_changes_real_gcode(self):
        with tempfile.TemporaryDirectory() as d:
            img=Image.new('L',(40,40),255);ImageDraw.Draw(img).rectangle((4,5,16,30),fill=0)
            src=Path(d)/'asym.png';img.save(src)
            for func, kwargs in ((pp.make_lithophane,dict(height_mm=30,orient='FLAT',frame=False)),
                                  (pp.make_lithophane,dict(height_mm=30,orient='STANDING',frame=False)),
                                  (pp.make_colorpic,dict(width_mm=30,bands=2,swap=False,ironing=False))):
                a,ia=func(str(src),out_dir=d,invert=False,**kwargs)
                b,ib=func(str(src),out_dir=d,invert=True,**kwargs)
                moves=lambda p:[x for x in Path(p).read_text().splitlines() if x.startswith('G1 X')]
                self.assertNotEqual(moves(a),moves(b))
                self.assertTrue(any('inverted' in n for n in ib['notes']))

if __name__=='__main__': unittest.main(verbosity=2)
