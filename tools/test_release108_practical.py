#!/usr/bin/env python3
"""Targeted practical production contracts; real uploaded slicing is separate."""
import ast
from copy import deepcopy
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import r2_practical as p
from r2_catalog import CatalogError, Store
import r2_catalog_service as service
from test_release40_catalogues import config, render, FakeHTTP
from test_release53_bricks_printing import UIContracts
from test_release49_bricks_gcode import settings


class PracticalContracts(unittest.TestCase):
    def test_uploaded_sources_actual_hashes_and_scale(self):
        for ident,(_,digest) in p.SOURCES.items():
            mesh,provenance=p.source_mesh(None,dict(id=ident),lambda:None)
            self.assertEqual(provenance['sha256'],digest)
            _,size,pose=p.orient(mesh,'ORIGINAL')
            lo,hi=p.bounds(mesh)
            self.assertEqual(size,[hi[i]-lo[i] for i in range(3)])
            self.assertEqual(pose,'ORIGINAL')
            self.assertTrue(provenance['not_authenticated_ldraw_original'])

    def test_profile_explicit_holes_and_supports_for_three_nozzles(self):
        for n,h in ((.2,.12),(.4,.2),(.6,.2)):
            cfg=p.cura_settings(dict(settings(),nozzle=n,layer_h=h))
            self.assertEqual(cfg['machine_nozzle_size'],n)
            self.assertEqual(cfg['wall_line_width'],n*1.08)
            self.assertEqual(cfg['layer_height'],h)
            self.assertTrue(cfg['support_enable'])
            self.assertFalse(cfg['meshfix_union_all_remove_holes'])
            self.assertEqual(cfg['hole_xy_offset'],0)
            self.assertFalse(cfg['center_object'])
            self.assertTrue(cfg['relative_extrusion'])

    def test_material_profiles_and_print_start_are_not_silently_pla(self):
        for material in ('PLA', 'PETG', 'ABS', 'ASA', 'TPU'):
            cfg=p.cura_settings(dict(settings(),material=material))
            self.assertGreater(cfg['material_print_temperature'], 0)
            if material in ('PETG','TPU'):
                self.assertEqual(cfg['support_top_distance'], .4)
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);raw,items=self.fixture(root);out=root/'part.gcode'
                p.wrap_gcode(raw,out,dict(settings(),material=material),items)
                self.assertIn('PRINT_START MATERIAL='+material, out.read_text())

    def test_engine_setup_does_not_accept_unpinned_tarball(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d):
            bad=Path(d)/'bad.tgz';bad.write_bytes(b'not an engine')
            with self.assertRaisesRegex(CatalogError,'checksum'):p.install_engine(bad)
            self.assertFalse((Path(d)/'engine.json').exists())
            with self.assertRaisesRegex(CatalogError,'setup'):p.checked_engine()

    def test_minifig_family_is_nine_pieces_not_fifteen_variants(self):
        rows=p.minifig_rows()
        self.assertEqual(sum(r['quantity'] for r in rows),9)
        self.assertEqual(len(rows),8)
        self.assertEqual(sum(r['quantity'] for r in rows if r['local_minifig']=='983_lp_fixed.stl'),2)
        self.assertFalse(any('_hp_' in r['local_minifig'] or '_v2' in r['local_minifig'] for r in rows))

    def test_minifig_zip_duplicate_variant_refused_no_extraction(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,R2_PRACTICAL_HOME=d):
            path=Path(d)/'input.zip'
            with zipfile.ZipFile(path,'w') as z:
                z.writestr(p.MINIFIG[0],b'not stl');z.writestr('other/'+p.MINIFIG[0],b'not stl')
            with self.assertRaisesRegex(CatalogError,'ambiguous'):p.import_minifig(path)
            self.assertEqual(list(Path(d).iterdir()),[path])

    def fixture(self,root,move='G1 F600 X12 Y12 E.01'):
        raw=root/'raw';raw.write_text(';LAYER_COUNT:1\nM109 S205\nM82\nG90\nM83\n;LAYER:0\nG0 F600 X10 Y10 Z.2\n'+move+'\nM140 S0\nM82\nM400\n')
        items=[dict(placement=dict(x=6,y=6,width=20,height=20),reservation_mm=4)]
        return raw,items

    def test_real_gcode_scan_wraps_existing_print_lifecycle_no_slicer_heaters(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);raw,items=self.fixture(root);out=root/'part.gcode'
            info=p.wrap_gcode(raw,out,settings(),items);text=out.read_text()
            self.assertEqual(info['instances_with_extrusion'],1)
            self.assertEqual(info['extrusion_moves'],1)
            self.assertEqual(info['sha256'],p.sha(out.read_bytes()))
            self.assertIn('PRINT_START MATERIAL=PLA',text);self.assertTrue(text.endswith('PRINT_END\n'))
            for command in ('M109','M140','M82','G28'):self.assertNotIn(command,text)

    def test_actual_out_of_bed_or_overspeed_or_nonfinite_move_refused(self):
        for move in ('G1 F600 X221 Y12 E.01','G1 F999999 X12 Y12 E.01',
                     'G1 F600 X1e999 Y12 E.01','G1 Xnan Y12 E.01','G1 X12 Y12 E30','G28'):
            with self.subTest(move=move),tempfile.TemporaryDirectory() as d:
                root=Path(d);raw,items=self.fixture(root,move);out=root/'bad.gcode'
                with self.assertRaises(CatalogError):p.wrap_gcode(raw,out,settings(),items)
                self.assertFalse(out.exists())

    def test_no_quantity_success_from_empty_or_unextruded_instance(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);raw,items=self.fixture(root)
            items.append(dict(placement=dict(x=60,y=60,width=20,height=20),reservation_mm=4))
            with self.assertRaisesRegex(CatalogError,'Instanz'):p.wrap_gcode(raw,root/'bad.gcode',settings(),items)

    def test_build_cancel_does_not_publish_partial_gcode_or_replace_old(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);old=root/'BricksPractical/Praxis-V0001';old.mkdir(parents=True)
            (old/'old.gcode').write_bytes(b'old')
            def stop():raise InterruptedError('cancelled fixture')
            with patch.object(p,'checked_engine',return_value=root),self.assertRaises(InterruptedError):
                p.build(None,[dict(id='32607',quantity=2,color=2,data={})],root,tick=stop,**settings())
            self.assertEqual((old/'old.gcode').read_bytes(),b'old')
            self.assertEqual(list((root/'BricksPractical').glob('.praxis-*')),[])
            diag=list(root.rglob('failure.json'));self.assertEqual(len(diag),1)
            self.assertFalse(json.loads(diag[0].read_text())['actual_gcode_published'])
            self.assertEqual(list(diag[0].parent.glob('*.gcode')),[])

    def test_numeric_profile_validation_before_engine_or_source(self):
        for changes in (dict(nozzle=float('nan')),dict(layer_h=.3,nozzle=.2),dict(material='INVALID'),dict(filament=2.85)):
            with tempfile.TemporaryDirectory() as d,patch.object(p,'checked_engine') as engine:
                with self.assertRaises((ValueError,CatalogError)):p.build(None,[],d,**dict(settings(),**changes))
                engine.assert_not_called()

    def test_two_click_strict_practical_and_minifig_requests_are_distinct(self):
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode']
        for params,key,action in ((dict(ENGINE='PRACTICAL'),'cat_practical_'+'b'*64,'practical'),
                                  (dict(SOURCE='MINIFIG'),'cat_minifig_1','minifig')):
            printer=UIContracts().printer();params=dict(params,CONFIRM='1')
            first=render(macro,printer,params)
            self.assertIn('_GEN_ARM KEY='+key,first);self.assertNotIn('CATALOG_ACTION DOMAIN',first)
            request=ast.literal_eval(re.search(r'VARIABLE=gcode_arm VALUE="(.+)"',first)[1])
            printer['gcode_macro _CATALOG_UI']['gcode_arm']=request
            printer['gcode_macro _STATE']['gen_arm']=key
            second=render(macro,printer,params)
            self.assertIn('ACTION='+action,second);self.assertIn('COUNT=1',second)
            printer['save_variables']['variables']['figures_count']=2
            if action=='minifig':self.assertIn('_GEN_ARM KEY=cat_minifig_2',render(macro,printer,params))
            else:
                printer['gcode_macro _STATE']['gen_arm']='cat_bricks_gcode_'+'b'*64
                self.assertIn('_GEN_ARM',render(macro,printer,params))

    def test_minifig_service_multiplies_full_bom_does_not_mutate_basket(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');sent=[]
            try:
                with patch.object(p,'build',return_value=['one.gcode','manifest.json']) as build:
                    service.run_action(dict(catalog_action='minifig',catalog_count=2,catalog_gcode_request=repr(settings())),
                                       d,sent.append,store=store,http=FakeHTTP())
                    self.assertEqual(sum(r['quantity'] for r in build.call_args.args[1]),18)
                    self.assertEqual(store.basket('bricks'),[])
                    self.assertIn('pending VALUE=False',sent[-1])
            finally:store.close()

    def test_fifo_practical_ram_request_is_frozen_and_never_replayed(self):
        queued=[];state={};values=dict(catalog_nonce=1,catalog_action='practical')
        service.poll(state,values,'.',lambda *a,**k:queued.append((a,k)),lambda x:None)
        self.assertFalse(queued)
        values['catalog_nonce']=2
        service.poll(state,values,'.',lambda *a,**k:queued.append((a,k)),lambda x:None)
        self.assertEqual(queued[0][1]['ram_min'],500)
        values['catalog_action']='clear'
        with patch.object(service,'run_action',return_value=[]) as run:
            queued[0][0][2]();self.assertEqual(run.call_args.args[0]['catalog_action'],'practical')


if __name__=='__main__':unittest.main(verbosity=2)
