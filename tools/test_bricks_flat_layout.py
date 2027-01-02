#!/usr/bin/env python3
"""Schlanke Bricks-Ordnerstruktur fuer Teileplan-Platten (R30).

Neu: Teileplan-<id>/Platte-NNNNN/OriginalGcode-Vnnnn/ (ohne zweite Bricks-Ebene).
Geprueft: Die Wiederherstellung findet die neue Form, die bisherige verschachtelte
Form (Platte-NNNNN/Bricks/OriginalGcode-Vnnnn) bleibt lesbar, und beide gleichzeitig
werden als mehrdeutig abgelehnt statt still gewaehlt.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_strict_plate_recovery as rec  # noqa: E402

PLAN = 'Teileplan-' + 'a' * 32
JOB = 'b' * 32


class FlatLayout(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, 'Bricks', PLAN))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def payload(self):
        return dict(plan=PLAN, number=1, job_id=JOB)

    def plate(self):
        return os.path.join(self.root, 'Bricks', PLAN, 'Platte-00001')

    def test_nothing_published_returns_none(self):
        self.assertIsNone(rec.recover(self.root, self.payload()))

    def test_flat_output_is_recognised(self):
        os.makedirs(os.path.join(self.plate(), 'OriginalGcode-V0001'))
        # Found, but its receipt is missing: the error proves the folder was chosen.
        with self.assertRaisesRegex(ValueError, 'invalid strict plate receipt'):
            rec.recover(self.root, self.payload())

    def test_legacy_nested_output_stays_readable(self):
        os.makedirs(os.path.join(self.plate(), 'Bricks', 'OriginalGcode-V0001'))
        with self.assertRaisesRegex(ValueError, 'invalid strict plate receipt'):
            rec.recover(self.root, self.payload())

    def test_flat_and_nested_together_are_ambiguous(self):
        os.makedirs(os.path.join(self.plate(), 'OriginalGcode-V0001'))
        os.makedirs(os.path.join(self.plate(), 'Bricks', 'OriginalGcode-V0002'))
        with self.assertRaisesRegex(ValueError, 'ambiguous strict plate outputs'):
            rec.recover(self.root, self.payload())


if __name__ == '__main__':
    unittest.main(verbosity=2)
