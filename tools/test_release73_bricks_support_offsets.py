#!/usr/bin/env python3
"""Invalid native support erosions: exact nesting, bounded retry, staged proof."""
import copy
import gzip
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from shapely import wkb
from shapely.geometry import box, Polygon, LineString
from r2_catalog import CatalogError
import r2_bricks_support_offsets as offsets
import r2_bricks_overlay_budget as budgets
import r2_bricks_support as support
import r2_bricks_gcode as gc
from test_release49_bricks_gcode import prism,source,basket,settings

FIXTURE=Path(__file__).resolve().parents[1]/'testfixtures/bricks_support_erosion_30093.json.gz'


def real_mask():
    data=json.loads(gzip.decompress(FIXTURE.read_bytes()))
    return wkb.loads(data['mask_wkb'],hex=True),data


class SupportInsetTests(unittest.TestCase):
    def test_native_valid_path_is_unchanged_and_no_ring_retry(self):
        shape=box(0,0,10,10).difference(box(4,4,6,6));width=.4
        expected=offsets._native_insets(shape,width);overlay=budgets.SupportOverlays()
        with patch.object(offsets,'_bounded_buffer',side_effect=AssertionError('retry')):
            result=offsets.insets(shape,width,overlay)
        self.assertEqual([p.wkb for p in result],[p.wkb for p in expected])
        self.assertFalse(overlay.offset_fallbacks)
        self.assertGreater(overlay.work,0)

    def test_empty_fill_core_is_legitimate_and_not_a_failed_contains_predicate(self):
        shape=box(0,0,.7,.7);overlay=budgets.SupportOverlays()
        with patch.object(offsets,'_bounded_buffer',side_effect=AssertionError('retry')):
            center,core=offsets.insets(shape,.4,overlay)
        self.assertFalse(center.is_empty);self.assertTrue(core.is_empty)
        self.assertFalse(overlay.offset_fallbacks)

    def test_real_source_mask_and_full_paths_remain_inside_unchanged_mask(self):
        shape,data=real_mask();before=shape.wkb;overlay=budgets.SupportOverlays()
        center,core=offsets.insets(shape,data['width'],overlay)
        self.assertTrue(shape.covers(center))
        self.assertTrue(core.is_empty or center.covers(core))
        walls,fill=support.paths_for(shape,data['width'],data['vertical'],overlays=overlay)
        self.assertTrue(walls);self.assertTrue(fill)
        for path in walls+fill:self.assertTrue(shape.covers(LineString(path)))
        self.assertEqual(before,shape.wkb)
        self.assertLessEqual(overlay.work,budgets.MAX_OVERLAY_WORK)
        for record in overlay.offset_fallbacks:
            self.assertTrue(record['exact_nested_containment'])
            self.assertFalse(record['source_mask_modified'])

    def test_real_native_bad_mask_is_rejected_not_accepted_as_extra_material(self):
        shape,data=real_mask();center,core=offsets._native_insets(shape,data['width'])
        overlay=budgets.SupportOverlays()
        valid=offsets._nested(shape,center,core,overlay)
        new_center,new_core=offsets.insets(shape,data['width'],overlay)
        if not valid:
            self.assertTrue(overlay.offset_fallbacks)
            self.assertTrue(shape.covers(new_center));self.assertTrue(new_center.covers(new_core))
        else:
            self.assertEqual((center.wkb,core.wkb),(new_center.wkb,new_core.wkb))

    def test_invalid_native_result_is_recomputed_not_clipped(self):
        shape=box(0,0,10,10).difference(box(4,4,6,6));width=.4
        expected=offsets._native_insets(shape,width);overlay=budgets.SupportOverlays()
        foreign=box(20,20,21,21)
        with patch.object(offsets,'_native_insets',return_value=(foreign,foreign)):
            result=offsets.insets(shape,width,overlay)
        self.assertTrue(all(a.equals(b) for a,b in zip(result,expected)))
        self.assertEqual(len(overlay.offset_fallbacks),1)
        self.assertTrue(overlay.offset_fallbacks[0]['discarded_native_result_not_clipped'])
        self.assertEqual(overlay.offset_fallbacks[0]['holes'],1)

    def test_second_invalid_result_does_not_get_another_retry_or_clip(self):
        shape=box(0,0,10,10);foreign=box(20,20,21,21);overlay=budgets.SupportOverlays()
        with patch.object(offsets,'_native_insets',return_value=(foreign,foreign)),patch.object(offsets,'_bounded_buffer',return_value=foreign):
            with self.assertRaisesRegex(CatalogError,'ausserhalb Originalmaske'):
                offsets.insets(shape,.4,overlay)
        self.assertFalse(overlay.offset_fallbacks)

    def test_budget_is_shared_and_failed_retry_work_is_not_reset(self):
        shape=box(0,0,10,10);foreign=box(20,20,21,21);overlay=budgets.SupportOverlays()
        overlay.work=budgets.MAX_OVERLAY_WORK-25;before=overlay.work
        with patch.object(offsets,'_native_insets',return_value=(foreign,foreign)):
            with self.assertRaisesRegex(CatalogError,'budget'):offsets.insets(shape,.4,overlay)
        self.assertGreaterEqual(overlay.work,before);self.assertFalse(overlay.offset_fallbacks)

    def test_original_pair_result_component_and_input_limits_stay_enforced(self):
        shape=box(0,0,10,10);foreign=box(20,20,21,21)
        for name in ['MAX_PAIR_COORDINATES','MAX_RESULT_COORDINATES','MAX_COMPONENTS','MAX_STORED_COORDINATES']:
            with self.subTest(limit=name),patch.object(budgets,name,0),patch.object(offsets,'_native_insets',return_value=(foreign,foreign)):
                with self.assertRaisesRegex(CatalogError,'budget'):
                    offsets.insets(shape,.4,budgets.SupportOverlays())

    def test_invalid_mask_or_width_is_not_repaired(self):
        for width in [0,-.1,float('nan'),float('inf'),3,'0.4',True,None]:
            with self.subTest(width=width),self.assertRaises(CatalogError):
                offsets.insets(box(0,0,10,10),width,budgets.SupportOverlays())
        invalid=Polygon([(0,0),(4,4),(0,4),(4,0)])
        with self.assertRaisesRegex(CatalogError,'Ausgangsmaske'):
            offsets.insets(invalid,.4,budgets.SupportOverlays())

    def test_cancellation_escapes_before_native_geometry_and_during_retry(self):
        def stop():raise InterruptedError('cancel')
        with patch.object(offsets,'_native_insets',side_effect=AssertionError('native')):
            with self.assertRaises(InterruptedError):offsets.insets(box(0,0,10,10),.4,budgets.SupportOverlays(stop))
        calls=0
        def later():
            nonlocal calls
            calls+=1
            if calls>=4:raise InterruptedError('cancel retry')
        foreign=box(20,20,21,21)
        with patch.object(offsets,'_native_insets',return_value=(foreign,foreign)):
            with self.assertRaises(InterruptedError):offsets.insets(box(0,0,10,10),.4,budgets.SupportOverlays(later))

    def test_mask_with_holes_is_not_filled_and_disjoint_pieces_are_not_discarded(self):
        shape=box(0,0,10,10).difference(box(3,3,7,7)).union(box(20,0,24,4))
        foreign=box(40,40,41,41)
        with patch.object(offsets,'_native_insets',return_value=(foreign,foreign)):
            center,core=offsets.insets(shape,.4,budgets.SupportOverlays())
        self.assertEqual(len(center.geoms),2);self.assertEqual(len(core.geoms),2)
        self.assertFalse(center.covers(box(4,4,6,6)))
        self.assertTrue(shape.covers(center));self.assertTrue(center.covers(core))


