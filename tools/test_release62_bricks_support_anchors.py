#!/usr/bin/env python3
"""Support-only wall-before-fill proof; no circular or future anchors."""
from copy import deepcopy
import inspect
import unittest
from unittest.mock import patch
from shapely.geometry import Polygon,box,LineString
from r2_catalog import CatalogError
import r2_bricks_gcode as g
import r2_bricks_hatch as hatch
from r2_bricks_support import deposited
from r2_bricks_support_model import _model_start,attach
from r2_bricks_support_hatch import start,paths


class OrderedSupport(unittest.TestCase):
    def setUp(self):
        self.walls=[[(0,0),(10,0)],[(0,1),(10,1)]]
        self.fill=[[(5,0),(5,1)]]
        self.substrate=box(-.3,-1,.3,2).union(box(9.7,-1,10.3,2))
        self.empty=Polygon()

    def prove(self,previous=None,base=None,n=2,walls=None,fill=None):
        return start(self.walls if walls is None else walls,self.fill if fill is None else fill,
                     self.substrate if previous is None else previous,
                     self.empty if base is None else base,.2,n,.4,_model_start)

    def test_only_independently_supported_walls_anchor_later_fill(self):
        with self.assertRaises(CatalogError):
            _model_start(self.walls+self.fill,self.substrate,self.empty,.2,2)
        before=deepcopy((self.walls,self.fill))
        on_model,bridge,ordered=self.prove()
        self.assertFalse(on_model);self.assertTrue(ordered);self.assertGreater(bridge,8.)
        self.assertEqual(before,(self.walls,self.fill))
        self.assertEqual(bridge,max(g.supported(self.walls,self.substrate,.2),
                                   g.supported(self.fill,self.substrate,.2,same_layer=deposited(self.walls,.4))))

    def test_model_base_classified_only_when_real_previous_support_is_insufficient(self):
        on_model,bridge,ordered=self.prove(previous=self.empty,base=self.substrate)
        self.assertTrue(on_model);self.assertEqual(bridge,0.);self.assertTrue(ordered)
        self.assertFalse(self.prove(base=self.substrate)[0])

    def test_base_cannot_skip_required_air_interface(self):
        with self.assertRaisesRegex(CatalogError,'Untergrund'):
            self.prove(previous=self.empty,base=self.substrate,n=1)

    def test_empty_substrate_cannot_be_replaced_by_future_fill_or_circular_proof(self):
        with self.assertRaises(CatalogError):self.prove(previous=self.empty)
        with self.assertRaises(CatalogError):self.prove(previous=self.empty,base=self.empty)

    def test_same_layer_wall_ink_gets_no_height_expansion(self):
        with self.assertRaises(CatalogError):self.prove(fill=[[(5,.3),(5,.7)]])

    def test_curved_fill_and_overlong_wall_bridge_stay_blocked(self):
        with self.assertRaisesRegex(CatalogError,'gekruemmte'):
            self.prove(fill=[[(5,0),(6,.5),(5,1)]])
        substrate=box(-.3,-1,.3,2).union(box(19.7,-1,20.3,2))
        with self.assertRaisesRegex(CatalogError,'15mm'):
            self.prove(previous=substrate,walls=[[(0,0),(20,0)],[(0,1),(20,1)]])

    def test_plain_proof_is_preserved_including_bridge_and_bed(self):
        self.assertEqual(self.prove(fill=[]),(False,g.supported(self.walls,self.substrate,.2),False))
        self.assertEqual(self.prove(previous=self.empty,n=0),(False,0.,False))

    def test_unrelated_failure_is_not_retried(self):
        def stop(*args):raise CatalogError('proof budget exhausted')
        with patch('r2_bricks_support.deposited',side_effect=AssertionError('no retry')):
            with self.assertRaisesRegex(CatalogError,'budget'):
                start(self.walls,self.fill,self.substrate,self.empty,.2,2,.4,stop)

    def test_final_source_base_must_be_reproved_not_remembered(self):
        self.assertTrue(self.prove(previous=self.empty,base=self.substrate)[0])
        with self.assertRaises(CatalogError):self.prove(previous=self.empty,base=self.empty)

    def test_direct_path_selection_does_not_change_supported_material(self):
        old=deepcopy((self.walls,self.fill))
        with patch('r2_bricks_support.paths_for',return_value=old):
            walls,fill,on_model,bridge,ordered,receipt=paths(box(-1,-1,11,2),.4,False,
                self.substrate,self.empty,.2,2,lambda:None,_model_start)
        self.assertEqual((walls,fill),old);self.assertTrue(ordered);self.assertIsNone(receipt)

    def test_bounded_rehatch_retains_walls_and_records_full_bead_containment(self):
        shape=box(0,0,12,8);width=.432
        walls=[list(shape.buffer(-width/2,join_style=2).exterior.coords)]
        fill=g.hatch(shape.buffer(-1.35*width,join_style=2),width,False)
        previous=shape.difference(box(0,2,1,6)).difference(box(11,2,12,6))
        old=deepcopy((walls,fill))
        with patch('r2_bricks_support.paths_for',return_value=(walls,fill)),patch.object(hatch,'ANGLES',()):
            ww,ff,on_model,bridge,ordered,receipt=paths(shape,width,False,previous,self.empty,.2,2,lambda:None,_model_start)
        self.assertEqual(ww,old[0]);self.assertEqual((walls,fill),old)
        self.assertEqual(len(ff),len(fill));self.assertEqual(receipt['old_paths'],len(fill))
        self.assertTrue(receipt['already_printed_wall_anchors']);self.assertGreater(bridge,3.)
        self.assertLess(deposited(ww+ff,width).difference(shape).area,1e-8)
        for a,b in zip(fill,ff):self.assertLess(LineString(a).difference(LineString(b).buffer(1e-9)).length,1e-7)

    def test_failed_wall_proof_cannot_be_hidden_by_rehatching(self):
        with patch('r2_bricks_support.paths_for',return_value=(self.walls,self.fill)):
            with self.assertRaises(CatalogError):paths(box(0,0,10,1),.4,False,self.empty,self.empty,.2,2,lambda:None,_model_start)

    def test_cancellation_does_not_retry_or_mutate_plan(self):
        def stop():raise InterruptedError('cancel')
        from test_release49_bricks_gcode import prism
        mesh=prism(box(0,0,5,5),0,1)
        p=g._plan(mesh,.2,.4,lambda:None,permit_support=True);before=deepcopy(p)
        with self.assertRaises(InterruptedError):attach(p,stop)
        self.assertEqual(p,before)

    def test_emitter_keeps_support_wall_before_fill(self):
        self.assertIn("layer['support_walls']+layer['support_fill']",inspect.getsource(g._build_batch))


if __name__=='__main__':unittest.main()
