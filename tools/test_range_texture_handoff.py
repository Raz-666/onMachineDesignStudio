#!/usr/bin/env python3
"""Range/texture input handoff through the real macro parser and generators."""
import tempfile
import unittest
from pathlib import Path

from test_release43_flow_sd import Rig
import r2_postproc as pp
import r2_texture as texture

class Handoff(unittest.TestCase):
    def test_range_uses_selected_path_and_keeps_user_values_despite_stale_preview(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d); r.register('G4',lambda c:None)
            r.p['gcode_macro _STATE'].update(mode='idle',total_layers=4)
            sv=r.p['save_variables']['variables']; sv['preview_file']='Geometry/vase.gcode'
            r.cmd('SET_LAYER_RANGE START=338 END=407 FLOOR=7 TOP=6 BRIM=3 FLOOR_SHAPE=1 FLOOR_FILL=0 TOP_SHAPE=0 TOP_FILL=1 FLOOR_HOLE=10 TOP_HOLE=12')
            self.assertEqual(('Geometry/vase.gcode',338,407,7,6,3,1,0,0,1,10.,12.),
                tuple(sv[k] for k in ('range_src','range_start','range_end','range_floor','range_top','range_brim',
                                      'range_floor_shape','range_floor_fill','range_top_shape','range_top_fill',
                                      'range_floor_hole','range_top_hole')))
    def test_range_rejects_unsafe_selected_name_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d); r.register('G4',lambda c:None)
            r.p['gcode_macro _STATE']['mode']='idle'
            sv=r.p['save_variables']['variables']; sv['preview_file']='bad;name.gcode'
            r.cmd('SET_LAYER_RANGE START=1 END=1')
            self.assertNotIn('range_nonce', sv)

    def test_blocks_submit_does_not_abort_after_nonce(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d); r.register('G4',lambda c:None)
            r.p['gcode_macro _STATE']['mode']='idle'
            sv=r.p['save_variables']['variables']; sv['preview_file']='part.gcode'
            r.cmd('GEN_BLOCKS X=3 Y=4 Z=5')
            self.assertEqual(1, sv['blocks_nonce'])

    def test_macro_accepts_single_layer_selection(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('G4',lambda c:None)
            r.p['gcode_macro _STATE']['mode']='idle'
            sv=r.p['save_variables']['variables'];sv['preview_file']='part.gcode'
            r.cmd('SET_LAYER_RANGE START=1 END=1 FLOOR=0 TOP=0')
            self.assertEqual((1,1,1),(sv['range_start'],sv['range_end'],sv['range_nonce']))

    def test_texture_explicit_subfolder_and_fuzzy_ignores_saved_map(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('G4',lambda c:None);r.p['gcode_macro _STATE']['mode']='idle'
            r.cmd('TEXTURE_APPLY MODE=FUZZY PATTERN=MAP FILE=Geometry/vase.gcode')
            sv=r.p['save_variables']['variables']
            self.assertEqual('Geometry/vase.gcode',sv['texture_file'])
            self.assertEqual(1,sv['texture_nonce'])
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=d)
            out,info=texture.apply_texture(src,out_dir=d,mode='FUZZY',bump_pattern='MAP')
            self.assertTrue(Path(out).is_file());self.assertGreater(info['shifted'],0)

    def test_preset_overrides_stale_map_and_preserves_zero_seed_through_watcher(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('G4',lambda c:None);r.register('NOTIFY',lambda c:None,extended=True)
            r.p['gcode_macro _STATE']['mode']='idle'
            sv=r.p['save_variables']['variables']
            sv.update(texture_pattern='MAP',texture_map='',img_pick_file='')
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=d)
            r.cmd('TEXTURE_APPLY FILE=source.gcode PRESET=BASKET SEED=0')
            self.assertEqual('BASKET',sv['texture_pattern']);self.assertEqual(0,sv['texture_seed'])
            self.assertEqual(1,sv['texture_nonce'])
            args=pp._texture_watch_params(sv,'',None)
            self.assertEqual(0,args['seed']);self.assertEqual('BASKET',args['bump_pattern'])
            output,info=texture.apply_texture(src,out_dir=d,**args)
            self.assertTrue(Path(output).is_file());self.assertEqual(0,info['seed'])
            self.assertEqual('BASKET',info['pattern'])

    def test_explicit_map_still_requires_an_image_even_with_preset(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('G4',lambda c:None);r.register('NOTIFY',lambda c:None,extended=True)
            r.p['gcode_macro _STATE']['mode']='idle'
            sv=r.p['save_variables']['variables'];sv.update(texture_pattern='GRID',texture_map='',img_pick_file='')
            r.cmd('TEXTURE_APPLY FILE=source.gcode PRESET=BASKET PATTERN=MAP')
            self.assertNotIn('texture_nonce',sv)

    def test_single_wall_texture_honors_requested_direction_and_amplitude(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(height=3,walls=1,base=3,out_dir=d)
            _,out=texture.apply_texture(src,out_dir=d,mode='BUMPS',direction='OUT',bump_amp=1.1)
            self.assertEqual('OUT',out['direction'])
            self.assertAlmostEqual(1.1,out['amp'])

if __name__=='__main__':unittest.main(verbosity=2)
