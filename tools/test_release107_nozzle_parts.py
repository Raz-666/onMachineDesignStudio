#!/usr/bin/env python3
"""Targeted .105 nozzle, emitted occupancy geometry and disguised-upload contracts."""
import io
import math
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from shapely.geometry import LineString,box
from shapely.ops import unary_union
from r2_nozzle import print_profile
import r2_blocks_print as blocks
import r2_part_uploads as uploads
import r2_bricks_gcode as bricks
from test_release46_tools import fixture,moves
from test_release49_bricks_gcode import settings,prism,source,basket,extrusion
from test_release40_catalogues import config,render,macro_printer

ROOT=Path(__file__).resolve().parents[1]


class NozzleParts(unittest.TestCase):
    def test_profiles_all_requested_sizes_and_legacy_03(self):
        for n,h in ((.2,.12),(.3,.2),(.4,.2),(.6,.2)):
            p=print_profile(n);self.assertAlmostEqual(p['width'],1.08*n);self.assertEqual(p['layer_h'],h)
            bricks.validate_settings(**(settings()|dict(nozzle=n,layer_h=h,orientation='ORIGINAL',support_mode='OFF')))

    def test_invalid_types_and_layer_fail_before_source_io(self):
        for n in (True,False,'0.2',None,math.nan,math.inf,.19,1.01):
            with self.subTest(n=n),patch.object(blocks.GCodeBlockConverter,'scanne_bloecke') as scan:
                with self.assertRaises(ValueError):blocks.make_print('missing','unused',nozzle=n)
                scan.assert_not_called()
        for h in (.2,.16001,math.nan,True):
            with self.assertRaises(ValueError):print_profile(.2,h)

    def test_real_bricks_gcode_for_each_nozzle_preserves_hole(self):
        shape=box(0,0,8,8).difference(box(3,3,5,5))
        for n,h in ((.2,.12),(.4,.2),(.6,.2)):
            with self.subTest(n=n),tempfile.TemporaryDirectory() as d:
                paths=bricks.build(source(prism(shape,z1=.6)),basket(),d,**(settings()|dict(nozzle=n,layer_h=h)))
                text=Path(paths[0]).read_text();body=list(extrusion(text));self.assertTrue(body)
                self.assertIn('NOZZLE=%g'%n,text)
                # Determine translated source independently from actual object bbox.
                wall=[m for m in body if m['kind']=='WALL-OUTER'];xs=[p[0] for m in wall for p in (m['a'],m['b'])];ys=[p[1] for m in wall for p in (m['a'],m['b'])]
                ox=min(xs)-n*1.08/2;oy=min(ys)-n*1.08/2
                allowed=box(ox,oy,ox+8,oy+8).difference(box(ox+3,oy+3,ox+5,oy+5)).buffer(.002)
                for m in body:
                    if m['kind']!='BRIM':self.assertTrue(allowed.covers(LineString([m['a'],m['b']])))

    def build_blocks(self,d,cells,nozzle=.4,**kw):
        src=Path(d)/'source.gcode';fixture(src)
        def scan(converter,tick=lambda:None):converter.source_sha256='a'*64;tick();return cells
        with patch.object(blocks.GCodeBlockConverter,'scanne_bloecke',scan):
            return blocks.make_print(src,Path(d)/'out',nozzle=nozzle,**kw)

    def test_blocks_emitted_beads_stay_inside_ring_at_all_sizes(self):
        cells={(x,y,0) for x in range(3) for y in range(3) if (x,y)!=(1,1)}
        for n in (.2,.4,.6):
            with self.subTest(n=n),tempfile.TemporaryDirectory() as d:
                p,info=self.build_blocks(d,cells,n,x=1,y=1,z=1)
                self.assertAlmostEqual(info['line_width'],n*1.08)
                # Model is centered in 220x220. Compare complete segments AND
                # bead radius with an independent union of occupied cell boxes.
                allowed=unary_union([box(108.5+x,108.5+y,109.5+x,109.5+y) for x,y,z in cells]).buffer(.001)
                body=[m for m in moves(Path(p).read_text()) if m['feature']!='BRIM'];self.assertTrue(body)
                for m in body:
                    line=LineString([m['p'],m['q']]);self.assertTrue(allowed.covers(line.buffer(n*1.08/2,cap_style=2)))
                    expected=math.dist(m['p'],m['q'])*info['layer_h']*n*1.08/(math.pi*(1.75/2)**2)
                    self.assertAlmostEqual(m['e'],expected,delta=.00005)

    def test_nested_island_is_not_subtracted_with_surrounding_hole(self):
        cells={(x,y,0) for x in range(7) for y in range(7) if x in (0,6) or y in (0,6)}|{(3,3,0)}
        with tempfile.TemporaryDirectory() as d:
            p,_=self.build_blocks(d,cells,x=1,y=1,z=1)
            self.assertTrue(any(109.5<m['p'][0]<110.5 and 109.5<m['p'][1]<110.5 for m in moves(Path(p).read_text()) if m['feature']!='BRIM'))

    def test_z_band_boundaries_and_header_equal_emitted_height(self):
        with tempfile.TemporaryDirectory() as d:
            p,info=self.build_blocks(d,{(0,0,0),(0,0,1)},.2,z=1.1)
            zs={m['z'] for m in moves(Path(p).read_text())}
            self.assertIn(1.1,zs);self.assertAlmostEqual(max(zs),2.2)
            self.assertAlmostEqual(info['layer_h'],.11);self.assertEqual(len(zs),20)
            self.assertIn('LAYER_HEIGHT=0.11000000',Path(p).read_text())

    def test_unsupported_budget_and_cancel_never_publish_partial(self):
        for mode in ('unsupported','budget','cancel'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as d:
                cells={(0,0,0),(1,0,1)} if mode=='unsupported' else {(0,0,0)}
                def stop():raise InterruptedError('cancel')
                with patch.object(blocks,'MAX_MOVES',1 if mode=='budget' else 1000000):
                    with self.assertRaises((ValueError,InterruptedError)):
                        self.build_blocks(d,cells,tick=stop if mode=='cancel' else lambda:None)
                self.assertFalse(list((Path(d)/'out').rglob('*.gcode')))
                self.assertFalse(list((Path(d)/'out').rglob('*.tmp')))

    def test_chain_propagates_nozzle_not_hardcoded_04(self):
        import toolchain_steps as chain
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'src.gcode';fixture(src)
            out=Path(d)/'done.gcode'
            with patch('r2_blocks_print.make_print',wraps=blocks.make_print) as make:
                chain.system_step_runner('blocks',{},bed=(0,0,220,220),nozzle=.2)({},str(src),str(out))
            self.assertEqual(make.call_args.kwargs['nozzle'],.2);self.assertIn('NOZZLE=0.2',out.read_text())
        self.assertIn('bed=_bed259, nozzle=_chain_nozzle259)',(ROOT/'tools/r2_postproc.py').read_text())
        self.assertIn('R2_POSTPROC_COMPAT_SHIM = 1',(ROOT/'tools/r2_postproc_next.py').read_text())

    def test_host_config_includes_no_fallback_and_no_stale_cache(self):
        from r2_nozzle import configured_nozzle
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'gcodes').mkdir();(root/'config').mkdir()
            p=root/'config'/'printer.cfg'
            with self.assertRaises(FileNotFoundError):configured_nozzle(root/'gcodes')
            p.write_text('[include extruder.cfg]\n')
            extruder=root/'config'/'extruder.cfg'
            extruder.write_text('[extruder]\nnozzle_diameter: 0.2\n')
            self.assertEqual(configured_nozzle(root/'gcodes'),.2)
            extruder.write_text('[extruder]\nnozzle_diameter: 0.6\n')
            self.assertEqual(configured_nozzle(root/'gcodes'),.6)
            extruder.write_text('[extruder]\nnozzle_diameter: nan\n')
            with self.assertRaises(ValueError):configured_nozzle(root/'gcodes')

    def test_lcd_guidance_is_visible_and_does_not_fake_nozzle_swap(self):
        sections=config('menus/lcd_menues.cfg');p=macro_printer();p['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.2)))
        for parent in ('__main __gen __bricks','__main __gen __bricks __botanicals','__main __gen __bricks __online __jobs','__main __preprint __mods __blocks'):
            self.assertIn('0.2mm',sections['menu '+parent+' __nozzle_fine']['name'])
            self.assertEqual(sections['menu '+parent+' __nozzle_actual']['gcode'],'PARTS_NOZZLE_INFO')
            self.assertEqual(render(sections['menu '+parent+' __nozzle_actual']['name'],p),'Duese: 0.20mm (cfg)')
        text=render(config('macros/19_bricks.cfg')['gcode_macro PARTS_NOZZLE_INFO']['gcode'],p)
        self.assertIn('M117 Duese 0.2mm pruefen',text);self.assertNotIn('SAVE_VARIABLE',text);self.assertNotIn('SET_GCODE',text)

    def test_catalog_default_layer_tracks_nozzle_and_invalid_explicit_layer_rejected(self):
        p=macro_printer();p['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.2,filament_diameter=1.75),printer=dict(max_velocity=120,max_accel=1500)))
        p['gcode_macro _R2_CONFIG']=dict(bed_min_x=0,bed_min_y=0,bed_max_x=220,bed_max_y=220)
        p['toolhead']=dict(axis_minimum=dict(x=0,y=0),axis_maximum=dict(x=220,y=220,z=250),max_velocity=120,max_accel=1500)
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode']
        text=render(macro,p,dict(CONFIRM='1'));self.assertIn("'layer_h': 0.12",text)
        p['save_variables']['variables']['catalog_gcode_layer']=.2
        with self.assertRaisesRegex(ValueError,'Duese/Schicht'):render(macro,p,dict(CONFIRM='1'))

    def test_upload_binary_magic_not_filename_and_unchanged_source(self):
        raw=b'fixture'.ljust(80,b'\0')+struct.pack('<I',1)+struct.pack('<12fH',0,0,1,0,0,0,1,0,0,0,1,0,0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'part.stl.png';p.write_bytes(raw);r=uploads.inspect_upload(p)
            self.assertEqual(r['format'],'binary-stl');self.assertEqual(p.read_bytes(),raw);self.assertFalse(r['print_ready'])
            with self.assertRaises(ValueError):uploads.read_mesh(raw[:-1])

    def test_zip_disguised_png_rejects_paths_duplicates_and_expansion(self):
        for names in (['../bad.stl'],['same.stl','same.stl'],['folder/file.stl']):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'archive.png'
                with zipfile.ZipFile(p,'w') as z:
                    for name in names:z.writestr(name,b'not STL')
                with self.assertRaises(ValueError):uploads.inspect_upload(p)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive.png'
            with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_DEFLATED) as z:z.writestr('large.stl',b'0'*5000)
            self.assertLess(p.stat().st_size,1000)
            with patch.object(uploads,'MAX_BYTES',1000),self.assertRaisesRegex(ValueError,'expanded-byte'):uploads.inspect_upload(p)

    def test_inventory_query_counts_dependence_not_completion(self):
        from botanicals_dependencies import dependencies
        data=dependencies(ROOT/'docs-notes/verification-26.63-work/all-61-inventory-requests.json',['32607','93061'])
        self.assertEqual(data['catalogue_sets'],61);self.assertEqual(data['inventories_available'],48)
        self.assertEqual(data['dependent_set_count'],20);self.assertEqual(data['per_part']['93061']['sets'],3)
        self.assertFalse(data['print_readiness_inferred']);self.assertEqual(len(data['inventory_missing']),13)

    def test_valid_zip_keeps_variants_and_does_not_extract(self):
        raw=b'fixture'.ljust(80,b'\0')+struct.pack('<I',1)+struct.pack('<12fH',0,0,1,0,0,0,1,0,0,0,1,0,0)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'minifig.zip.png'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('part_lp.stl',raw);z.writestr('part_hp.stl',raw);z.writestr('guide.pdf',b'%PDF-1.4')
            report=uploads.inspect_upload(p)
            self.assertEqual(len(report['members']),3);self.assertFalse(report['assembly_verified'])
            self.assertEqual(list(Path(d).iterdir()),[p])

    def test_ascii_stl_is_not_rounded_to_float32(self):
        raw=b'solid x\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1.123456789 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid x\n'
        mesh,kind=uploads.read_mesh(raw);self.assertEqual(kind,'ascii-stl');self.assertEqual(mesh[0][1][0],1.123456789)
        self.assertEqual(uploads.audit_stl(raw)['audit']['topology'],'exact parsed ASCII coordinates, no float32 conversion')


if __name__=='__main__':unittest.main(verbosity=2)
