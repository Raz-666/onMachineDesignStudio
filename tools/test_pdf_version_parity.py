"""Product PDF title pages identify the same version as the runtime."""
from pathlib import Path
import unittest
from pypdf import PdfReader
from r2_version import VERSION

class PdfVersionParity(unittest.TestCase):
    def test_all_tracked_root_pdfs_have_current_title_version(self):
        root=Path(__file__).resolve().parents[1]
        pdfs=sorted(root.glob('*.pdf'))
        self.assertGreaterEqual(len(pdfs), 30)
        for pdf in pdfs:
            with self.subTest(pdf=pdf.name):
                self.assertIn(VERSION, PdfReader(pdf).pages[0].extract_text() or '')

if __name__ == '__main__': unittest.main()
