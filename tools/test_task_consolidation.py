#!/usr/bin/env python3
"""Consolidated status coverage, honest static inventory and exact evidence retention."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch
from audit_calibration_results import ROOT, inventory
from restore_evidence_delta import restore


class Consolidation(unittest.TestCase):
    def test_all_existing_a38_ids_have_a_current_disposition(self):
        text = (ROOT / 'docs-notes/AKTUELLE-AUFGABEN.md').read_text()
        source = (ROOT / 'docs-notes/ANALYSE-RESTAUFTRAEGE-26.38.md').read_text()
        pattern = r'^\| (A38-\d+) \|'
        expected = set(re.findall(pattern, source, re.M))
        actual = re.findall(pattern, text, re.M)
        self.assertEqual(24, len(expected))
        self.assertEqual(expected, set(actual))
        self.assertEqual(len(expected), len(actual))

    def test_entry_points_link_to_same_current_view_without_rewriting_history(self):
        for name in ('MASTER-TODO', 'TASK-TRACKER', 'HANDOVER-TASKS', 'OFFENE-FRAGEN', 'REGISTER-81-26.31', 'ANALYSE-RESTAUFTRAEGE-26.38', 'KALIBRIERUNG-NUTZERBEFUNDE-26.39'):
            text = (ROOT / ('docs-notes/' + name + '.md')).read_text()
            self.assertIn('AKTUELLE-AUFGABEN.md', text[:600])
        self.assertIn('AKTUELLE-AUFGABEN.md', (ROOT / 'analyse/README.md').read_text()[:600])

    def test_six_actual_entry_points_with_literal_sweep_fields(self):
        doc = inventory()
        self.assertEqual(['Flow', 'Smooth', 'PA', 'Retract', 'Temp', 'Iron'], [r['tool'] for r in doc['tools']])
        self.assertEqual(8, len(doc['source_sha256']))
        for row in doc['tools']:
            self.assertFalse(row['runtime_verified'])
            self.assertEqual('INDIVIDUAL_REVIEW_REQUIRED', row['context_validity'])
            self.assertTrue(row['source_reads_storage_key'])
            if row['tool'] == 'Flow':
                self.assertEqual('manual_wall_measurement', row['result_model'])
                self.assertEqual([], row['stored_sweep_fields'])
            else:
                self.assertIn('job', row['stored_sweep_fields'])
        self.assertIn('values', doc['tools'][-1]['stored_sweep_fields'])

    def test_deterministic_read_only_inventory(self):
        first = inventory()
        before = deepcopy(first)
        self.assertEqual(first, inventory())
        for name, digest in before['source_sha256'].items():
            self.assertEqual(digest, hashlib.sha256((ROOT / name).read_bytes()).hexdigest())
        json.dumps(first)

    def test_missing_real_macro_fails_instead_of_claiming_complete(self):
        import configparser
        original = configparser.RawConfigParser.get
        def missing(parser, section, option, *a, **kw):
            if section == 'gcode_macro PA_SD_RESULT':
                raise configparser.NoSectionError(section)
            return original(parser, section, option, *a, **kw)
        with patch.object(configparser.RawConfigParser, 'get', missing):
            with self.assertRaises(configparser.NoSectionError):
                inventory()

    def test_three_more_old_evidence_blobs_match_their_original_ledgers(self):
        paths = ('verification-26.89/native-dual-logs.tar.xz',
                 'verification-26.90/second-source-workflow-02.txt.xz',
                 'verification-26.92/workflow-02.txt.xz')
        for name in paths:
            original = ROOT / 'docs-notes' / name
            descriptor = Path(str(original) + '.delta.xz')
            blob = restore(descriptor)
            expected = dict(line.split('  ', 1)[::-1] for line in (original.parent / 'SHA256SUMS').read_text().splitlines())
            self.assertEqual(expected[original.name], hashlib.sha256(blob).hexdigest())
            # Independent original hash is also in the versioned descriptor.
            self.assertFalse(original.exists())
            self.assertLess(descriptor.stat().st_size, len(blob))


if __name__ == '__main__':
    unittest.main(verbosity=2)
