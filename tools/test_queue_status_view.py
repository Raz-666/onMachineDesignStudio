#!/usr/bin/env python3
"""Warteschlangenansicht mit Ursache und Fortschritt (R30).

Geprueft: Der wartende Kopf nennt den Grund (Drucker druckt, RAM zu knapp),
der laufende Job zeigt seinen Fortschritt, weitere Eintraege nennen ihren Platz,
und ein veralteter Fortschritt oder Grund eines anderen Jobs wird nicht angezeigt.
"""
import json
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r2_postproc as pp  # noqa: E402
import threading  # noqa: E402


def item(name):
    return (name, 'key-' + name, None, None, 0.0, None, 0.0, 60)


class QueueStatusView(unittest.TestCase):
    def setUp(self):
        self.sent = []
        self.state = {'queue': [], 'lock': threading.Lock(), 'busy': False,
                      'run_name': None, 'wait_text': None, 'progress_text': None}
        self.patches = [
            patch.object(pp, '_JOB_STATE', self.state),
            patch.object(pp, '_moonraker_gcode', side_effect=self.capture),
            patch.object(pp, '_genbusy_selfheal', lambda: None),
        ]
        for p in self.patches:
            p.start()
        pp._GENQ_VIEW_PUSHED[0] = None
        pp._GENQ_PUSHED[0] = None

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def capture(self, command, retries=0):
        self.sent.append(command)
        return True

    def rows(self):
        command = [c for c in self.sent if 'VARIABLE=rows' in c][-1]
        return json.loads(command.split("VALUE='", 1)[1].rsplit("'", 1)[0])

    def test_waiting_head_names_the_reason_and_queue_place(self):
        self.state['queue'] = [item('Bricks'), item('Set')]
        self.state['wait_text'] = ('Bricks', 'wartet: Drucker druckt')
        pp._genq_push()
        rows = self.rows()
        self.assertEqual(rows[0], 'Bricks: wartet: Drucker druckt')
        self.assertEqual(rows[1], '2. Set wartet')
        self.assertEqual(rows[2], '--')

    def test_running_job_shows_progress_and_head_waits_for_it(self):
        self.state['busy'] = True
        self.state['run_name'] = 'Bricks'
        self.state['progress_text'] = ('Bricks', '3/14 Platten')
        self.state['queue'] = [item('Set')]
        pp._genq_push()
        rows = self.rows()
        self.assertEqual(rows[0], 'Laeuft: Bricks 3/14 Platten')
        self.assertEqual(rows[1], 'Set: wartet auf Ende')

    def test_stale_reason_or_progress_of_other_job_is_not_shown(self):
        self.state['busy'] = True
        self.state['run_name'] = 'Bricks'
        self.state['progress_text'] = ('Set', '9/9 Platten')
        self.state['wait_text'] = ('Alt', 'wartet: RAM 10/60 MB')
        self.state['queue'] = [item('Set')]
        pp._genq_push()
        rows = self.rows()
        self.assertEqual(rows[0], 'Laeuft: Bricks ')
        self.assertNotIn('9/9', ' '.join(rows))
        self.assertNotIn('RAM', ' '.join(rows))

    def test_idle_empty_queue_shows_dashes(self):
        pp._genq_push()
        self.assertEqual(self.rows(), ['--'] * 8)


if __name__ == '__main__':
    unittest.main(verbosity=2)
