#!/usr/bin/env python3
"""Source-extrusion, support-interface and real manual-pause color contracts.

Fixtures are explicitly generated test geometry, never catalogue substitutes.
No printer is contacted; material/removal/color quality needs hardware tests.
"""
from copy import deepcopy
import ast
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from shapely.geometry import box,Polygon,LineString
import lego_rebrickable_ldraw_catalog as lego
import r2_bricks_gcode as g
import r2_bricks_colors as colors
import r2_bricks_support as supports
import r2_bricks_job as job
from r2_catalog import CatalogError
from test_release49_bricks_gcode import prism,ldraw,source,basket,settings,extrusion
from test_release40_catalogues import FakeHTTP,config,render,macro_printer


def balcony():
    return prism(box(0,0,12,8),0,.4)+prism(box(0,0,4,8),.4,2)+prism(box(0,0,12,8),2,3)


def colored_source(texture=False):
    mesh=prism(box(0,0,8,8),0,1);lines=ldraw(mesh).decode().splitlines();out=[];i=0
    for line in lines:
        if line.startswith('3 '):
            if all(abs(p[2]-1)<1e-9 for p in mesh[i]):
                if texture:out.append('0 !TEXMAP NEXT PLANAR 0 -2.5 0 20 -2.5 0 0 -2.5 20 decal.png')
                else:
                    tokens=line.split();tokens[1]='15';line=' '.join(tokens)
            i+=1
        out.append(line)
    files={'https://library.ldraw.org/library/official/parts/fixture.dat':('\n'.join(out)+'\n').encode(),
           'https://library.ldraw.org/library/official/LDConfig.ldr':b'0 !COLOUR White CODE 15 VALUE #FFFFFF EDGE #333333\n'}
    if texture:
        im=Image.new('RGB',(2,1),'white');im.putpixel((1,0),(0,0,0));raw=io.BytesIO();im.save(raw,format='PNG')
        files['https://library.ldraw.org/library/official/parts/textures/decal.png']=raw.getvalue()
    return FakeHTTP({lego.BASE+'parts/fixture/':dict(external_ids={'LDraw':['fixture']})},files)


