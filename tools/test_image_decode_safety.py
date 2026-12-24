#!/usr/bin/env python3
"""Offline image limits, decoding and worker regression; no printer/network."""
import io
import hashlib
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock
import zlib
from PIL import Image, ImageDraw
import r2_postproc as pp
import r2_texture as texture
import test_queue_lifecycle_block as queue_test


def chunk(typ, data):
    return struct.pack('>I',len(data)) + typ + data + struct.pack('>I',zlib.crc32(typ+data) & 0xffffffff)

def png(w=2,h=2, raw=None, color=0):
    if raw is None: raw = (b'\0' + b'\x7f'*w)*h
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,color,0,0,0))
            + chunk(b'IDAT',zlib.compress(raw)) + chunk(b'IEND',b''))

def jpeg(mode='RGB', size=(24,16), **kwargs):
    b=io.BytesIO(); Image.new(mode,size,30 if mode=='L' else (30,90,120)).save(b,'JPEG',**kwargs)
    return b.getvalue()

class ImageSafety(unittest.TestCase):
    def test_valid_png_and_jpeg_with_subsampling(self):
        for fmt,mode in [('PNG','L'),('PNG','RGB'),('PNG','RGBA'),('PNG','P'),('JPEG','RGB'),('JPEG','L')]:
            with self.subTest(fmt=fmt,mode=mode):
                f=io.BytesIO(); image=Image.new(mode,(41,33))
                if mode == 'P': image.putpalette(list(range(256))*3)
                image.save(f,fmt)
                w,h,rows=pp._img_luma(f.getvalue(), 'jpg' if fmt=='JPEG' else 'png',max_dim=24)
                self.assertEqual((21,17),(w,h));self.assertEqual(h,len(rows));self.assertEqual(w,len(rows[0]))

    def test_png_checks_crc_chunks_filter_palette_and_decompression(self):
        valid=png(); corrupted=bytearray(valid);corrupted[30]^=1
        palette=chunk(b'PLTE',b'\0\0\0')
        invalid_palette=(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,3,0,0,0)) + palette + chunk(b'IDAT',zlib.compress(b'\0\1')) + chunk(b'IEND',b''))
        too_many=(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,0,0,0,0)) + chunk(b'tEXt',b'')*4096 + chunk(b'IDAT',zlib.compress(b'\0\0')) + chunk(b'IEND',b''))
        cases=[bytes(corrupted),valid[:-1],png(2,2,b'\0'*7),png(2,2,b'\0'*5),
               png(1,1,b'\5\0'),invalid_palette,too_many,png(100000,100000,b'\0'),
               png(1,1,b'\0'*2_000_000)]
        for data in cases:
            with self.subTest(length=len(data)), self.assertRaises(ValueError): pp._png_to_rgb(data,24)

    def test_jpeg_rejects_truncation_and_large_headers(self):
        data=jpeg(); sof=data.index(b'\xff\xc0'); huge=bytearray(data)
        huge[sof+5:sof+9]=struct.pack('>HH',60000,60000)
        cases=[data[:-2],data[:50],data[:-20]+b'\xff\xd9',bytes(huge),b'\xff\xd8\xff']
        for bad in cases:
            with self.subTest(size=len(bad)),self.assertRaises(ValueError): pp._jpeg_to_rgb(bad,24)

    def test_progressive_rgb_and_grayscale_sample_exact_pixels(self):
        for mode in ('RGB','L'):
            with self.subTest(mode=mode):
                source=Image.new(mode,(41,33));draw=ImageDraw.Draw(source)
                draw.rectangle((3,4,20,22),fill=220 if mode=='L' else (210,40,90))
                b=io.BytesIO();source.save(b,'JPEG',progressive=True,quality=85)
                data=b.getvalue();w,h,rows=pp._jpeg_to_rgb(data,24)
                with Image.open(io.BytesIO(data)) as im:
                    reference=im.convert('RGB');pix=reference.load()
                    self.assertEqual((21,17),(w,h))
                    self.assertEqual([[pix[x,y] for x in range(0,41,2)] for y in range(0,33,2)],rows)
                lum=pp._img_luma(data,'jpg',24)
                self.assertEqual((w,h),lum[:2])

    def test_progressive_rejects_oversized_and_damaged_inputs(self):
        data=jpeg(size=(41,33),progressive=True);sof=data.index(b'\xff\xc2')
        huge=bytearray(data);huge[sof+5:sof+9]=struct.pack('>HH',60000,60000)
        for bad in (data[:-2],data[:sof+8],data[:-15],bytes(huge)):
            with self.subTest(length=len(bad)),self.assertRaises(ValueError):pp._jpeg_to_rgb(bad,24)
        from PIL import ImageFile
        with mock.patch.object(ImageFile,'LOAD_TRUNCATED_IMAGES',True):
            with self.assertRaisesRegex(ValueError,'strict'):pp._jpeg_to_rgb(data,24)

    def test_progressive_dependency_and_cancellation_are_reported(self):
        import builtins
        data=jpeg(size=(41,33),progressive=True);real_import=builtins.__import__
        def missing(name,*args,**kwargs):
            if name=='PIL':raise ImportError('simulated missing Pillow')
            return real_import(name,*args,**kwargs)
        with mock.patch('builtins.__import__',side_effect=missing):
            with self.assertRaisesRegex(ValueError,'python3-pil'):pp._jpeg_to_rgb(data,24)
        with mock.patch.object(pp,'_job_tick',side_effect=RuntimeError('cancelled')):
            with self.assertRaisesRegex(RuntimeError,'cancelled'):pp._jpeg_to_rgb(data,24)

    def test_progressive_supported_by_real_image_generators(self):
        configs=[(pp.make_string_art,dict(anchors=30,lines=30,grid=24,n_cand=20,diameter=60)),
                 (pp.make_stencil,dict(steps=1,size_mm=40)),
                 (pp.make_lithophane,dict(height_mm=30,orient='FLAT')),
                 (pp.make_colorpic,dict(width_mm=40,bands=2))]
        for fn,kwargs in configs:
            with self.subTest(generator=fn.__name__),tempfile.TemporaryDirectory() as d:
                src=Path(d,'photo.jpg');im=Image.new('RGB',(16,16),'white')
                ImageDraw.Draw(im).rectangle((3,3,12,12),fill=(30,60,100));im.save(src,'JPEG',progressive=True)
                self.assertTrue(fn(str(src),out_dir=d,source_revision=pp._image_revision(src),**kwargs))
                self.assertTrue(list(Path(d).glob('*.gcode')))
        with tempfile.TemporaryDirectory() as d:
            src=Path(d,'photo.jpg');im=Image.new('RGB',(32,32),'white')
            ImageDraw.Draw(im).rectangle((6,6,25,25),fill='black');im.save(src,'JPEG',progressive=True)
            dest=Path(d,'plot.gcode');pp.plot_convert(str(src),out=str(dest))
            self.assertTrue(dest.is_file())

    def test_file_cap_symlink_fifo_copy_and_growth(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(pp,'IMAGE_MAX_FILE_BYTES',8):
            root=Path(d);(root/'sub').mkdir(); (root/'sub/x.png').write_bytes(b'123456789')
            with self.assertRaisesRegex(ValueError,'16 MiB'):pp._read_image_bytes(root/'sub/x.png')
            with self.assertRaises(ValueError):pp._copy_picked_image(d,'sub/x.png')
            self.assertFalse((root/'x.png').exists())
            (root/'link.png').symlink_to(root/'sub/x.png')
            with self.assertRaises(OSError):pp._read_image_bytes(root/'link.png')
            os.mkfifo(root/'fifo.png')
            with self.assertRaises(ValueError):pp._read_image_bytes(root/'fifo.png')
            with self.assertRaises(ValueError):pp._copy_image_limited(io.BytesIO(b'123456789'),io.BytesIO())
            self.assertFalse(list(root.glob('.r2-img-*.tmp')))

    def test_all_image_generators_fail_before_writing_on_bad_image(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d,'bad.png');src.write_bytes(png(2,2,b'bad'))
            for fn in (pp.make_string_art,pp.make_stencil,pp.make_lithophane,pp.make_colorpic):
                with self.subTest(generator=fn.__name__), self.assertRaises(ValueError): fn(str(src),out_dir=d)
                self.assertEqual(['bad.png'], sorted(x.name for x in Path(d).iterdir()))

    def test_real_generators_accept_small_valid_image(self):
        configs = [(pp.make_string_art,dict(anchors=30,lines=30,grid=24,n_cand=20,diameter=60)),
                   (pp.make_stencil,dict(steps=1,size_mm=40)),
                   (pp.make_lithophane,dict(height_mm=30,orient='STANDING')),
                   (pp.make_lithophane,dict(height_mm=30,orient='FLAT')),
                   (pp.make_colorpic,dict(width_mm=40,bands=2))]
        for fn,kwargs in configs:
            with self.subTest(generator=fn.__name__,kwargs=kwargs), tempfile.TemporaryDirectory() as d:
                src=Path(d,'good.png'); Image.new('L',(8,8),100).save(src)
                result=fn(str(src),out_dir=d,source_revision=pp._image_revision(src),**kwargs)
                paths=list(Path(d).glob('*.gcode'))
                self.assertTrue(result); self.assertTrue(paths)

    def test_existing_jpeg_fixture_pixel_identity(self):
        data=Path(__file__).with_name('r223_fixture.jpg').read_bytes()
        w,h,rows=pp._jpeg_to_rgb(data)
        self.assertEqual((96,72),(w,h))
        self.assertEqual('a62af9c9d9c1',hashlib.md5(repr(rows).encode()).hexdigest()[:12])
        w2,h2,smaller=pp._jpeg_to_rgb(data,24)
        self.assertEqual((24,18),(w2,h2)); self.assertEqual(rows[0][0],smaller[0][0])

    def test_valid_plot_and_texture_map(self):
        with tempfile.TemporaryDirectory() as d:
            img=Path(d,'map.png'); im=Image.new('L',(40,40),255)
            ImageDraw.Draw(im).rectangle((10,10,30,30),fill=0); im.save(img)
            plot=Path(d,'plot.gcode'); pp.plot_convert(str(img),out=str(plot))
            self.assertTrue(plot.is_file())
            src,_=pp.make_labels(['SRC'],out_dir=d)
            out,_=texture.apply_texture(src,out_dir=d,mode='BUMPS',bump_pattern='MAP',map_file=str(img))
            self.assertTrue(Path(out).is_file())

    def test_header_lookup_refuses_links_and_fifo(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'x.png').write_bytes(png())
            (root/'link.png').symlink_to(root/'x.png');os.mkfifo(root/'fifo.png')
            self.assertEqual('2x2',pp._img_header_dims(root/'x.png'))
            self.assertEqual('',pp._img_header_dims(root/'link.png'))
            self.assertEqual('',pp._img_header_dims(root/'fifo.png'))

    def test_worker_records_decode_failure_and_releases_key(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d,'bad.png');src.write_bytes(png(2,2,b'bad'))
            state,reg,messages,env=queue_test.QueueLifecycle().make_queue(d)
            env['_spawn_job']('bad image','image',lambda:pp.make_stencil(str(src),out_dir=d))
            jid=state['job_ids']['image']
            with self.assertRaises(queue_test.StopWorker):env['_job_worker']()
            self.assertEqual('failed',reg.get(jid)['state'])
            self.assertFalse(state['busy']);self.assertFalse(state['keys'])
            self.assertEqual(['bad.png'],sorted(x.name for x in Path(d).iterdir()))

    def test_texture_map_bad_and_large_are_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'source.gcode';src.write_text(';source\n')
            img=root/'map.png';img.write_bytes(b'not an image')
            for content in (b'not an image',png(1,1),):
                img.write_bytes(content)
                with mock.patch.object(pp,'IMAGE_MAX_FILE_BYTES',1),self.assertRaises(ValueError):
                    texture.apply_texture(str(src),out_dir=d,mode='BUMPS',bump_pattern='MAP',map_file=str(img))
                self.assertEqual(['map.png','source.gcode'],sorted(x.name for x in root.iterdir()))
            img.write_bytes(b'not an image')
            with self.assertRaisesRegex(ValueError,'decode MAP'):
                texture.apply_texture(str(src),out_dir=d,mode='BUMPS',bump_pattern='MAP',map_file=str(img))

if __name__=='__main__':unittest.main(verbosity=2)
