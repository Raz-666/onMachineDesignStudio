"""Handbook content stays connected to implemented presets and real examples."""
import tempfile
import unittest
from pathlib import Path
from pypdf import PdfReader
import make_giftbox_pdf as gift
import make_scale_quickguide as scale
from r2_giftbox_plan import VARIANTS

class HandbookContent(unittest.TestCase):
    def test_giftbox_all_styles_presets_and_drawings(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'gift.pdf';gift.make(path)
            doc=PdfReader(path);text=' '.join(p.extract_text() for p in doc.pages)
            for name,info in VARIANTS.items():
                self.assertIn(name,text)
                for dimensions in info['presets']:
                    self.assertIn(' × '.join('%g'%v for v in dimensions),text)
            self.assertGreaterEqual(len(doc.pages),3)
            self.assertIn('Slot gap',text);self.assertIn('Dimensions and info',text)
    def test_scale_uses_four_real_transformations_and_renders(self):
        with tempfile.TemporaryDirectory() as d:
            images=scale._sample(Path(d))
            self.assertEqual(4,len(images))
            self.assertTrue(all(path.read_bytes().startswith(b'\x89PNG') for _,path in images))
            self.assertIn('165',images[-1][0])
