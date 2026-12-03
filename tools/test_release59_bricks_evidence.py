#!/usr/bin/env python3
"""Evidence is diagnostic only; real source/support guards must still reject."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from shapely.geometry import box,Polygon
import r2_bricks_gcode as g
from r2_bricks_support import deposited
from r2_bricks_support_model import _model_start
from r2_bricks_diagnostics import GeometryError,MAX_COMPONENTS
from r2_bricks_orientation import choose,OrientationError
from r2_bricks_job import BricksJobError
from r2_catalog import CatalogError
from test_release49_bricks_gcode import prism,source,basket,settings
from test_release53_bricks_printing import balcony


class ActualSupportStarts(unittest.TestCase):
    def test_two_anchor_bridge_is_not_a_new_model_start_despite_fresh_ink(self):
        previous=box(0,0,1,1).union(box(4,0,5,1))
        paths=[[(.5,.5),(4.5,.5)]]
        # Old area-only predicate wrongly called this a model-base start.
        self.assertGreater(deposited(paths,.432).difference(previous.buffer(.2001)).area,1.)
        on_model,bridge=_model_start(paths,previous,Polygon(),.2,1)
        self.assertFalse(on_model);self.assertGreater(bridge,2.)
        self.assertGreater(g.supported(paths,previous,.2),2.)

    def test_new_source_base_is_still_recorded_with_one_air_layer(self):
        empty=Polygon();base=box(0,0,5,1);paths=[[(.5,.5),(4.5,.5)]]
        self.assertEqual(_model_start(paths,empty,base,.2,2),(True,0.))
        with self.assertRaisesRegex(CatalogError,'Untergrund'):
            _model_start(paths,empty,base,.2,1)
        with self.assertRaises(CatalogError):_model_start(paths,empty,empty,.2,2)
        self.assertEqual(_model_start(paths,empty,empty,.2,0),(False,0.))

    def test_single_anchor_curved_and_too_long_bridges_still_fail(self):
        for paths,previous in [
            ([[(.5,.5),(4.5,.5)]],box(0,0,1,1)),
            ([[(.5,.5),(2.5,2),(4.5,.5)]],box(0,0,1,1).union(box(4,0,5,1))),
            ([[(.5,.5),(24.5,.5)]],box(0,0,1,1).union(box(24,0,25,1)))]:
            with self.assertRaises(CatalogError):_model_start(paths,previous,Polygon(),.2,2)

    def test_real_planner_keeps_actual_floor_start_and_source_unchanged(self):
        mesh=balcony();before=deepcopy(mesh);p=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before)
        self.assertEqual([x['layer'] for x in p['support']['model_base_layers']],[4])
        self.assertEqual([i+1 for i,l in enumerate(p['layers']) if l['support_on_model']],[4])
        self.assertAlmostEqual(p['support']['z_gap_mm'],.2)
        self.assertFalse(p['support']['physical_removal_verified'])

    def test_empty_previous_layer_never_supplies_straight_bridge_anchors(self):
        # Shapely 2 distance(empty, point) is NaN, not an anchor distance.
        # Both OFF source planning and MODEL start classification use this.
        for paths in ([[(0,0),(1,0)]],[[(0,0),(16,0)]]):
            with self.assertRaisesRegex(CatalogError,'zwei Anker'):
                g.supported(paths,Polygon(),.2)
        self.assertEqual(g.supported([[(0,0),(1,0)]],Polygon(),.2,first=True),0.)
        self.assertEqual(g.supported([],Polygon(),.2),0.)

    def test_support_bridge_gcode_keeps_bridge_cooling_and_slow_speed(self):
        # Isolate emission using a fixture plan with an explicit bridge marker.
        # This mock is NOT a source-geometry or physical certification.
        from r2_bricks_support_model import _model_start as real_start
        def marker(*args):
            on_model,bridge=real_start(*args)
            return False,max(bridge,1.)
        with tempfile.TemporaryDirectory() as d,patch('r2_bricks_support_model._model_start',side_effect=marker):
            files=g.build(source(balcony()),basket(),d,**settings(),support_mode='MODEL')
            text=Path(files[0]).read_text();at=text.index('TYPE=SUPPORT')
            end=text.index('EXCLUDE_OBJECT_END',at);support=text[at:end]
            self.assertIn('M106 S255',support)
            # Support feed remains capped at the existing PLA 20 mm/s.
            from test_release49_bricks_gcode import extrusion
            moves=[v for v in extrusion(text) if v['kind']=='SUPPORT']
            self.assertTrue(moves);self.assertTrue(all(v['feed']<=1200 for v in moves))

    def test_cancellation_is_not_reclassified_as_geometric_support(self):
        with patch.object(g,'supported',side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):_model_start([],Polygon(),Polygon(),.2,2)


class BoundedEvidence(unittest.TestCase):
    def test_thin_component_reports_actual_location_without_erasing_it(self):
        mesh=prism(box(0,0,8,8).union(box(10,0,10.15,8)));before=deepcopy(mesh)
        with self.assertRaises(GeometryError) as caught:g.plan(mesh,.2,.4)
        e=caught.exception.bricks_geometry_evidence
        self.assertEqual(e['stage'],'line_width');self.assertEqual(e['component_count'],1)
        self.assertEqual(e['components'][0]['bounds_xy_mm'],[10.,0.,10.15,8.])
        self.assertAlmostEqual(e['area_mm2'],1.2);self.assertAlmostEqual(e['line_width_mm'],.432)
        self.assertAlmostEqual(e['z_mm'],.1);self.assertEqual(mesh,before)
        json.dumps(e,allow_nan=False)

    def test_missing_source_cap_reports_only_uncovered_residue(self):
        mesh=prism(box(0,0,8,8))[:-2]
        with self.assertRaises(GeometryError) as caught:g.plan(mesh,.2,.4)
        e=caught.exception.bricks_geometry_evidence
        self.assertEqual(e['stage'],'source_cap');self.assertEqual(e['z_mm'],0.)
        self.assertGreater(e['area_mm2'],31.9);self.assertLess(e['area_mm2'],32.1)
        self.assertNotIn('line_width_mm',e)

    def test_hole_offset_guard_retains_numeric_shape_evidence(self):
        # A tiny ring's offset must not erase its real hole.
        mesh=prism(box(0,0,8,8).difference(box(.1,3,4,5)))
        try:g.plan(mesh,.2,.4)
        except GeometryError as error:
            e=error.bricks_geometry_evidence
            self.assertEqual(e['stage'],'offset_topology')
        else:self.fail('expected original bore to fail a source/offset guard')

    def test_component_sample_is_bounded_but_totals_are_complete(self):
        shape=g.geometry_api()[-1]([box(3*i,0,3*i+1,1) for i in range(30)])
        e=GeometryError('local',stage='line_width',z_mm=1,geometry=shape).bricks_geometry_evidence
        self.assertEqual(e['component_count'],30);self.assertEqual(e['area_mm2'],30.)
        self.assertEqual(len(e['components']),MAX_COMPONENTS);self.assertTrue(e['components_truncated'])
        self.assertLess(len(json.dumps(e)),2000)

    def test_nonfinite_evidence_is_not_serialized(self):
        error=GeometryError('local',stage='source_cap',z_mm=float('nan'),geometry=box(0,0,1,1))
        self.assertFalse(hasattr(error,'bricks_geometry_evidence'))

    def test_auto_rejection_carries_pose_local_numeric_evidence(self):
        with self.assertRaises(OrientationError) as caught:
            choose(prism(box(0,0,.15,.15),0,8),.2,.4,[0,0,220,220],250,'PLA','AUTO')
        attempts=caught.exception.bricks_pose_attempts
        self.assertEqual(len(attempts),6)
        self.assertEqual(attempts[0]['geometry_evidence']['stage'],'line_width')
        self.assertEqual(attempts[0]['geometry_evidence']['coordinate_frame'],'oriented_source_mm')
        self.assertTrue(all(not a['eligible'] for a in attempts))

    def test_atomic_failure_report_keeps_evidence_not_partial_gcode(self):
        for orientation in ('AUTO','ORIGINAL'):
            with self.subTest(orientation=orientation),tempfile.TemporaryDirectory() as d:
                with self.assertRaises(BricksJobError) as caught:
                    g.build(source(prism(box(0,0,.15,.15),0,8)),basket(),d,**settings(),orientation=orientation)
                report=json.loads(Path(caught.exception.report).read_text())
                self.assertFalse(report['partial_gcode_published']);self.assertFalse(report['autostart'])
                f=report['failures'][0]
                e=f['pose_attempts'][0]['geometry_evidence'] if orientation=='AUTO' else f['geometry_evidence']
                self.assertEqual(e['stage'],'line_width')
                self.assertTrue(f['source']['dependencies_sha256'])
                self.assertFalse(list(Path(d).rglob('*.gcode')))


if __name__=='__main__':unittest.main()
