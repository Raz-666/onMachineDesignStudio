#!/usr/bin/env python3
"""Bed-support paths tested from actual emitted bytes; no printer actions."""
from copy import deepcopy
import ast
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from shapely.geometry import box,LineString,Polygon
from shapely.ops import unary_union
import r2_bricks_gcode as g
import r2_bricks_support as s
import r2_bricks_orientation as o
import r2_catalog_service as service
from r2_catalog import CatalogError,Store
from test_release49_bricks_gcode import prism,source,basket,settings,extrusion
from test_release40_catalogues import config,render,macro_printer


def cantilever():
    return prism(box(0,0,4,8),0,2)+prism(box(0,0,12,8),2,3)


class SupportTests(unittest.TestCase):
    def test_opt_in_only_source_immutable_exact_air_gap_and_bed_columns(self):
        mesh=cantilever();before=deepcopy(mesh)
        with self.assertRaises(CatalogError):g.plan(mesh,.2,.4)
        p=g.plan(mesh,.2,.4,support_mode='BED')
        self.assertEqual(mesh,before);self.assertTrue(p['support']['used'])
        request=p['support']['requests'][0]
        self.assertEqual(request['part_layer'],11)
        self.assertEqual(request['support_last_layer'],9)
        self.assertAlmostEqual((request['part_layer']-1-request['support_last_layer'])*p['layer_h'],request['z_gap_mm'])
        for n,layer in enumerate(p['layers']):
            self.assertNotIn('_shape',layer)
            paths=layer['support_walls']+layer['support_fill']
            if n<9:self.assertTrue(paths)
            else:self.assertFalse(paths)
            for path in paths:
                bead=LineString(path).buffer(p['width']/2,cap_style=2,join_style=2)
                self.assertLess(bead.intersection(box(0,0,4.431,8)).area,1e-5)
                self.assertLess(bead.difference(box(0,0,12,8).buffer(.001)).area,1e-5)

    def test_support_not_added_to_already_printable_cube(self):
        mesh=prism(box(0,0,8,8))
        a=g.plan(mesh,.2,.4);b=g.plan(mesh,.2,.4,support_mode='BED')
        self.assertFalse(b['support']['used']);self.assertEqual(a['layers'],b['layers'])
        self.assertEqual(a['moves'],b['moves'])

    def test_on_model_columns_and_insufficient_z_gap_fail(self):
        # Wide floor obstructs every column: must not silently support on model.
        mesh=prism(box(0,0,12,8),0,.4)+prism(box(0,0,4,8),.4,2)+prism(box(0,0,12,8),2,3)
        with self.assertRaises(CatalogError):g.plan(mesh,.2,.4,support_mode='BED')
        low=prism(box(0,0,4,8),0,.2)+prism(box(0,0,12,8),.2,1)
        with self.assertRaises(CatalogError):g.plan(low,.2,.4,support_mode='BED')

    def test_actual_deposit_not_ideal_mask_required(self):
        with patch.object(s,'deposited',return_value=Polygon()):
            with self.assertRaises(CatalogError):g.plan(cantilever(),.2,.4,support_mode='BED')

    def test_area_moves_layer_height_and_invalid_mode_fail_closed(self):
        for kw in ({'support_mode':'TREE'},{'support_mode':'BED','layer_h':.3}):
            args=dict(layer_h=.2,nozzle=.4)|kw
            with self.assertRaises(CatalogError):g.plan(cantilever(),**args)
        with patch.object(s,'MAX_SUPPORT_AREA_MM2',1):
            with self.assertRaises(CatalogError):g.plan(cantilever(),.2,.4,support_mode='BED')
        with patch.object(s,'MAX_SUPPORT_LAYER_UPDATES',1):
            with self.assertRaises(CatalogError):g.plan(cantilever(),.2,.4,support_mode='BED')
        with patch.object(g,'MAX_MOVES',300):
            with self.assertRaises(CatalogError):g.plan(cantilever(),.2,.4,support_mode='BED')

    def test_source_caps_and_details_still_validated(self):
        for mesh in (cantilever()[1:],prism(box(0,0,.1,8))):
            with self.assertRaises(CatalogError):g.plan(mesh,.2,.4,support_mode='BED')

    def test_cancel_during_support_generation_propagates(self):
        class Stop(Exception):pass
        def cancel():raise Stop()
        with patch.object(s,'paths_for',side_effect=Stop):
            with self.assertRaises(Stop):g.plan(cantilever(),.2,.4,support_mode='BED')
        with self.assertRaises(Stop):g.plan(cantilever(),.2,.4,support_mode='BED',tick=cancel)

    def test_auto_prefers_pose_without_support_and_keeps_explicit_pose(self):
        args=dict(layer_h=.2,nozzle=.4,bed=[0,0,220,220],max_z=250,material='PLA',support_mode='BED')
        p,pose=o.choose(cantilever(),mode='AUTO',**args)
        self.assertFalse(p['support']['used'])
        p,pose=o.choose(cantilever(),mode='ORIGINAL',**args)
        self.assertTrue(p['support']['used']);self.assertEqual(pose['selected'],'ORIGINAL')
        with self.assertRaises(CatalogError):o.choose(cantilever(),mode='ORIGINAL',**(args|dict(max_moves=300)))

    def test_real_gcode_two_copies_support_clearance_z_brim_speed_and_source(self):
        with tempfile.TemporaryDirectory() as d:
            rows=basket(2);before=deepcopy(rows)
            files=g.build(source(cantilever()),rows,d,**settings(),support_mode='BED')
            self.assertEqual(rows,before)
            report=json.loads(Path(files[-1]).read_text());text=Path(files[0]).read_text()
            self.assertEqual(report['settings']['support_mode'],'BED')
            self.assertFalse(report['autostart']);self.assertFalse(report['physical_fit_verified'])
            self.assertIn('FS_SUPPORT=20',text)
            moves=list(extrusion(text));instances=report['plates'][0]['instances']
            self.assertEqual(len(instances),2)
            for inst in instances:
                pose=inst['source_to_bed'];matrix=pose['matrix'];shift=pose['translation_mm']
                def inv(p,z):
                    v=[a-b for a,b in zip((*p,z),shift)]
                    return tuple(sum(matrix[j][i]*v[j] for j in range(3)) for i in range(3))
                supported=[];brim=[];part=[]
                for move in moves:
                    if move['obj']!=inst['name']:continue
                    a,b=[inv(q,move['z']) for q in (move['a'],move['b'])]
                    line=LineString([a[:2],b[:2]])
                    if move['kind']=='SUPPORT':
                        supported.append(move)
                        bead=line.buffer(.216,cap_style=2,join_style=2)
                        self.assertLess(bead.intersection(box(0,0,4.430,8)).area,.001)
                        self.assertLess(bead.difference(box(-.002,-.002,12.002,8.002)).area,.001)
                        self.assertLessEqual(move['feed'],1200)
                    elif move['kind']=='BRIM':brim.append(move)
                    else:
                        part.append(move)
                        shape=box(0,0,4,8) if a[2]-.1<2 else box(0,0,12,8)
                        self.assertLess(line.difference(shape.buffer(.002)).length,.002)
                    if move['z']<=.2001:self.assertLessEqual(move['feed'],1200)
                self.assertTrue(supported and brim and part)
                self.assertEqual(sorted({v['z'] for v in supported}),[round(.2*i,3) for i in range(1,10)])
                self.assertAlmostEqual(min(v['z'] for v in part if v['kind']=='BRIDGE'),2.2)
            self.assertEqual(report['plates'][0]['gcode_sha256'],hashlib.sha256(Path(files[0]).read_bytes()).hexdigest())
            self.assertEqual(text.count('EXCLUDE_OBJECT_DEFINE'),2)
            self.assertTrue(text.rstrip().endswith('PRINT_END'))

    def test_nonpla_and_failed_job_or_cancel_never_publish(self):
        with tempfile.TemporaryDirectory() as d:
            for kwargs in (dict(material='ABS'),dict(max_z=2),dict(bed=[0,0,5,5])):
                with self.assertRaises((CatalogError,ValueError)):g.build(source(cantilever()),basket(),d,**(settings()|kwargs),support_mode='BED')
            with patch.object(s,'paths_for',side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):g.build(source(cantilever()),basket(),d,**settings(),support_mode='BED')
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])
            self.assertEqual(list(Path(d).rglob('manifest.json')),[])

    def test_default_and_off_gcode_are_identical(self):
        mesh=prism(box(0,0,8,8))
        with tempfile.TemporaryDirectory() as d:
            a=g.build(source(mesh),basket(),d,**settings())
            b=g.build(source(mesh),basket(),d,**settings(),support_mode='OFF')
            self.assertEqual(Path(a[0]).read_bytes(),Path(b[0]).read_bytes())

    def test_request_fifo_freezes_support_and_service_does_not_start(self):
        request=settings()|dict(support_mode='BED')
        self.assertEqual(g.parse_request(repr(request)),request)
        for value in ('TREE',True,{},None):
            with self.assertRaises(CatalogError):g.parse_request(repr(settings()|dict(support_mode=value)))
        queued=[];state={};vals=dict(catalog_nonce=1,catalog_action='gcode',catalog_gcode_request=repr(request))
        service.poll(state,vals,'unused',lambda *a,**kw:queued.append((a,kw)),lambda _:None)
        vals['catalog_nonce']=2
        service.poll(state,vals,'unused',lambda *a,**kw:queued.append((a,kw)),lambda _:None)
        vals['catalog_gcode_request']=repr(settings())
        with patch.object(service,'run_action',return_value=[]) as run:
            queued[0][0][2]();self.assertEqual(run.call_args[0][0]['catalog_gcode_request'],repr(request))
        self.assertEqual(queued[0][1]['ram_min'],180)
        with tempfile.TemporaryDirectory() as d:
            store=Store(Path(d)/'catalog');push=[]
            try:
                token=service.put_token(store.root,'snapshots',dict(domain='bricks',parts=basket()))
                files=service.run_action(dict(catalog_action='gcode',catalog_snapshot=token,catalog_gcode_request=repr(request)),d,push.append,store=store,http=source(cantilever()))
                self.assertTrue(json.loads(Path(files[-1]).read_text())['parts'][0]['support']['used'])
                for cmd in ('M23','M24','SDCARD_PRINT_FILE','PRINT_START'):self.assertNotIn(cmd,'\n'.join(push))
            finally:store.close()

    def test_lcd_support_inert_and_change_rearms_second_confirmation(self):
        menu=config('menus/lcd_menues.cfg')['menu __main __gen __bricks __online __jobs __support']['gcode']
        self.assertIn('SAVE_VARIABLE VARIABLE=catalog_gcode_support',menu)
        for cmd in ('CATALOG_GCODE','PRINT_START','G28'):self.assertNotIn(cmd,menu)
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode']
        p=macro_printer()
        p['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.4,filament_diameter=1.75),printer=dict(max_velocity=120,max_accel=1500)))
        p['gcode_macro _R2_CONFIG']=dict(bed_min_x=0,bed_min_y=0,bed_max_x=220,bed_max_y=220)
        p['toolhead']=dict(axis_minimum=dict(x=0,y=0),axis_maximum=dict(x=220,y=220,z=250),max_velocity=120,max_accel=1500)
        first=render(macro,p,dict(CONFIRM='1'))
        req=ast.literal_eval(re.search(r'VARIABLE=gcode_arm VALUE="(.+)"',first)[1]);self.assertEqual(req['support_mode'],'OFF')
        p['gcode_macro _CATALOG_UI']['gcode_arm']=req;p['gcode_macro _STATE']['gen_arm']='cat_bricks_gcode_'+'b'*64
        self.assertIn('CATALOG_ACTION DOMAIN=bricks ACTION=gcode',render(macro,p,dict(CONFIRM='1')))
        p['save_variables']['variables']['catalog_gcode_support']='BED'
        changed=render(macro,p,dict(CONFIRM='1'))
        self.assertIn('_GEN_ARM',changed);self.assertNotIn('CATALOG_ACTION DOMAIN',changed)


if __name__=='__main__':unittest.main(verbosity=2)
