#!/usr/bin/env python3
"""Every actual mesh-seam move, including sub-picometre arithmetic, is certified."""
import copy
import math
import unittest
from unittest.mock import patch

from r2_catalog import CatalogError
import r2_bricks_mesh_seams as seams
from r2_bricks_source_check import audit_mesh


def mixed_scale_seam(tiny=8e-16, large=.006):
    return [
        [(0., 0., 0.), (4., 0., 0.), (0., 4., 0.)],
        [(4., large, 0.), (0., tiny, 0.), (4., -4., 0.)],
        # Shares only the nearly stationary endpoint. It must not retain a
        # different coordinate because it has no large-move vertex of its own.
        [(0., 0., 0.), (-4., 0., 3.), (0., 0., 4.)],
    ]


def normalized(mesh):
    return [[tuple(p) for p in triangle] for triangle in mesh]


class ExactMeshCertificate(unittest.TestCase):
    def check_certificate(self, raw):
        before = copy.deepcopy(raw)
        actual, receipt = seams.repair(raw)
        self.assertEqual(raw, before)
        mapping = {tuple(r['from_mm']): tuple(r['to_mm'])
                   for r in receipt['vertex_corrections']}
        expected = [[mapping.get(tuple(p), tuple(p)) for p in t] for t in raw]
        self.assertEqual(normalized(actual), expected)
        seen = {}
        changed = set()
        affected = []
        for i, (old, new) in enumerate(zip(raw, actual)):
            if normalized([old]) != normalized([new]):
                affected.append(i)
            for p, q in zip(old, new):
                p, q = tuple(p), tuple(q)
                if p in seen:
                    self.assertEqual(seen[p], q, 'one source vertex got two targets')
                seen[p] = q
                if p != q:
                    changed.add(p)
                    self.assertIn(p, mapping)
                    self.assertEqual(mapping[p], q)
        self.assertEqual(changed, set(mapping))
        self.assertEqual(affected, [r['triangle'] for r in receipt['affected_triangles']])
        self.assertEqual(receipt['max_vertex_shift_mm'],
                         max((math.dist(p, q) for p, q in mapping.items()), default=0.))
        with patch('r2_bricks_mesh_seams.repair', side_effect=AssertionError('producer called')):
            audited, proof = audit_mesh(raw, receipt)
        self.assertEqual(audited, normalized(actual))
        self.assertEqual(proof['audited_vertex_corrections'], len(mapping))
        return actual, receipt

    def test_mixed_large_and_tiny_moves_have_no_unlogged_coordinates(self):
        _, receipt = self.check_certificate(mixed_scale_seam())
        self.assertTrue(any(0 < r['shift_mm'] < 1e-12 for r in receipt['vertex_corrections']))
        self.assertEqual(len(receipt['affected_triangles']), 3)

    def test_roundoff_only_pair_has_complete_certificate(self):
        actual, receipt = self.check_certificate(mixed_scale_seam(large=8e-16))
        self.assertTrue(receipt['used'])
        self.assertTrue(receipt['vertex_corrections'])
        self.assertLess(receipt['max_vertex_shift_mm'], 1e-12)
        self.assertEqual(actual[0][0], actual[1][1])
        self.assertEqual(actual[0][0], actual[2][0])

    def test_omitted_tiny_move_cannot_authenticate(self):
        raw = mixed_scale_seam()
        _, receipt = seams.repair(raw)
        tiny = [r for r in receipt['vertex_corrections'] if 0 < r['shift_mm'] < 1e-12]
        self.assertTrue(tiny)
        receipt['vertex_corrections'].remove(tiny[0])
        with self.assertRaises(CatalogError):
            audit_mesh(raw, receipt)

    def test_forged_subthreshold_target_is_rejected(self):
        raw = mixed_scale_seam()
        _, receipt = seams.repair(raw)
        tiny = [r for r in receipt['vertex_corrections'] if 0 < r['shift_mm'] < 1e-12]
        self.assertTrue(tiny)
        record = tiny[0]
        record['to_mm'][1] += 1e-16
        record['shift_mm'] = math.dist(record['from_mm'], record['to_mm'])
        with self.assertRaises(CatalogError):
            audit_mesh(raw, receipt)

    def test_small_moves_count_against_unchanged_certificate_budget(self):
        with patch.object(seams, 'MAX_CORRECTIONS', 0):
            with self.assertRaisesRegex(CatalogError, 'nachweisbudget'):
                seams.repair(mixed_scale_seam(large=8e-16))

    def test_no_broad_weld_or_new_gap_allowance(self):
        raw = mixed_scale_seam(tiny=.010001, large=.010001)
        actual, receipt = self.check_certificate(raw)
        self.assertEqual(normalized(actual), normalized(raw))
        self.assertFalse(receipt['used'])
        self.assertEqual(receipt['limit_mm'], .01)
        self.assertEqual(seams.MAX_TESTS, 2000000)
        self.assertEqual(seams.MAX_CORRECTIONS, 4096)

    def test_cancellation_still_escapes(self):
        with self.assertRaises(InterruptedError):
            seams.repair(mixed_scale_seam(), lambda: (_ for _ in ()).throw(InterruptedError()))

    def test_input_representation_and_order_are_preserved(self):
        raw = mixed_scale_seam()
        raw = [[list(p) if i % 2 else tuple(p) for i, p in enumerate(t)] for t in raw]
        actual, receipt = self.check_certificate(raw)
        self.assertEqual(len(actual), len(raw))
        self.assertEqual(receipt['triangles_added'], 0)
        self.assertEqual(receipt['triangles_deleted'], 0)
        self.assertTrue(receipt['triangle_order_preserved'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