class ModelSupportTests(unittest.TestCase):
    def test_model_floor_support_exact_bottom_and_top_air_layers(self):
        mesh=balcony();before=deepcopy(mesh)
        for mode in ('OFF','BED'):
            with self.assertRaises(CatalogError):g.plan(mesh,.2,.4,support_mode=mode)
        p=g.plan(mesh,.2,.4,support_mode='MODEL');self.assertEqual(mesh,before)
        s=p['support'];self.assertTrue(s['used']);self.assertTrue(s['side_access_checked'])
        self.assertFalse(s['physical_removal_verified'])
        self.assertEqual(s['model_base_layers'][0]['layer'],4)
        self.assertEqual(s['model_base_layers'][0]['source_last_layer'],2)
        self.assertAlmostEqual(s['model_base_layers'][0]['z_gap_mm'],.2)
        self.assertEqual(s['requests'][0]['part_layer'],11)
        self.assertEqual(s['requests'][0]['support_last_layer'],9)
        present=[i+1 for i,l in enumerate(p['layers']) if l['support_walls']]
        self.assertEqual(present,list(range(4,10)))
        for layer in p['layers']:
            self.assertNotIn('_shape',layer)
            for path in layer['support_walls']+layer['support_fill']:
                bead=LineString(path).buffer(.216,cap_style=2,join_style=2)
                self.assertLess(bead.intersection(box(0,0,4.431,8)).area,1e-5)

    def test_floating_source_component_over_existing_floor_keeps_air_layers(self):
        mesh=prism(box(0,0,12,8),0,.4)+prism(box(0,0,12,8),2,3)
        with self.assertRaises(CatalogError):g.plan(mesh,.2,.4)
        p=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertTrue(p['support']['model_base_layers'])
        self.assertTrue(any(not l['walls'] and l['support_walls'] for l in p['layers']))

    def test_enclosed_cavity_cannot_get_fictional_removal_route(self):
        outer=box(0,0,24,24);ring=outer.difference(box(2,2,22,22))
        mesh=prism(outer,0,.4)+prism(ring,.4,4)+prism(outer,4,5)
        with self.assertRaisesRegex(CatalogError,'seitlichen Zugang'):g.plan(mesh,.2,.4,support_mode='MODEL')

    def test_actual_model_beads_required_not_only_floor_mask(self):
        with patch.object(supports,'deposited',return_value=Polygon()):
            with self.assertRaises(CatalogError):g.plan(balcony(),.2,.4,support_mode='MODEL')

    def test_no_support_needed_does_not_change_source_paths(self):
        mesh=prism(box(0,0,8,8));a=g.plan(mesh,.2,.4);b=g.plan(mesh,.2,.4,support_mode='MODEL')
        self.assertFalse(b['support']['used']);self.assertEqual(a['layers'],b['layers'])

    def test_layer_area_work_moves_and_cancel_limits(self):
        with self.assertRaises(CatalogError):g.plan(balcony(),.3,.4,support_mode='MODEL')
        for field in ('MAX_SUPPORT_AREA_MM2','MAX_SUPPORT_LAYER_UPDATES'):
            with patch.object(supports,field,1):
                with self.assertRaises(CatalogError):g.plan(balcony(),.2,.4,support_mode='MODEL')
        with patch.object(g,'MAX_MOVES',300):
            with self.assertRaises(CatalogError):g.plan(balcony(),.2,.4,support_mode='MODEL')
        with self.assertRaises(InterruptedError):g.plan(balcony(),.2,.4,support_mode='MODEL',tick=lambda:(_ for _ in ()).throw(InterruptedError()))

    def test_source_caps_still_required(self):
        with self.assertRaises(CatalogError):g.plan(balcony()[1:],.2,.4,support_mode='MODEL')

    def test_actual_gcode_two_copies_support_interfaces_clearance_and_speeds(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(source(balcony()),basket(2),d,**settings(),support_mode='MODEL')
            m=json.loads(Path(files[-1]).read_text());moves=list(extrusion(Path(files[0]).read_text()))
            for inst in m['plates'][0]['instances']:
                support=[v for v in moves if v['obj']==inst['name'] and v['kind']=='SUPPORT']
                part=[v for v in moves if v['obj']==inst['name'] and v['kind'] not in ('SUPPORT','BRIM')]
                self.assertEqual(sorted({v['z'] for v in support}),[.8,1.,1.2,1.4,1.6,1.8])
                self.assertTrue(all(v['feed']<=1200 for v in support))
                self.assertAlmostEqual(min(v['z'] for v in support)-.2-.4,.2)
                self.assertAlmostEqual(min(v['z'] for v in part if v['kind']=='BRIDGE')-.2-max(v['z'] for v in support),.2)
            self.assertFalse(m['autostart']);self.assertEqual(m['quantity_check']['generated_instances'],2)
            self.assertIn('M106 S255',Path(files[0]).read_text())


class ColorSeparationTests(unittest.TestCase):
    def test_real_ldconfig_whitespace_resolves_without_guessed_colors(self):
        http=colored_source()
        http.files['https://library.ldraw.org/library/official/LDConfig.ldr']=b'0 !COLOUR White             CODE  15   VALUE #FFFFFF   EDGE #333333\n'
        mesh,proof=lego.part_mesh(http,dict(part_num='fixture'))
        self.assertEqual(proof['fixed_face_palette'],{'15':'#FFFFFFFF'})
        http.files['https://library.ldraw.org/library/official/LDConfig.ldr']=b'0\t!COLOUR\tWhite\tCODE\t15\tVALUE\t#FFFFFF\tALPHA\t128\n'
        mesh,proof=lego.part_mesh(http,dict(part_num='fixture'))
        self.assertEqual(proof['fixed_face_palette'],{'15':'#FFFFFF80'})

    def test_fixed_ldraw_face_colors_to_actual_paused_filament_extrusion(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(colored_source(),basket(2),d,**settings(),color_mode='MANUAL')
            m=json.loads(Path(files[-1]).read_text());text=Path(files[0]).read_text()
            self.assertEqual(len(m['plates'][0]['filament_plan']['changes']),1)
            self.assertIn('_BRICKS_COLOR_CHANGE COLOR=RGB_FFFFFF',text)
            separation=m['parts'][0]['color_separation']
            self.assertEqual(set(separation['used']),{'RB_4','RGB_FFFFFF'})
            self.assertFalse(separation['pixel_exact'])
            current='RB_4';last=[]
            for line in text.splitlines():
                if line.startswith('_BRICKS_COLOR_CHANGE'):current=line.split('COLOR=')[1]
                if re.match(r'G1 .*\bE[0-9]',line) and re.search(r'\bX',line):last.append(current)
            self.assertIn('RB_4',last);self.assertIn('RGB_FFFFFF',last)
            self.assertEqual(m['plates'][0]['filament_plan']['changes'][0]['before_layer'],5)
            self.assertFalse(m['plates'][0]['filament_plan']['auto_purge'])
            self.assertIn('RGB_FFFFFF',(Path(files[-1]).parent/'DRUCKPLAN.md').read_text())

    def test_planar_png_white_and_black_reach_actual_source_locations(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(colored_source(True),basket(),d,**settings(),color_mode='MANUAL')
            m=json.loads(Path(files[-1]).read_text());text=Path(files[0]).read_text()
            self.assertEqual(set(m['parts'][0]['color_separation']['used']),{'RB_4','RGB_FFFFFF','RGB_000000'})
            self.assertLessEqual(len(m['plates'][0]['filament_plan']['changes']),4)
            inst=m['plates'][0]['instances'][0];matrix=inst['source_to_bed']['matrix'];shift=inst['source_to_bed']['translation_mm']
            def inverse(p,z):
                v=[a-b for a,b in zip((*p,z),shift)]
                return tuple(sum(matrix[j][i]*v[j] for j in range(3)) for i in range(3))
            # Independent byte scan, not the color planner's sampled points.
            x=y=z=None;current='RB_4';checks=0
            for line in text.splitlines():
                if line.startswith('_BRICKS_COLOR_CHANGE'):current=line.split('COLOR=')[1]
                if not re.match(r'G[01] ',line):continue
                values={k:float(v) for k,v in re.findall(r'\b([XYZEF])(-?[0-9.]+)',line)}
                old=(x,y);x=values.get('X',x);y=values.get('Y',y);z=values.get('Z',z)
                if values.get('E',0)<=0 or 'X' not in values or current=='RB_4':continue
                a,b=[inverse(p,z-.1) for p in (old,(x,y))];mid=(a[0]+b[0])/2
                self.assertAlmostEqual(a[2],.9,places=3)
                if current=='RGB_FFFFFF':self.assertLessEqual(mid,4.217)
                if current=='RGB_000000':self.assertGreaterEqual(mid,3.783)
                self.assertTrue(all(-.002<=v[0]<=8.002 and -.002<=v[1]<=8.002 for v in (a,b)))
                checks+=1
            self.assertGreater(checks,20)
            self.assertTrue(m['parts'][0]['geometry']['texture_images'])

    def test_separation_does_not_change_geometry_or_extruded_total_volume(self):
        with tempfile.TemporaryDirectory() as d:
            plain=g.build(source(prism(box(0,0,8,8))),basket(),Path(d)/'plain',**settings())
            decorated=g.build(colored_source(),basket(),Path(d)/'decor',**settings(),color_mode='MANUAL')
            a=sum(v['e'] for v in extrusion(Path(plain[0]).read_text()))
            b=sum(v['e'] for v in extrusion(Path(decorated[0]).read_text()))
            self.assertAlmostEqual(a,b,delta=.01)

    def test_default_off_still_rejects_decor_never_recolors_monochrome(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(job.BricksJobError):g.build(colored_source(),basket(),d,**settings())
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_color_sample_palette_and_swap_budgets_fail_without_partial_gcode(self):
        for field,value in [('MAX_SAMPLES',1),('MAX_INDEX_CELLS',1),('MAX_COLORS',1),('MAX_SWAPS',0)]:
            with tempfile.TemporaryDirectory() as d,patch.object(colors,field,value):
                with self.assertRaises(CatalogError):g.build(colored_source(),basket(),d,**settings(),color_mode='MANUAL')
                self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_nine_actual_texture_colors_are_not_guessed_to_nearest_filament(self):
        http=colored_source(True);im=Image.new('RGB',(9,1))
        for i in range(9):im.putpixel((i,0),(i*20,i*20,i*20))
        stream=io.BytesIO();im.save(stream,format='PNG');http.files['https://library.ldraw.org/library/official/parts/textures/decal.png']=stream.getvalue()
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(job.BricksJobError):g.build(http,basket(),d,**settings(),color_mode='MANUAL')
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_transparent_requested_body_not_silently_opaque(self):
        rows=basket();rows[0]['data']['color_is_trans']=True
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(job.BricksJobError):g.build(colored_source(),rows,d,**settings(),color_mode='MANUAL')
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_same_original_alpha_png_on_two_base_colors_not_mistaken_for_source_change(self):
        http=colored_source(True);im=Image.new('RGBA',(2,1),(255,255,255,0));im.putpixel((1,0),(0,0,0,255))
        stream=io.BytesIO();im.save(stream,format='PNG');http.files['https://library.ldraw.org/library/official/parts/textures/decal.png']=stream.getvalue()
        rows=basket()+basket();rows[0]['data']['color_rgb']='C91A09'
        rows[1]['color']='1';rows[1]['data']['color_rgb']='0055BF'
        before=deepcopy(rows)
        with tempfile.TemporaryDirectory() as d:
            files=g.build(http,rows,d,**settings(),color_mode='MANUAL')
            m=json.loads(Path(files[-1]).read_text());self.assertEqual(rows,before)
            self.assertEqual(m['quantity_check']['generated_instances'],2)
            a,b=[p['geometry'] for p in m['parts']]
            self.assertEqual(job.source_identity(a),job.source_identity(b))
            self.assertNotEqual(a['texture_images'][0]['rendered_sha256'],b['texture_images'][0]['rendered_sha256'])
            mutated=deepcopy(b);mutated['texture_images'][0]['source_sha256']='0'*64
            self.assertNotEqual(job.source_identity(a),job.source_identity(mutated))

    def test_unresolved_and_transparent_fixed_palette_fail_closed(self):
        for mutate in ('missing','alpha'):
            http=colored_source();mesh,proof=lego.part_mesh(http,dict(part_num='fixture'))
            if mutate=='missing':proof['fixed_face_palette']={}
            else:proof['fixed_face_palette']['15']='#FFFFFF80'
            with tempfile.TemporaryDirectory() as d,patch.object(lego,'part_mesh',return_value=(mesh,proof)):
                with self.assertRaises(job.BricksJobError):g.build(http,basket(),d,**settings(),color_mode='MANUAL')
                self.assertEqual(list(Path(d).rglob('*.gcode')),[])

    def test_verifier_rejects_tampered_pause_plan_and_injected_color(self):
        with tempfile.TemporaryDirectory() as d:
            files=g.build(colored_source(),basket(),d,**settings(),color_mode='MANUAL')
            record=json.loads(Path(files[-1]).read_text())['plates'][0];path=Path(files[0]);text=path.read_text()
            record['filament_plan']['changes']=[]
            with self.assertRaisesRegex(CatalogError,'Farbwechselplan'):job.verify_plate(path,record)
            path.write_text(text.replace('COLOR=RGB_FFFFFF','COLOR=WHITE;M112'))
            with self.assertRaisesRegex(CatalogError,'Farbwechsel'):job.verify_plate(path,record)

    def test_manual_color_material_and_unknown_mode_contract(self):
        # Non-PLA is allowed for the strict planner when this actual geometry
        # needs neither PLA-only supports nor PLA-only bridging. It must never
        # be silently relabelled as PLA or lose its manual color changes.
        for material in ('PLA','PETG','ABS','ASA','TPU'):
            with self.subTest(material=material),tempfile.TemporaryDirectory() as d:
                files=g.build(colored_source(),basket(),d,**(settings()|dict(material=material)),color_mode='MANUAL')
                manifest=json.loads(Path(files[-1]).read_text())
                text=Path(files[0]).read_text()
                self.assertEqual(manifest['settings']['material'],material)
                self.assertIn('PRINT_START MATERIAL='+material,text)
                self.assertIn('_BRICKS_COLOR_CHANGE COLOR=RGB_FFFFFF',text)
                self.assertTrue(manifest['plates'][0]['filament_plan']['changes'])
        for mode in ('OTHER',None,True):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as d:
                http=colored_source()
                with self.assertRaises(CatalogError):g.build(http,basket(),d,**settings(),color_mode=mode)
                self.assertEqual(http.calls,[])
                self.assertEqual(list(Path(d).rglob('*.gcode')),[])
                with self.assertRaises(CatalogError):g.parse_request(repr(settings()|dict(color_mode=mode)))

    def test_stop_during_actual_sample_loop_never_publishes_and_preserves_request(self):
        import inspect
        reached=[]
        def stop():
            if inspect.currentframe().f_back.f_code.co_name=='color_at':
                reached.append(True);raise InterruptedError('STOP in actual color sampling')
        rows=basket();before=deepcopy(rows)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(InterruptedError):g.build(colored_source(True),rows,d,**settings(),color_mode='MANUAL',tick=stop)
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])
            self.assertFalse(list(Path(d).rglob('.original-gcode-*')))
        self.assertTrue(reached);self.assertEqual(rows,before)

    def test_profile_cancel_never_publishes_color_work(self):
        with tempfile.TemporaryDirectory() as d:
            with patch('r2_ldraw_texture.prepare',side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):g.build(colored_source(True),basket(),d,**settings(),color_mode='MANUAL')
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])


