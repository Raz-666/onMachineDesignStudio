"""Product PDF title pages identify the same version as the runtime."""
from pathlib import Path
import re
import subprocess
import unittest
from pypdf import PdfReader
from r2_version import VERSION

class PdfVersionParity(unittest.TestCase):
    def test_all_handbook_pdfs_have_current_title_version(self):
        root=Path(__file__).resolve().parents[1]
        pdfs=sorted((root/'docs'/'handbuecher').glob('*.pdf'))
        self.assertGreaterEqual(len(pdfs), 30)
        for pdf in pdfs:
            with self.subTest(pdf=pdf.name):
                self.assertIn(VERSION, PdfReader(pdf).pages[0].extract_text() or '')

    def test_corrupt_queue_operator_notice_is_present(self):
        root=Path(__file__).resolve().parents[1]
        pdf=PdfReader(root/'docs'/'handbuecher'/'MANUAL.pdf')
        self.assertTrue(any('Defekte Auftraege: N' in (p.extract_text() or '') for p in pdf.pages))
        self.assertIn('Defekte Auftraege: N',(root/'MANUAL.md').read_text(encoding='utf8'))

    def test_index_links_and_no_tracked_root_pdfs(self):
        root=Path(__file__).resolve().parents[1]
        handbook=root/'docs'/'handbuecher'
        tracked=subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().split('\0')
        self.assertFalse([p for p in tracked if p and '/' not in p and p.lower().endswith('.pdf')])
        index=(handbook/'README.md').read_text(encoding='utf-8')
        links=re.findall(r'\]\(([^)]+)\)',index)
        for name in (p.name for p in handbook.glob('*.pdf')):
            self.assertIn(name,links)
        for link in links:
            self.assertTrue((handbook/link).exists(),link)

if __name__ == '__main__': unittest.main()
