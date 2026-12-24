#!/usr/bin/env python3
"""Raw and losslessly packed build-time font sources must render identically."""
import hashlib,json,lzma,tempfile,unittest
from pathlib import Path
import make_label_fonts as f
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'tools/fonts_src'
META=json.loads((SRC/'packed-sources.json').read_text())

class PackedSources(unittest.TestCase):
    def test_original_bytes_hashes_lengths_and_raw_raster_compatibility(self):
        for row in META['files']:
            packed=SRC/(row['file']+'.xz');raw=lzma.decompress(packed.read_bytes())
            self.assertEqual(row['bytes'],len(raw));self.assertEqual(row['sha256'],hashlib.sha256(raw).hexdigest())
            with tempfile.TemporaryDirectory()as d:
                path=Path(d)/row['file'];path.write_bytes(raw)
                a=f.load_source_font(SRC/row['file'],120);b=f.load_source_font(path,120)
                for ch in f.CHARSET:
                    self.assertEqual(a.getbbox(ch),b.getbbox(ch));self.assertEqual(a.getlength(ch),b.getlength(ch));self.assertEqual(bytes(a.getmask(ch)),bytes(b.getmask(ch)))
                self.assertTrue(f.font_source_exists(path));self.assertTrue(f.font_source_exists(SRC/row['file']))

    def test_stroke_and_pixel_builders_identical_with_raw_and_packed_source(self):
        old=f.CHARSET
        try:
            f.CHARSET='AMgjÄß0.- '
            for row in META['files']:
                with tempfile.TemporaryDirectory()as d:
                    path=Path(d)/row['file'];path.write_bytes(lzma.decompress((SRC/(row['file']+'.xz')).read_bytes()))
                    self.assertEqual(f.build_stroke_font(path),f.build_stroke_font(SRC/row['file']))
                    self.assertEqual(f.build_pixel_font(path),f.build_pixel_font(SRC/row['file']))
        finally:f.CHARSET=old

    def test_corrupt_truncated_metadata_oversize_and_trailing_data_are_not_fonts(self):
        row=META['files'][0];blob=(SRC/(row['file']+'.xz')).read_bytes()
        for case in ('checksum','truncated','rawhash','rawlength','oversize','format','missingrow','trailing','packedsize'):
            with self.subTest(case=case),tempfile.TemporaryDirectory()as d:
                path=Path(d)/row['file'];packed=Path(str(path)+'.xz');meta=json.loads(json.dumps(META));r=meta['files'][0];b=blob
                if case=='checksum':b=bytes([b[0]^1])+b[1:]
                if case=='truncated':b=b[:-8]
                if case=='rawhash':r['sha256']='0'*64
                if case=='rawlength':r['bytes']-=1
                if case=='oversize':r['bytes']=2*1024*1024+1
                if case=='format':meta['format']='unknown'
                if case=='missingrow':meta['files']=[]
                if case=='trailing':b+=b'extra'
                if case=='packedsize':r['xz_bytes']=3*1024*1024
                if case in ('truncated','trailing'):r.update(xz_bytes=len(b),xz_sha256=hashlib.sha256(b).hexdigest())
                packed.write_bytes(b);(path.parent/'packed-sources.json').write_text(json.dumps(meta))
                with self.assertRaises((ValueError,lzma.LZMAError)):f.load_source_font(path,120)
        with tempfile.TemporaryDirectory()as d:
            path=Path(d)/'missing.ttf';self.assertFalse(f.font_source_exists(path))
            with self.assertRaises(FileNotFoundError):f.load_source_font(path,120)

if __name__=='__main__':unittest.main(verbosity=2)