class UIContracts(unittest.TestCase):
    def printer(self):
        p=macro_printer();p['configfile']=dict(settings=dict(extruder=dict(nozzle_diameter=.4,filament_diameter=1.75),printer=dict(max_velocity=120,max_accel=1500)))
        p['gcode_macro _R2_CONFIG']=dict(bed_min_x=0,bed_min_y=0,bed_max_x=220,bed_max_y=220)
        p['toolhead']=dict(axis_minimum=dict(x=0,y=0),axis_maximum=dict(x=220,y=220,z=250),max_velocity=120,max_accel=1500)
        return p

    def test_lcd_new_choices_inert_and_color_mode_rearms_confirmation(self):
        cfg=config('menus/lcd_menues.cfg')
        mode=cfg['menu __main __gen __bricks __online __jobs __color_mode']['gcode']
        self.assertIn('SAVE_VARIABLE VARIABLE=catalog_gcode_color_mode',mode)
        self.assertNotIn('CATALOG_GCODE',mode)
        self.assertIn('MODEL',cfg['menu __main __gen __bricks __online __jobs __support']['gcode'])
        macro=config('macros/19_bricks.cfg')['gcode_macro CATALOG_GCODE']['gcode'];p=self.printer()
        first=render(macro,p,dict(CONFIRM='1'));request=ast.literal_eval(re.search(r'VARIABLE=gcode_arm VALUE="(.+)"',first)[1])
        self.assertEqual(request['color_mode'],'OFF')
        p['gcode_macro _CATALOG_UI']['gcode_arm']=request;p['gcode_macro _STATE']['gen_arm']='cat_bricks_gcode_'+'b'*64
        self.assertIn('CATALOG_ACTION DOMAIN=bricks ACTION=gcode',render(macro,p,dict(CONFIRM='1')))
        p['save_variables']['variables']['catalog_gcode_color_mode']='MANUAL'
        changed=render(macro,p,dict(CONFIRM='1'));self.assertIn('_GEN_ARM',changed);self.assertNotIn('CATALOG_ACTION DOMAIN',changed)

    def test_color_pause_is_staged_and_uses_existing_normal_resume_not_automatic_purge(self):
        cfg=config('macros/19_bricks.cfg');start=cfg['gcode_macro _BRICKS_COLOR_CHANGE']['gcode'];ready=cfg['gcode_macro _BRICKS_COLOR_READY']['gcode']
        p=self.printer();p['print_stats']=dict(state='printing');p['virtual_sdcard']=dict(is_active=True)
        text=render(start,p,dict(COLOR='RGB_FFFFFF'))
        self.assertLess(text.index('PAUSE REASON='),text.index('_BRICKS_COLOR_READY'))
        p['print_stats']['state']='paused';p['gcode_macro _STATE']['mode']='paused'
        p['gcode_macro _STATE']['pause_reason']='Bricks_Farbwechsel'
        text=render(ready,p,dict(COLOR='RGB_FFFFFF'))
        self.assertIn('M117 Filament RGB_FFFFFF',text);self.assertIn('park_retracted VALUE=False',text)
        p['gcode_macro _STATE']['pause_reason']='quick pause'
        with self.assertRaises(Exception):render(ready,p,dict(COLOR='RGB_FFFFFF'))
        for command in ('M600','PURGE_STRIP','G0 ','G1 ','M109','UNLOAD_FILAMENT'):self.assertNotIn(command,text)
        resume=config('macros/09_pause_filament.cfg')['gcode_macro RESUME']['gcode']
        self.assertIn("s.mode == 'paused'",resume);self.assertIn('_RESUME_COMMON',resume)

    def test_idle_cancelled_print_or_injected_color_cannot_load_or_pause(self):
        cfg=config('macros/19_bricks.cfg')
        for state in ('standby','cancelled','complete'):
            p=self.printer();p['print_stats']=dict(state=state);p['virtual_sdcard']=dict(is_active=False)
            with self.assertRaises(Exception):render(cfg['gcode_macro _BRICKS_COLOR_CHANGE']['gcode'],p,dict(COLOR='RGB_FFFFFF'))
        p=self.printer();p['print_stats']=dict(state='printing');p['virtual_sdcard']=dict(is_active=True)
        with self.assertRaises(Exception):render(cfg['gcode_macro _BRICKS_COLOR_CHANGE']['gcode'],p,dict(COLOR='WHITE\nM112'))


if __name__=='__main__':unittest.main(verbosity=2)
