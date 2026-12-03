#!/usr/bin/env python3
"""Whole-support extraction, not a cavity-guard bypass; no hardware commands."""
from copy import deepcopy
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import Polygon,box,Point,LineString
from shapely.geometry.base import BaseGeometry
from r2_catalog import CatalogError
from r2_bricks_removal import downward
import r2_bricks_removal as removal
import r2_bricks_gcode as g
from r2_bricks_support import deposited
from test_release49_bricks_gcode import prism,source,basket,settings,extrusion


def open_bore():
    outer=box(0,0,16,16)
    return (prism(outer.difference(box(2,2,14,14)),0,2)+
            prism(outer.difference(box(5,5,11,11)),2,3))


class DownwardProof(unittest.TestCase):
    def test_roof_above_does_not_block_downward_exit(self):
        empty=Polygon();column=box(3,3,5,5);roof=box(0,0,8,8)
        receipt=downward([empty,empty,roof],[column,column,empty])
        self.assertTrue(receipt['whole_support_checked']);self.assertEqual(receipt['direction'],'DOWN')
        self.assertTrue(receipt['after_bed_release']);self.assertTrue(receipt['requires_brim_release'])
        self.assertEqual(receipt['printed_layers_checked'],2);self.assertFalse(receipt['physical_removal_verified'])

    def test_floor_below_blocks_even_if_own_layer_is_free(self):
        empty=Polygon();column=box(3,3,5,5)
        with self.assertRaisesRegex(CatalogError,'Gesamt-Abzugsweg'):
            downward([box(0,0,8,8),empty,empty],[empty,empty,column])

    def test_all_support_is_checked_not_just_the_enclosed_piece(self):
        empty=Polygon();column=box(3,3,5,5);floor=box(10,0,20,8)
        with self.assertRaises(CatalogError):
            downward([floor,empty,empty],[column,column,box(12,3,14,5)])

    def test_explicit_clearance_is_geometric_not_nozzle_gap(self):
        support=box(0,0,1,1)
        with self.assertRaises(CatalogError):downward([box(1.09,0,2,1)],[support])
        self.assertEqual(downward([box(1.11,0,2,1)],[support])['clearance_mm'],.1)

    def test_simple_envelopes_must_cover_actual_source_beads(self):
        with self.assertRaisesRegex(CatalogError,'Huellflaeche'):
            downward([box(0,0,2,2)],[box(3,3,4,4)],source_masks=[box(0,0,1,1)])
        empty=Polygon()
        receipt=downward([empty,box(0,0,2,2)],[box(3,3,4,4),empty],source_masks=[empty,box(0,0,2,2)])
        self.assertEqual(receipt['printed_layers_checked'],1)

    def test_budgets_incomplete_evidence_and_cancel(self):
        a=box(0,0,1,1);b=box(3,3,4,4)
        with patch.object(removal,'MAX_REMOVAL_TESTS',0):
            with self.assertRaisesRegex(CatalogError,'budget'):downward([a],[b])
        for sources,supports in [([a],[]),([],[]),([a],[Polygon()])]:
            with self.assertRaises(CatalogError):downward(sources,supports)
        with self.assertRaises(CatalogError):downward([a],[b],source_masks=[])
        with self.assertRaises(InterruptedError):downward([a],[b],lambda:(_ for _ in ()).throw(InterruptedError()))

    def test_near_coincident_rings_do_not_build_a_prefix_union(self):
        source=[Point(0,0).buffer(4+i*1e-12,resolution=8).difference(Point(0,0).buffer(2,resolution=8)) for i in range(48)]
        support=[box(-.5,-.5,.5,.5)]*48
        with patch.object(BaseGeometry,'union',side_effect=AssertionError('no arrangement growth')):
            receipt=downward(source,support)
        self.assertEqual(receipt['source_layer_tests'],48*49//2)


class ModelIntegration(unittest.TestCase):
    def test_open_bottom_bore_can_use_proved_axial_support(self):
        mesh=open_bore();before=deepcopy(mesh);plan=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before);receipt=plan['support']['downward_removal']
        self.assertTrue(receipt['whole_support_checked']);self.assertEqual(receipt['direction'],'DOWN')
        self.assertTrue(plan['support']['side_access_checked'])
        # Existing printing gap is NOT reduced to the smaller removal margin.
        shapes=[g.section(mesh,(n+.5)*plan['layer_h']) for n in range(len(plan['layers']))]
        for n,layer in enumerate(plan['layers']):
            ink=deposited(layer['support_walls']+layer['support_fill'],plan['width'])
            for shape in shapes[max(0,n-1):n+2]:
                self.assertLessEqual(ink.intersection(shape.buffer(plan['support']['xy_gap_mm']-.0002,join_style=2)).area,1e-5)
        self.assertGreater(sum(bool(l['support_walls']) for l in plan['layers']),0)

    def test_bottom_closed_bore_still_fails_no_invented_exit(self):
        mesh=open_bore()+prism(box(0,0,16,16),0,.4)
        with self.assertRaisesRegex(CatalogError,'seitlichen Zugang'):g.plan(mesh,.2,.4,support_mode='MODEL')

    def test_actual_gcode_keeps_quantity_and_removal_receipt_no_autostart(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(source(open_bore()),basket(2),d,**settings(),support_mode='MODEL')
            m=json.loads(Path(files[-1]).read_text())
            self.assertEqual(m['quantity_check']['generated_instances'],2);self.assertFalse(m['autostart'])
            self.assertTrue(m['parts'][0]['support']['downward_removal']['whole_support_checked'])
            self.assertTrue(all('getrennten Brim' in Path(path).read_text() for path in files[:-1]))
            moves=[move for path in files[:-1] for move in extrusion(Path(path).read_text())]
            self.assertTrue(any(move['kind']=='SUPPORT' for move in moves))
            self.assertEqual(len({move['obj'] for move in moves if move['kind']!='BRIM'}),2)

    def test_empty_source_envelopes_in_lifted_foundation_are_allowed(self):
        from r2_bricks_removal import downward
        empty=Polygon();column=box(-.5,-.5,.5,.5)
        ring=box(-4,-4,4,4).difference(box(-2,-2,2,2))
        receipt=downward([empty,empty,empty,ring],[column,column,empty,empty],source_masks=[empty,empty,empty,ring])
        self.assertEqual(receipt['printed_layers_checked'],2)


class SliceEventTies(unittest.TestCase):
    def test_source_event_upper_side_is_stable_across_arithmetic_ulps(self):
        import math
        from r2_bricks_sampling import sample_plane
        event=.1
        for nominal in (.1,math.nextafter(.1,0.),.09999999999999964):
            self.assertEqual(sample_plane(nominal,[-8.,event,8.]),math.nextafter(event,math.inf))
        self.assertEqual(sample_plane(.10001,[-8.,event,8.]),.10001)

    def test_real_layer_does_not_gain_material_from_lower_side_of_event(self):
        outer=box(-4,-4,4,4)
        lower=outer.difference(box(-1,-1,1,1));upper=outer.difference(box(-2,-2,2,2))
        mesh=prism(lower,-8,.1)+prism(upper,.1,8)
        p=g.plan(mesh,.2,.4);layer=p['layers'][40]
        self.assertGreater(layer['sample_z_mm'],.1)
        section=g.section(mesh,.1)
        self.assertTrue(all(section.buffer(.0001).covers(LineString(path)) for path in layer['walls']+layer['fill']))
        adjustments=p['source_seams']['layer_sample_adjustments']
        self.assertTrue(any(r['source_layer']==41 for r in adjustments))
        self.assertEqual(p['source_seams']['layer_sample_rule'],'half_open_upper_at_arithmetic_source_event')

    def test_distinct_non_event_samples_are_not_shifted(self):
        from r2_bricks_sampling import sample_plane
        self.assertEqual(sample_plane(1.25,[0.,1.,2.]),1.25)
        self.assertEqual(sample_plane(-.1,[]),-.1)


if __name__=='__main__':unittest.main(verbosity=2)
