#!/usr/bin/env python3
"""Real wall-before-fill anchor proofs, not mutual support or source repair."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from shapely.geometry import box,LineString,Point,Polygon
import r2_bricks_gcode as g
import r2_bricks_hatch as hatch
from r2_bricks_hatch_tails import extend
from r2_bricks_support import deposited
from r2_catalog import CatalogError


class TailGeometry(unittest.TestCase):
    def test_all_old_material_paths_preserved_and_full_round_bead_inside_source(self):
        shape=box(0,0,10,10);old=[[(.54,5),(9.46,5)]];before=deepcopy(old)
        fill,receipt=extend(shape,old,.4)
        self.assertEqual(old,before);self.assertEqual(len(fill),len(old))
        self.assertAlmostEqual(fill[0][0][0],.2);self.assertAlmostEqual(fill[0][1][0],9.8)
        self.assertLess(LineString(old[0]).difference(LineString(fill[0]).buffer(1e-10)).length,1e-9)
        self.assertLess(LineString(fill[0]).buffer(.2).difference(shape).area,1e-10)
        self.assertAlmostEqual(receipt['max_tail_mm'],.34)

    def test_existing_anchors_keep_their_endpoint_even_if_wall_is_far_away(self):
        old=[[(4,5),(9.46,5)]];substrate=box(3,4,5,6)
        fill,receipt=extend(box(0,0,10,10),old,.4,substrate=substrate,h=.2)
        self.assertEqual(fill[0][0],old[0][0]);self.assertAlmostEqual(fill[0][1][0],9.8)
        self.assertLessEqual(receipt['max_tail_mm'],.8)

    def test_no_hole_crossing_or_new_connector_between_disconnected_parts(self):
        hole=box(4,4,6,6);shape=box(0,0,10,10).difference(hole)
        self.assertIsNone(extend(shape,[[(1,5),(9,5)]],.4))
        fill,_=extend(shape,[[(.54,5),(3.46,5)]],.4)
        self.assertTrue(LineString(fill[0]).intersection(hole).is_empty)
        self.assertAlmostEqual(fill[0][-1][0],3.8)
        separated=box(0,0,4,10).union(box(6,0,10,10))
        self.assertIsNone(extend(separated,[[(1,5),(9,5)]],.4))

    def test_bends_too_long_tails_and_too_thin_source_are_rejected(self):
        self.assertIsNone(extend(box(0,0,10,10),[[(1,5),(5,6),(9,5)]],.4))
        self.assertIsNone(extend(box(0,0,100,10),[[(49,5),(51,5)]],.4))
        self.assertIsNone(extend(box(0,0,10,.1),[[(1,.05),(9,.05)]],.4))

    def test_path_direction_is_preserved(self):
        fill,_=extend(box(0,0,10,10),[[(9.46,5),(.54,5)]],.4)
        self.assertGreater(fill[0][0][0],fill[0][-1][0])

    def test_no_partial_path_drop_if_one_path_cannot_be_extended(self):
        self.assertIsNone(extend(box(0,0,10,10),[[(.54,5),(9.46,5)],[(4,4),(6,4)]],.4))
        self.assertIsNone(extend(box(0,0,10,10),[],.4))

    def test_cancellation_is_propagated(self):
        def stop():raise InterruptedError()
        with self.assertRaises(InterruptedError):extend(box(0,0,10,10),[[(1,5),(9,5)]],.4,stop)


class PrintedWallAnchors(unittest.TestCase):
    def test_same_layer_material_gets_no_height_or_45_degree_expansion(self):
        ink=box(-1,-1,0,1).union(box(1,-1,2,1))
        with self.assertRaises(CatalogError):g.supported([[(.1,0),(.9,0)]],Polygon(),.2,same_layer=ink)
        self.assertGreater(g.supported([[(-.1,0),(1.1,0)]],Polygon(),.2,same_layer=ink),.9)
        with self.assertRaises(CatalogError):g.supported([[(0,0),(1,0)]],Polygon(),.2,same_layer=Polygon())

    def test_bridge_limits_and_curved_free_paths_still_apply(self):
        ink=box(-1,-1,0,1).union(box(20,-1,21,1))
        with self.assertRaisesRegex(CatalogError,'15mm'):
            g.supported([[(-.1,0),(20.1,0)]],Polygon(),.2,same_layer=ink)
        with self.assertRaisesRegex(CatalogError,'gekruemmte'):
            g.supported([[(-.1,0),(10,2),(20.1,0)]],Polygon(),.2,same_layer=ink)

    def test_tail_fix_uses_real_already_supported_walls_without_changing_them(self):
        shape=box(0,0,12,8);width=.432
        walls=[list(shape.buffer(-width/2,join_style=2).exterior.coords)]
        core=shape.buffer(-1.35*width,join_style=2);old=g.hatch(core,width,False)
        previous=shape.difference(box(0,2,1,6)).difference(box(11,2,12,6))
        before=deepcopy((walls,old));self.assertGreater(g.supported(walls,previous,.2),3.)
        with patch.object(hatch,'ANGLES',()):
            fill,bridge,receipt=hatch.anchored(shape,walls,old,previous,.2,width)
        self.assertTrue(receipt['already_printed_wall_anchors']);self.assertGreater(bridge,3.)
        self.assertEqual((walls,old),before);self.assertEqual(len(fill),len(old))
        with self.assertRaises(CatalogError):g.supported(fill,previous,.2)
        self.assertEqual(bridge,max(g.supported(walls,previous,.2),g.supported(fill,previous,.2,same_layer=deposited(walls,width))))

    def test_future_fill_must_never_support_the_wall_first(self):
        shape=box(0,0,12,8);width=.432
        walls=[list(shape.buffer(-width/2,join_style=2).exterior.coords)]
        old=g.hatch(shape.buffer(-1.35*width,join_style=2),width,False)
        with patch('r2_bricks_hatch_tails.extend',side_effect=AssertionError('must not reach tail search')):
            with self.assertRaises(CatalogError):hatch.anchored(shape,walls,old,Polygon(),.2,width)

    def test_obsolete_head_demand_needs_no_fictional_support_after_final_proof(self):
        from test_release49_bricks_gcode import prism
        shape=box(0,0,12,8);width=.432;core=shape.buffer(-1.35*width,join_style=2)
        hp=g.hatch(core,width,False)[1][0];vp=g.hatch(core,width,True)[1][0]
        lower=shape.difference(box(11,hp[1]-.5,12,hp[1]+.5)).difference(box(vp[0]-.5,7,vp[0]+.5,8))
        mesh=prism(lower,0,2)+prism(shape,2,3);before=deepcopy(mesh)
        p=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertEqual(mesh,before);self.assertTrue(p['support']['pruned_unprintable_components'])
        self.assertTrue(p['support']['source_hatch_changes'])
        self.assertFalse(p['layers'][10]['on_support']);self.assertGreater(p['layers'][10]['bridge_mm'],0.)
        self.assertFalse(p['support']['used']);self.assertEqual(p['support']['moves'],0)
        self.assertTrue(all(not l['support_walls'] and not l['support_fill'] for l in p['layers']))

    def test_empty_previous_and_no_real_head_cannot_make_a_floating_wall_valid(self):
        shape=box(0,0,12,8);width=.432
        walls=[list(shape.buffer(-width/2,join_style=2).exterior.coords)]
        with self.assertRaises(CatalogError):hatch.anchored(shape,walls,[],Polygon(),.2,width)

    def test_emitter_contract_is_wall_before_fill_even_for_manual_color_paths(self):
        import inspect
        text=inspect.getsource(g._build_batch)
        self.assertIn("[('walls','WALL-OUTER'),('fill','INFILL-SOLID')]",text)
        self.assertIn("layer.get('color_'+key)",text)


if __name__=='__main__':unittest.main()
