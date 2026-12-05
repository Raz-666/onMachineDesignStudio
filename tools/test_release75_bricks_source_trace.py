#!/usr/bin/env python3
"""Real pinned blocker operands and bounded fail-closed source diagnostics.

These are negative safety regressions, NOT a successful print/set acceptance.
"""
import gzip
import json
from pathlib import Path
import unittest
from shapely.geometry import GeometryCollection, LineString, MultiLineString, box
from r2_catalog import CatalogError
from r2_bricks_diagnostics import SourceTraceError
from r2_bricks_seams import SeamLog
from r2_bricks_material_cells import section
from r2_bricks_source_field import field

ROOT=Path(__file__).resolve().parents[1]


class SourceTraceTests(unittest.TestCase):
    def test_both_real_blockers_remain_rejected_with_bounded_evidence(self):
        fixture=json.loads(gzip.decompress((ROOT/'testfixtures/bricks_source_trace_blockers.json.gz').read_bytes()))
        self.assertEqual({'32607','93061'},{c['part']for c in fixture['cases']})
        for c in fixture['cases']:
            for checker in ('producer','independent'):
                with self.subTest(part=c['part'],checker=checker):
                    before=json.dumps(c['mesh'])
                    with self.assertRaises(CatalogError)as caught:
                        if checker=='producer':section(c['mesh'],c['z'],lambda:None,SeamLog(),c['phase'])
                        else:field(c['mesh'],c['z'],lambda:None)
                    e=caught.exception
                    self.assertIsInstance(e,SourceTraceError)
                    ev=e.bricks_geometry_evidence
                    self.assertEqual(c['z'],ev['z_mm'])
                    self.assertEqual('oriented_source_mm',ev['coordinate_frame'])
                    self.assertFalse(ev['source_geometry_modified'])
                    self.assertFalse(ev['numeric_tolerance_expanded'])
                    self.assertGreater(ev['source_trace_length_mm'],0)
                    self.assertLessEqual(ev['trace_components_examined'],64)
                    self.assertLessEqual(len(ev['trace_samples']),8)
                    self.assertTrue(ev['trace_samples'])
                    self.assertTrue(all(not s['whole_trace_containment']for s in ev['trace_samples']))
                    self.assertEqual(before,json.dumps(c['mesh']))
                    self.assertNotIn('mesh',json.dumps(ev))
                    json.dumps(ev,allow_nan=False)

    def test_bounded_component_and_point_scan_preserves_geometry(self):
        trace=MultiLineString([[(i*2,0),(i*2+1,0)]for i in range(100)])
        before=trace.wkb
        ev=SourceTraceError('blocked',stage='test',z_mm=0,phase='test',trace=trace,material=box(-1,-1,140,1)).bricks_geometry_evidence
        self.assertEqual(64,ev['trace_components_examined'])
        self.assertTrue(ev['trace_scan_truncated']);self.assertEqual([],ev['trace_samples'])
        self.assertEqual(before,trace.wkb)
        ev=SourceTraceError('blocked',stage='test',z_mm=0,phase='test',trace=trace,material=GeometryCollection()).bricks_geometry_evidence
        self.assertEqual(8,len(ev['trace_samples']))
        long=LineString([(i,0)for i in range(10000)])
        sample=SourceTraceError('blocked',stage='test',z_mm=0,phase='test',trace=long,material=GeometryCollection()).bricks_geometry_evidence['trace_samples'][0]
        self.assertEqual(4,len(sample['source_points_xy_mm']));self.assertTrue(sample['points_truncated'])

    def test_no_false_claim_for_nonfinite_evidence(self):
        e=SourceTraceError('blocked',stage='test',z_mm=float('nan'),phase='test',trace=LineString([(0,0),(1,0)]),material=GeometryCollection())
        self.assertIsInstance(e,CatalogError)
        self.assertFalse(hasattr(e,'bricks_geometry_evidence'))


if __name__=='__main__':unittest.main()
