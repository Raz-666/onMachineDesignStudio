#!/usr/bin/env python3
"""Guard the shipped PDFs against dangerous stale engine/explorer claims.

Checks documented limits and key messages, not all document claims or printer
behaviour. PDF parsing is offline and does not rebuild or modify the files.
"""
from pathlib import Path
import unittest

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def pdf_text(filename):
    reader = PdfReader(ROOT / 'docs' / 'handbuecher' / filename, strict=True)
    text = ' '.join(' '.join((page.extract_text() or '').split()) for page in reader.pages)
    return reader, text


class PrintCoreDocumentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manual, cls.manual_text = pdf_text('MANUAL.pdf')
        cls.postproc, cls.postproc_text = pdf_text('POSTPROCESSING.pdf')
        cls.manual_source = (ROOT / 'tools/make_manual_pdf.py').read_text(encoding='utf-8')
        cls.postproc_source = (ROOT / 'tools/make_postproc_pdf.py').read_text(encoding='utf-8')

    def test_manual_pdf_explains_single_engine_without_switch_or_fallback(self):
        self.assertGreaterEqual(len(self.manual.pages), 100)
        for text in (self.manual_source, self.manual_text):
            self.assertIn('One post-processor and its legacy entry point', text)
            self.assertIn('compatibility entry point', text)
            self.assertNotIn('Two post-processors: stable and experimental', text)
            self.assertNotIn('byte-for-byte copy of it where new', text)
        self.assertIn('not a separate engine or fallback', self.manual_text)

    def test_manual_pdf_qualifies_root_links_and_file_coverage(self):
        for text in (self.manual_source, self.manual_text):
            self.assertIn('200 managed links', text)
            self.assertIn('ownership manifest', text)
            self.assertIn('unmarked link', text)
            self.assertNotIn('it holds EVERY folder', text)
            self.assertNotIn('dead links are swept automatically', text)
        self.assertIn('Coverage of all file types and start paths is not proven', self.manual_text)
        self.assertIn('not validation on the installed printer firmware', self.manual_text)

    def test_manual_index_includes_new_macros_and_intact_motion_values(self):
        compact = ''.join(self.manual_text.split())  # PDF may wrap long macro names
        for name in ('RELEASE_LIVE_RETRACTION', 'PARTS_NOZZLE_INFO', '_FLOW_CAL_CONTEXT'):
            self.assertIn(name, compact)
        for value in ('Z offset -0.04 mm', 'Z offset -0.12 mm', 'Z offset +0.12 mm'):
            self.assertIn(value, self.manual_text)
        self.assertNotIn('start dialog: cancel (nothing is hot yet)', self.manual_text)

    def test_manual_qualifies_start_error_and_preheat(self):
        for text in ('new preheat follows successful file loading, hold and initial homing',
                     'any earlier heater targets remain', 'A homing failure can leave',
                     'Other failures can leave targets set', 'The latch is volatile'):
            self.assertIn(text, self.manual_text)
        self.assertNotIn('aborts cleanly — nothing was heated', self.manual_text)

    def test_manual_generated_file_requires_confirmation_or_explicit_start(self):
        self.assertIn('With start confirmation disabled, auto-selection is skipped', self.manual_text)
        self.assertIn('for an explicit start', self.manual_text)
        self.assertIn('completion does not start or reselect it', self.manual_text)
        self.assertIn('This filter is not an exclusive reservation', self.manual_text)

    def test_postprocessing_pdf_no_obsolete_engine_or_watcher_test_example(self):
        self.assertGreaterEqual(len(self.postproc.pages), 10)
        for text in (self.postproc_source, self.postproc_text):
            self.assertIn('Eine Implementierung und ein alter Einstieg', text)
            self.assertNotIn('byte-gleich ist - md5-geprüft', text)
            self.assertNotIn('r2_postproc.py --watch tools/samples --once', text)
        self.assertIn('kein zweiter Prozessor und kein automatischer Fallback', self.postproc_text)
        self.assertIn('kein rein lesender Diagnosebefehl', self.postproc_text)
        self.assertIn('kann bei laufendem Wächter übersprungen werden', self.postproc_text)


if __name__ == '__main__':
    unittest.main(verbosity=2)
