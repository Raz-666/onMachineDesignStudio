#!/usr/bin/env python3
"""Set-Auftrag im Warteschlangen-Eingang (laeuft in Klippy, daher ohne shapely/numpy).

Geprueft: gueltige Set-Nummer wird dauerhaft gespeichert, ungueltige Nummern, falsche
Anzahl und Pfadtricks werden abgelehnt, und der gespeicherte Auftrag traegt die Nummer.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_queue_intake as intake  # noqa: E402
from r2_durable_queue import DurableQueue  # noqa: E402

SETTINGS = dict(bed=[0, 0, 220, 220], nozzle=.4, layer_h=.2, material='PLA', max_z=100,
                max_velocity=120., max_accel=1500., filament=1.75, orientation='ORIGINAL',
                support_mode='OFF', color_mode='OFF')


class SetQueueIntake(unittest.TestCase):
    def values(self, number, count=1):
        return dict(action='set', set=number, count=count, settings=json.dumps(SETTINGS), ram_mb=256)

    def test_valid_set_is_saved_with_number(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'R2_CATALOG_HOME': str(Path(d) / 'cat')}):
            root = Path(d) / 'gcodes'
            root.mkdir()
            intake.persist(str(root), 'catalogplan', self.values('10280-1'), 'a' * 32)
            db = DurableQueue(d)
            self.addCleanup(db.close)
            jobs = db.queued()
            self.assertEqual(1, len(jobs))
            payload = jobs[0][2]
            self.assertEqual('set', payload['action'])
            self.assertEqual('10280-1', payload['set'])
            self.assertEqual([], payload['rows'])

    def test_bad_requests_are_rejected(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'R2_CATALOG_HOME': str(Path(d) / 'cat')}):
            root = Path(d) / 'gcodes'
            root.mkdir()
            bad = [('../10280-1', 1), ('10280-1;G28', 1), ('', 1), ('10280-1', 2), ('abc', 1)]
            for number, count in bad:
                with self.subTest(number=number, count=count):
                    with self.assertRaises(ValueError):
                        intake.persist(str(root), 'catalogplan', self.values(number, count), 'b' * 32)


class SetDisplayStatusTests(unittest.TestCase):
    """The set worker reports start and result on the LCD status line (M117)."""

    def test_worker_sends_status_line_start_and_result(self):
        text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'r2_postproc.py'),
                    encoding='utf-8').read()
        start = text.index("if action == 'set':")
        block = text[start:start + 3500]
        self.assertIn("M117 Set %s holen", block)
        self.assertIn('M117 %d Platten bereit', block)
        self.assertIn('M117 %d Pl. Teile fehlen', block)
        # Every LCD status line stays within the ~20 visible characters.
        import re as _re
        for line in _re.findall(r'M117 ([^\\\\\n\'\"]+)', block):
            self.assertLessEqual(len(line.strip().replace('%d','1').replace('%s','10280-1')), 20, line)
        # The M117 line must be a separate command, not inside the RESPOND text.
        self.assertIn('Kein Autostart."\\nM117 %d Platten bereit', block)


if __name__ == '__main__':
    unittest.main()
