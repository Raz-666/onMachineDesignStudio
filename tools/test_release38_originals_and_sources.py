#!/usr/bin/env python3
"""Original-fidelity guard, full source-index coverage and real notification cases.

No printer, collector, network or watcher loop is started. Real callbacks/AST
fragments use capture stubs; the collector itself is replaced by a tiny fixture.
"""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shlex
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
from botanicals_modul import _erstelle_standard_katalog, HALTUNG_MODIFIKATOREN
from r2_botanical_reference import reference_audit, catalogue_audit
from r2_botanicals import export_plan
from r2_extra_generators import run_export
from r2_task_source_index import build_index
from test_queue_next import run_cancel, worker_ast

ROOT = Path(__file__).resolve().parents[1]


def valid_commands(message):
    # Literal backslash-n is NOT a command boundary in Klipper/Moonraker.
    if '\\n' in message:
        raise AssertionError('literal backslash-n in a multi-command notification')
    for line in message.splitlines():
        shlex.split(line)  # also catches cross-line/unclosed RESPOND quotes
    return message.splitlines()


class OriginalAndSourceTests(unittest.TestCase):
    def test_all_75_reference_variants_keep_draft_parts_but_refuse_replica_claim(self):
        report = catalogue_audit()
        self.assertEqual((25, 75, 15, 0), (report['plants'], report['variants'],
                                          len(report['distinct_part_ids']), report['original_ready_variants']))
        catalogue = _erstelle_standard_katalog()
        for audit in report['records']:
            p = catalogue[audit['plant']]
            expected = sum(n for _, n in p.bauteile_basis + p.stiel_teile + HALTUNG_MODIFIKATOREN[audit['posture']])
            self.assertEqual(expected, audit['catalogue_part_count'])
            self.assertEqual('BLOCKED_REFERENCE', audit['status'])
            self.assertFalse(audit['automatic_substitutions'])
            self.assertFalse(audit['same_assembled_result_verified'])
            self.assertFalse(audit['original_inventory_verified'])
            self.assertIsNone(audit['original_identity'])
            self.assertTrue(all(x['status'] == 'MISSING' for x in audit['missing_inputs']))
            self.assertEqual(5, len(audit['missing_inputs']))
            self.assertEqual(sum(p['count'] for g in audit['catalogue_role_groups'] for p in g['parts']), expected)

    def test_joint_part_accounting_has_socket_and_no_phantom_straight_joint(self):
        for posture in HALTUNG_MODIFIKATOREN:
            a = reference_audit('rose', posture, 3)
            joints = {p['part_id']: p['count'] for p in a['catalogue_bom'] if 'posture_joint' in p['roles']}
            self.assertEqual({'gerade': {}, 'geneigt': {'15712': 3},
                              'haengend': {'32474': 3, '50944': 3}}[posture], joints)
        # Same design in two colors must not lose either quantity.
        a = reference_audit('sonnenblume', 'geneigt', 2)
        clips = {(p['color'], p['count']) for p in a['catalogue_bom'] if p['part_id'] == '15712'}
        self.assertEqual({('Gelb', 12), ('Grün', 2)}, clips)

    def test_quantity_is_strict(self):
        for qty in (True, False, 1.5, '2', 0, 13):
            with self.subTest(qty=qty), self.assertRaises(ValueError):
                reference_audit('rose', quantity=qty)
        for bad in (('unknown', 'gerade'), ('rose', 'unknown')):
            with self.assertRaises(ValueError):
                reference_audit(*bad)

    def test_regular_export_never_uses_native_substitutes_or_deletes_old_models(self):
        with tempfile.TemporaryDirectory() as d:
            old = Path(d) / 'Bricks/Botanicals/old-run/native/head.stl'
            old.parent.mkdir(parents=True); old.write_bytes(b'preserve old alternative')
            sha = hashlib.sha256(old.read_bytes()).hexdigest()
            with patch('r2_botanical_mesh.export_native_kit', side_effect=AssertionError('not an original replica')):
                outputs, message = run_export('botanicals', {'botanical_plant': 'rose'}, d, .6, (0, 0, 220, 220))
            self.assertIn('BLOCKED', message)
            self.assertEqual(3, len(outputs))
            self.assertTrue(all(Path(p).is_file() for p in outputs))
            plan = json.loads(Path(outputs[0]).read_text())
            self.assertEqual('r2-botanicals-plan/2', plan['schema'])
            self.assertFalse(plan['print_ready'])
            self.assertFalse(plan['original_fidelity']['substitutions_allowed'])
            self.assertNotIn('native_kit', plan)
            self.assertFalse(list(Path(outputs[0]).parent.rglob('*.stl')))
            self.assertFalse(list(Path(d).rglob('*.gcode')))
            self.assertEqual(sha, hashlib.sha256(old.read_bytes()).hexdigest())
            self.assertTrue(Path(outputs[1]).read_bytes().startswith(b'%PDF-'))

    def test_queue_cancel_notifications_are_two_real_commands(self):
        for mode in ('SKIP', 'STOP'):
            state, messages = run_cancel(mode)
            lines = valid_commands(messages[0])
            self.assertEqual(2, len(lines))
            self.assertTrue(lines[0].startswith('RESPOND MSG='))
            self.assertEqual('M117 first dropped', lines[1])
            self.assertEqual({'b'} if mode == 'SKIP' else set(), state['keys'])

    def test_old_literal_newline_mutation_is_detected(self):
        worker = worker_ast()
        for node in ast.walk(worker):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and 'dropped (cancel' in node.value:
                node.value = node.value.replace('\nM117', '\\nM117')
        _, messages = run_cancel('SKIP', worker)
        with self.assertRaises(AssertionError):
            valid_commands(messages[0])

    def test_actual_doctor_tick_notification_has_separate_lcd_command(self):
        with tempfile.TemporaryDirectory() as d:
            # Stub source loaded by the REAL _doctor_tick; no real pack/log read.
            Path(d, 'r2_collect.py').write_text("def build_pack(**kw):\n return ('pack.txt', 'pack.gcode', 1048576, 3)\n")
            messages = []
            with patch.object(pp, '_TOOLS_DIR', d), patch.object(pp, '_DOCTOR_STATE', {'nonce': ''}), \
                 patch.object(pp, '_moonraker_gcode', side_effect=messages.append):
                pp._doctor_tick(d, {'doctor_nonce': 1})
                pp._doctor_tick(d, {'doctor_nonce': 1})
            self.assertEqual(1, len(messages))
            lines = valid_commands(messages[0])
            self.assertEqual(2, len(lines))
            self.assertEqual('M117 Log pack ready', lines[1])
            self.assertIn('MSG=[i] Log pack ready:', ' '.join(shlex.split(lines[0])))

    def test_actual_range_prescan_messages_split_and_keep_clamp_and_refusal(self):
        tree = ast.parse(Path(pp.__file__).read_text())
        block = next(n for n in ast.walk(tree) if isinstance(n, ast.If)
                     and ast.unparse(n.test) == '_nl62 > 0')
        for start, end, expected in ((2, 750, ['M117 Range: end 750 -> 6']),
                                     (9, 750, ['M117 Range: end 750 -> 6', 'M117 Range: bad window', '_SOUND_LIB NAME=r2_error']),
                                     (2, 4, [])):
            messages = []
            env = dict(_nl62=6, _rs62=start, _re62=end, _moonraker_gcode=messages.append)
            loop = ast.For(target=ast.Name(id='once', ctx=ast.Store()),
                           iter=ast.Tuple(elts=[ast.Constant(None)], ctx=ast.Load()),
                           body=[deepcopy(block)], orelse=[])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[loop], type_ignores=[])), '<actual range guard>', 'exec'), env)
            commands = [l for msg in messages for l in valid_commands(msg) if not l.startswith('RESPOND ')]
            self.assertEqual(expected, commands)
            self.assertEqual(min(6, end), env['_re62'])

    def test_source_index_has_complete_legacy_and_primary_units_without_done_claims(self):
        index = build_index()
        self.assertEqual(521, index['counts']['older-briefing-source-row'])
        self.assertEqual(93, index['counts']['master-concept-heading'])
        self.assertEqual(32, index['counts']['historical-backlog-disposition'])
        import re
        actual_checkboxes = len(re.findall(r'^\s*- \[([ xX~])\]\s+.+', (ROOT / 'docs-notes/MASTER-TODO.md').read_text(), re.M))
        self.assertGreaterEqual(actual_checkboxes, 101)
        self.assertEqual(actual_checkboxes, index['counts']['current-master-checkbox'])
        self.assertEqual(512, index['counts']['authoritative-briefing-paragraph'])
        records = index['source_records']
        self.assertEqual(len(records), len({r['id'] for r in records}))
        self.assertTrue(all(not r['completion_claim'] and r['current_status'] == 'INDIVIDUAL_REVIEW_REQUIRED' for r in records))
        self.assertFalse(any('my_printer.cfg' in r['source'] for r in records))
        primary = [r for r in records if r['id'].startswith('GB-L')]
        self.assertTrue(any('31. ABSCHLIESSENDE' in r['text'] for r in primary))
        self.assertTrue(any('20.4 Jobs' in r['text'] for r in primary))
        self.assertTrue(any(r['historical_assessment'].get('inherited_disposition') == 'E'
                            for r in records if r['historical_assessment']))
        # No old E disposition was promoted to completed verification.

    def test_primary_record_spans_match_original_and_cover_every_nonseparator_line(self):
        index = build_index()
        rows = [r for r in index['source_records'] if r['id'].startswith('GB-L')]
        lines = (ROOT / rows[0]['source']).read_text().splitlines()
        covered = set()
        for row in rows:
            self.assertEqual(row['text'], '\n'.join(lines[row['first_line']-1:row['last_line']]).strip())
            covered.update(range(row['first_line'], row['last_line'] + 1))
        for number, line in enumerate(lines, 1):
            if line.strip() and set(line.strip()) != {'='}:
                self.assertIn(number, covered)


if __name__ == '__main__':
    unittest.main(verbosity=2)
