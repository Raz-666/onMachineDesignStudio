"""PNG transparency shared by the raster generators and texture MAP."""
import io
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock
import zlib

from PIL import Image, ImageDraw
import r2_postproc as pp
import r2_texture as texture


def encoded(im, **kwargs):
    out = io.BytesIO()
    im.save(out, 'PNG', **kwargs)
    return out.getvalue()


def chunk(kind, value):
    return struct.pack('>I', len(value)) + kind + value + struct.pack('>I', zlib.crc32(kind + value) & 0xffffffff)


def expected_rgb(im):
    rgba = im.convert('RGBA')
    return list(Image.alpha_composite(Image.new('RGBA', im.size, 'white'), rgba).convert('RGB').getdata())


class Transparency(unittest.TestCase):
    def test_all_png_color_types_and_subsampling(self):
        rgba = Image.new('RGBA', (4, 2)); rgba.putdata([
            (0, 0, 0, 0), (0, 0, 0, 128), (60, 120, 180, 255), (255, 0, 0, 20)] * 2)
        la = Image.new('LA', (4, 2)); la.putdata([(0, 0), (0, 128), (75, 255), (200, 20)] * 2)
        pal = Image.new('P', (4, 2)); pal.putpalette([0,0,0, 255,0,0, 0,255,0, 0,0,255] + [0]*756)
        pal.putdata([0,1,2,3]*2)
        gray = Image.new('L', (4,2)); gray.putdata([0,12,200,255]*2)
        rgb = Image.new('RGB',(4,2)); rgb.putdata([(0,0,0),(30,40,50),(255,0,0),(255,255,255)]*2)
        cases = [(rgba, {}), (la, {}), (pal, {'transparency': bytes([0,128,255,40])}),
                 (gray, {'transparency': 12}), (rgb, {'transparency': (30,40,50)})]
        for image, options in cases:
            raw = encoded(image, **options)
            reference = Image.open(io.BytesIO(raw))
            with self.subTest(mode=image.mode):
                w,h,rows = pp._png_to_rgb(raw)
                self.assertEqual((w,h),(4,2))
                self.assertEqual([p for row in rows for p in row], expected_rgb(reference))
                w,h,sub = pp._png_to_rgb(raw, max_dim=2)
                self.assertEqual((w,h),(2,1))
                self.assertEqual(sub[0], [rows[0][0], rows[0][2]])

    def test_packed_gray_and_palette_all_filters(self):
        # Odd widths exercise padding bits; every PNG row filter must use
        # one byte per pixel for packed samples, not the channel count.
        width, height = 9, 5
        for depth in (1, 2, 4):
            limit = (1 << depth) - 1
            values = [[(x+y) % (limit+1) for x in range(width)] for y in range(height)]
            for color in (0, 3):
                rows = []
                for row in values:
                    packed = bytearray((width*depth+7)//8)
                    for x, value in enumerate(row):
                        packed[x*depth//8] |= value << (8-depth-(x*depth)%8)
                    rows.append(bytes(packed))
                filtered = bytearray(); prev = bytes(len(rows[0]))
                for ft, raw in enumerate(rows):
                    filtered.append(ft)
                    for i, value in enumerate(raw):
                        a = raw[i-1] if i else 0
                        b = prev[i]; c = prev[i-1] if i else 0
                        if ft == 0: pred = 0
                        elif ft == 1: pred = a
                        elif ft == 2: pred = b
                        elif ft == 3: pred = (a+b)//2
                        else:
                            pa,pb,pc=abs(b-c),abs(a-c),abs(a+b-2*c)
                            pred = a if pa<=pb and pa<=pc else b if pb<=pc else c
                        filtered.append((value-pred) & 255)
                    prev=raw
                hdr = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,depth,color,0,0,0))
                palette = bytes(v for n in range(limit+1) for v in (n*255//limit,)*3)
                pre = chunk(b'PLTE',palette) if color == 3 else b''
                pre += chunk(b'tRNS', bytes([0]+[255]*limit) if color == 3 else b'\0\0')
                data=hdr+pre+chunk(b'IDAT',zlib.compress(filtered))+chunk(b'IEND',b'')
                with self.subTest(depth=depth,color=color):
                    _,_,actual=pp._png_to_rgb(data)
                    reference=Image.open(io.BytesIO(data))
                    self.assertEqual([p for row in actual for p in row],expected_rgb(reference))

    def test_malformed_transparency_rejected(self):
        header = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,0,0,0,0))
        data = chunk(b'IDAT',zlib.compress(b'\0\0'))
        end = chunk(b'IEND',b'')
        for mid in [chunk(b'tRNS',b''), chunk(b'tRNS',b'\x01\x00'),
                    chunk(b'tRNS',b'\0\0')*2]:
            with self.assertRaises(ValueError): pp._png_to_rgb(header+mid+data+end)
        with self.assertRaises(ValueError): pp._png_to_rgb(header+data+chunk(b'tRNS',b'\0\0')+end)

    def test_real_stencil_matches_white_flattened_source(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            im = Image.new('RGBA',(32,32),(10,20,30,0))
            ImageDraw.Draw(im).rectangle((8,8,23,23),fill=(0,0,0,255))
            rgba = root/'transparent.png'; flat = root/'flat.png'
            im.save(rgba)
            Image.alpha_composite(Image.new('RGBA', im.size, 'white'), im).convert('RGB').save(flat)
            def generate(path):
                with mock.patch.object(pp, '_png_to_rgb', wraps=pp._png_to_rgb) as read:
                    _,info = pp.make_stencil(str(path),steps=1,size_mm=40,out_dir=d)
                    return info, read.call_count
            a, ac = generate(rgba); b, bc = generate(flat)
            self.assertTrue(ac and bc)
            self.assertEqual(a['bands'], b['bands'])
            self.assertEqual(a['masks'], b['masks'])

    def test_texture_map_flattens_alpha_before_preparation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); img = root/'map.png'
            image=Image.new('RGBA',(8,8),(0,0,0,0)); image.putpixel((1,1),(0,0,0,128)); image.putpixel((2,2),(0,0,0,255)); image.save(img)
            src,_=pp.make_labels(['SRC'],out_dir=d)
            seen=[]
            def probe(im):
                seen.extend([im.getpixel((0,0)), im.getpixel((1,1)), im.getpixel((2,2))])
                raise RuntimeError('observed')
            with mock.patch.object(texture,'_map_prepare',side_effect=probe), self.assertRaisesRegex(RuntimeError,'observed'):
                texture.apply_texture(src,out_dir=d,mode='BUMPS',bump_pattern='MAP',map_file=str(img))
            self.assertEqual([255,127,0],seen)


if __name__ == '__main__': unittest.main()