class MandatoryStagedProof(unittest.TestCase):
    def test_new_offset_path_requires_independent_actual_bytes_before_publication(self):
        mesh=prism(box(0,0,6,6),0,1);original=gc.plan
        def flagged(*args,**kwargs):
            plan=original(*args,**kwargs)
            plan['support']={'support_overlay_budget':{'factored_inward_offsets':1}}
            return plan
        with tempfile.TemporaryDirectory()as tmp:
            with patch.object(gc,'plan',side_effect=flagged),patch('r2_bricks_source_check.verify_plate',side_effect=CatalogError('independent audit rejected'))as audit:
                with self.assertRaises(CatalogError):gc.build(source(mesh),basket(1),tmp,**settings())
            self.assertTrue(audit.called)
            self.assertFalse(list(Path(tmp).rglob('*.gcode')))
            self.assertFalse(list(Path(tmp).rglob('manifest.json')))

    def test_cancellation_in_staged_proof_cannot_publish(self):
        mesh=prism(box(0,0,6,6),0,1);original=gc.plan
        def flagged(*args,**kwargs):
            plan=original(*args,**kwargs)
            plan['support']={'support_overlay_budget':{'factored_inward_offsets':1}}
            return plan
        with tempfile.TemporaryDirectory()as tmp:
            with patch.object(gc,'plan',side_effect=flagged),patch('r2_bricks_source_check.verify_plate',side_effect=InterruptedError('cancel')):
                with self.assertRaises(InterruptedError):gc.build(source(mesh),basket(1),tmp,**settings())
            self.assertFalse(list(Path(tmp).rglob('*.gcode')))


if __name__=='__main__':unittest.main(verbosity=2)
