#!/usr/bin/env python3
"""26.35: mesh topology, real plate packing, fit stack and extrusion regressions.

No slicer or printer acceptance is implied by a closed positive-volume mesh.
"""
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import tempfile
import unittest

from botanicals_modul import _erstelle_standard_katalog
from r2_botanical_mesh import SPECS, export_native_kit, cross
from r2_brick_fit import ring_radii
import r2_postproc as pp

ROOT=Path(__file__).resolve().parent.parent


def triangles(path):
    data=Path(path).read_bytes()
    n=struct.unpack_from('<I',data,80)[0]
    if len(data)!=84+50*n: raise AssertionError('Malformed STL length')
    return [tuple(tuple(round(v,5) for v in struct.unpack_from('<3f',data,84+50*i+12+12*j))
                  for j in range(3)) for i in range(n)]


class BotanicalTests(unittest.TestCase):
    def test_75_variants_are_closed_oriented_positive_volume(self):
        self.assertEqual(set(SPECS),set(_erstelle_standard_katalog()))
        head_hashes=set()
        with tempfile.TemporaryDirectory() as d:
            for plant in SPECS:
                for posture in ('gerade','geneigt','haengend'):
                    out=Path(d)/plant/posture
                    kit=export_native_kit(out,plant,posture)
                    self.assertFalse(kit['print_ready'])
                    self.assertFalse(kit['fit_physically_verified'])
                    self.assertEqual(sum(p['count'] for p in kit['parts']),7)
                    for part in kit['parts']:
                        edges=Counter();directed=Counter();volume=0
                        for a,b,c in triangles(out/part['file']):
                            self.assertNotEqual(a,b);self.assertNotEqual(b,c);self.assertNotEqual(a,c)
                            for u,v in ((a,b),(b,c),(c,a)):
                                edges[tuple(sorted((u,v)))]+=1;directed[(u,v)]+=1
                            volume+=sum(a[k]*cross(b,c)[k] for k in range(3))/6
                        self.assertEqual(set(edges.values()),{2},(plant,posture,part['file']))
                        self.assertTrue(all(n==directed[(v,u)] for (u,v),n in directed.items()))
                        self.assertGreater(volume,0)
                    if posture=='gerade':
                        head_hashes.add(hashlib.sha256((out/'head.stl').read_bytes()).hexdigest())
                    self.assertTrue((out/'assembly.pdf').read_bytes().startswith(b'%PDF-'))
                    self.assertIn('Upper peg: 18 mm', (out/'assembly.svg').read_text())
                    self.assertFalse(list(out.glob('*.gcode')))
        self.assertEqual(len(head_hashes),25)

    def test_packed_plate_bounds_counts_gaps_and_real_mesh_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            kit=export_native_kit(d,'sonnenblume','haengend',12,bed=(10,20,140,150))
            layout=kit['plate_layout'];self.assertEqual(layout['origin_mm'],[10,20])
            self.assertEqual(layout['mode'],'BY_LAYER_ONLY')
            self.assertFalse(layout['supports_generated'])
            counts=Counter()
            for plate in layout['plates']:
                faces=triangles(Path(d)/plate['file'])
                self.assertGreater(len(faces),0)
                for face in faces:
                    for x,y,z in face:
                        self.assertGreaterEqual(x,5.999);self.assertLessEqual(x,124.001)
                        self.assertGreaterEqual(y,5.999);self.assertLessEqual(y,124.001)
                        self.assertGreaterEqual(z,-.00001)
                for i,a in enumerate(plate['parts']):
                    counts[a['part']]+=1
                    for b in plate['parts'][i+1:]:
                        ax,ay,_=a['origin_mm'];aw,ah,_=a['size_mm']
                        bx,by,_=b['origin_mm'];bw,bh,_=b['size_mm']
                        self.assertTrue(ax+aw+7.999<=bx or bx+bw+7.999<=ax or
                                        ay+ah+7.999<=by or by+bh+7.999<=ay)
            self.assertEqual(counts,Counter({p['file']:p['count'] for p in kit['parts']}))

    def test_exact_stem_shoulders_match_dimensioned_stack(self):
        with tempfile.TemporaryDirectory() as d:
            kit=export_native_kit(d,'rose')
            vertices={v for face in triangles(Path(d)/'stem.stl') for v in face}
            for z in (4.,54.):
                radii=[math.hypot(x,y) for x,y,zz in vertices if abs(zz-z)<1e-5]
                self.assertAlmostEqual(min(radii),kit['bar_mm']/2,places=4)
                self.assertAlmostEqual(max(radii),2.,places=4)
            self.assertAlmostEqual(max(v[2] for v in vertices),72.,places=4)

    def test_nozzle_fit_stack_and_limits(self):
        with tempfile.TemporaryDirectory() as d:
            for nozzle in (.25,.4,.6,.8,1.2):
                for plant in SPECS:
                    kit=export_native_kit(d,plant,nozzle=nozzle,layer=min(.16,nozzle*.5))
                    self.assertGreater(kit['slide_bore_mm'],kit['bar_mm'])
                    self.assertLess(kit['press_socket_mm'],kit['bar_mm'])
                    self.assertTrue(all(math.isfinite(v) for part in kit['parts'] for pair in part['bounds_mm'] for v in pair))
            for qty in (0,13,1.5,True):
                with self.assertRaises(ValueError):export_native_kit(d,'rose',quantity=qty)
            for kwargs in ({'plant':'invalid'}, {'posture':'invalid'}, {'bed':(0,0,60,60)},
                           {'bed':(0,0,float('nan'),220)}, {'nozzle':float('inf')}):
                args={'plant':'rose'};args.update(kwargs)
                with self.assertRaises(ValueError):export_native_kit(d,**args)


class BrickTests(unittest.TestCase):
    def test_thin_ring_never_double_emitted(self):
        self.assertEqual(len(ring_radii(6.31,.657,.648)),1)
        for width in (.216,.432,.648,.864,1.296):
            radii=ring_radii(6.31,.657,width)
            self.assertTrue(all(r>0 for r in radii))
            self.assertTrue(all(a-b>=width-1e-9 for a,b in zip(radii,radii[1:])))
        for invalid in ((6,.6,0),(float('nan'),.6,.6),(6,-1,.6)):
            with self.assertRaises(ValueError):ring_radii(*invalid)

    def test_slope_no_duplicated_positive_segments(self):
        with tempfile.TemporaryDirectory() as d:
            path,_=pp.make_bricks(jobs=[('S2x2',1)],bed=(0,0,220,220),out_dir=d,brim=0)
            txt=Path(path).read_text()
            # Within each layer: no identical rounded extrusion segment appears twice.
            for layer in txt.split(';LAYER_CHANGE')[1:8]:
                seen=set();x=y=None
                for line in layer.splitlines():
                    m=re.match(r'G[01] X(-?[\d.]+) Y(-?[\d.]+)',line)
                    if not m:continue
                    xx,yy=map(float,m.groups());em=re.search(r' E(-?[\d.]+)',line)
                    if em and float(em[1])>0 and x is not None:
                        key=tuple(sorted(((x,y),(xx,yy))))
                        self.assertNotIn(key,seen);seen.add(key)
                    x,y=xx,yy

    def test_independent_kit_first_layer_keeps_bores_and_1wide_core_open(self):
        # Isolate the kit emitter from voxelization; both sizes formerly sealed layer 1.
        from unittest.mock import patch
        def distance(a,b,p):
            dx,dy=b[0]-a[0],b[1]-a[1]
            t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy))) if dx or dy else 0
            return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
        for width in (1,2):
            with tempfile.TemporaryDirectory() as d:
                src=Path(d)/'source.gcode';src.write_text('M83\n')
                cells={(x,y,0) for x in range(4) for y in range(width)}
                centers=set();original=pp._circle
                def circle(x,y,r,*args,**kwargs):
                    if abs(r-(6.31/2-.648/2))<.02:centers.add((x,y))
                    return original(x,y,r,*args,**kwargs)
                with patch.object(pp,'_kit_voxelize',return_value=(cells,{'wall':20,'infill':40,'other':0},(0,0,32,width*8,3.2))),patch.object(pp,'_circle',side_effect=circle):
                    out,_=pp.make_brick_kit(str(src),detail='BIG',out_dir=d)
                text=Path(out).read_text();layers=text.split(';LAYER_CHANGE')[1:3]
                if width==2:self.assertEqual(len(centers),3)
                else:centers={(110.,110.)}
                for layer in layers:
                    x=y=None;near={c:float('inf') for c in centers}
                    for line in layer.splitlines():
                        m=re.match(r'G[01] X(-?[\d.]+) Y(-?[\d.]+)',line)
                        if not m:continue
                        xx,yy=map(float,m.groups());em=re.search(r' E(-?[\d.]+)',line)
                        if em and float(em[1])>0 and x is not None:
                            for c in centers:near[c]=min(near[c],distance((x,y),(xx,yy),c))
                        x,y=xx,yy
                    self.assertTrue(all(v>2.75 for v in near.values()),near)
                    if width==2:self.assertTrue(all(v<2.9 for v in near.values()),near)

    def test_engine_parity(self):
        self.assertIn('R2_POSTPROC_COMPAT_SHIM = 1', (ROOT/'tools/r2_postproc_next.py').read_text())


class IntroTests(unittest.TestCase):
    def test_optional_intro_default_off_and_host_only(self):
        from test_calibration_and_pause_guards import load_macro, render_gcode
        body=load_macro('macros/02_sounds.cfg','gcode_macro _SOUND_LIB')
        body="{% set tunes = {'r2_start':'1000:100'} %}\n"+body
        for source in ('klinke','hdmi'):
            printer={'save_variables':{'variables':{'audio_source':source}},
                     'gcode_macro _STATE':{'mode':'idle'},
                     'configfile':{'settings':{'gcode_shell_command r2_audio_play':{}}}}
            lines=render_gcode(body,printer,{'NAME':'r2_start'})
            self.assertTrue(any('voice r2_start' in line for line in lines))
            self.assertFalse(any(' theme' in line for line in lines))
            printer['save_variables']['variables']['sound_theme_on']=True
            lines=render_gcode(body,printer,{'NAME':'r2_start'})
            self.assertTrue(any('voice r2_start theme' in line for line in lines))
            self.assertFalse(any(line.startswith(('M300','SET_PIN','G4')) for line in lines))
            printer['configfile']['settings']={}
            lines=render_gcode(body,printer,{'NAME':'r2_start'})
            self.assertFalse(any(line.startswith(('M300','SET_PIN','G4','RUN_SHELL_COMMAND')) for line in lines))


class PresetTests(unittest.TestCase):
    def test_generic_presets_save_defaults_and_do_not_change_source_or_jobs(self):
        from test_release43_flow_sd import Rig
        defaults={
            'bricks': {'brick_mode':'BY_LAYER','brick_count':1,'brick_colors':1,
                       'bricks_layer_h':0.2,'brick_brim':2,'brick_scale':100},
            'brickkit': {'brickkit_mode':'BY_LAYER','brickkit_detail':'AUTO','brickkit_colors':3},
            'figures': {'figures_mode':'PARTS','figures_count':1,'figures_scale':100,
                        'figures_colors':1,'figures_colormode':'BY_LAYER','figures_brim':2},
        }
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('_PACE',lambda c:None,extended=True)
            sv=r.p['save_variables']['variables']
            sv.update(brick_jobs='B2x2:3',brickkit_src='first.gcode',brickkit_index=3)
            for gen,expected in defaults.items():
                r.cmd('_GEN_PRESET GEN=%s ACTION=save NAME=Baseline' % gen)
                self.assertEqual(expected,sv[gen+'_user_presets']['Baseline'])
                for key,value in expected.items():sv[key]='changed' if isinstance(value,str) else 999
                sv['brick_jobs']='B1x1:2';sv['brickkit_src']='second.gcode';sv['brickkit_index']=1
                r.cmd('_GEN_PRESET GEN=%s ACTION=load SLOT=0' % gen)
                self.assertEqual(expected,{key:sv[key] for key in expected})
                self.assertEqual('B1x1:2',sv['brick_jobs'])
                self.assertEqual(('second.gcode',1),(sv['brickkit_src'],sv['brickkit_index']))
                # Reset shared default for the next initially-unsaved fixture.
                if gen=='bricks':
                    for key in expected:sv.pop(key,None)
            self.assertFalse(any(n in ('SDCARD_PRINT_FILE','_SELECT_FILE','M24') for n,_ in r.events))

    def test_preset_save_delete_preserve_existing_spaces_quotes_and_backslashes(self):
        from test_release43_flow_sd import Rig
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('_PACE',lambda c:None,extended=True)
            sv=r.p['save_variables']['variables']
            old={'Old name':{'frame_shape':'''a 'quoted' "value" \\ path; # note''','frame_w':32}}
            sv['frame_user_presets']=deepcopy(old);sv['frame_shape']='RECT'
            r.cmd('_GEN_PRESET GEN=frame ACTION=save NAME=New')
            self.assertEqual(old['Old name'],sv['frame_user_presets']['Old name'])
            # Existing names are sorted case-insensitively, so New is slot 0.
            r.cmd('_GEN_PRESET GEN=frame ACTION=delete SLOT=0')
            self.assertEqual(old,sv['frame_user_presets'])

    def test_corrupt_store_and_failed_persistence_do_not_overwrite(self):
        from test_release43_flow_sd import Rig
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('_PACE',lambda c:None,extended=True)
            notices=[];r.register('NOTIFY',lambda c:notices.append(c.get('TEXT')),extended=True)
            sv=r.p['save_variables']['variables'];sv['bricks_user_presets']='broken legacy data'
            r.cmd('_GEN_PRESET GEN=bricks ACTION=save NAME=New')
            self.assertEqual('broken legacy data',sv['bricks_user_presets'])
            self.assertTrue(any('Nothing overwritten' in (n or '') for n in notices))
            before={'Original':{'brick_scale':125}}
            sv['bricks_user_presets']=deepcopy(before)
            def fail(_):raise RuntimeError('simulated save failure')
            r.register('SAVE_VARIABLE',fail,extended=True)
            with self.assertLogs(level='ERROR'):
                with self.assertRaises(RuntimeError):r.cmd('_GEN_PRESET GEN=bricks ACTION=save NAME=New')
            self.assertEqual(before,sv['bricks_user_presets'])

    def test_full_preset_name_spaces_never_overwrite_existing_user_data(self):
        from test_release43_flow_sd import Rig
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('_PACE',lambda c:None,extended=True)
            notices=[];r.register('NOTIFY',lambda c:notices.append(c.get('TEXT')),extended=True)
            sv=r.p['save_variables']['variables']
            for gen in ('bricks','texture'):
                if gen=='texture':
                    names=['Full%02d' % i for i in range(1,200)]
                    value=lambda i:{'texture_amp':i+1000}
                else:
                    names=['Full']+['Full_%d' % i for i in range(2,200)]
                    value=lambda i:{'brick_scale':i+1000}
                key=gen+'_user_presets';sv[key]={name:value(i) for i,name in enumerate(names)}
                before=deepcopy(sv[key]);r.events.clear();notices.clear()
                r.cmd('_GEN_PRESET GEN=%s ACTION=save NAME=Full' % gen)
                self.assertEqual(before,sv[key])
                self.assertTrue(any('Nothing overwritten' in (n or '') for n in notices))
                self.assertFalse(any(name=='SAVE_VARIABLE' for name,_ in r.events))
                # The final available name is usable, not spuriously blocked.
                del sv[key][names[-1]]
                r.cmd('_GEN_PRESET GEN=%s ACTION=save NAME=Full' % gen)
                self.assertIn(names[-1],sv[key])
                for old in names[:-1]:self.assertEqual(before[old],sv[key][old])

    def test_bricks_preset_saves_and_restores_scale_without_touching_jobs(self):
        from test_release43_flow_sd import Rig
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('_PACE',lambda c:None,extended=True)
            sv=r.p['save_variables']['variables']
            sv.update(brick_mode='BY_LAYER',brick_scale=125,brick_count=3,brick_jobs='B1x1:2')
            r.cmd('_GEN_PRESET GEN=bricks ACTION=save NAME=ScaleTest')
            self.assertEqual(125,sv['bricks_user_presets']['ScaleTest']['brick_scale'])
            sv.update(brick_scale=200,brick_jobs='B2x2:1')
            r.cmd('_GEN_PRESET GEN=bricks ACTION=load SLOT=0')
            self.assertEqual(125,sv['brick_scale'])
            self.assertEqual('B2x2:1',sv['brick_jobs'])

    def test_preset_info_and_unknown_action_are_single_valid_messages(self):
        from test_release43_flow_sd import Rig
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d)
            r.p['save_variables']['variables']['frame_user_presets']={'P0':{'frame_w':1},'P1':{'frame_w':2}}
            notices=[]
            r.register('NOTIFY',lambda c:notices.append(c.get('TEXT')),extended=True)
            r.cmd('_GEN_PRESET GEN=frame ACTION=info')
            messages=[params['MSG'] for name,params in r.events if name=='RESPOND']
            self.assertEqual(1,len(messages))
            self.assertIn('2 your own',messages[0]);self.assertIn('names: P0, P1',messages[0])
            r.cmd('_GEN_PRESET GEN=frame ACTION=invalid')
            self.assertEqual(['Preset engine: ACTION=save|load|delete|page|info|cleanup'],notices)

    def test_curated_library_unique_and_seam_and_user_presets_preserved(self):
        # Curated source commit 01c4b1c removed repetitive soft copies, not
        # pattern implementations or the separately exposed seam library.
        text=(ROOT/'macros/17_generator.cfg').read_text()
        expected=json.loads((ROOT/'testfixtures/texture_curated_01c4b1c.json').read_text())
        parsed={}
        for key in ('texture_lib','texture_lib_seam'):
            raw=re.search(r'^variable_'+key+r': (.+)$',text,re.M)[1]
            node=ast.parse(raw,mode='eval').body
            self.assertIsInstance(node,ast.Dict)
            names=[ast.literal_eval(k) for k in node.keys]
            self.assertEqual(len(names),len(set(names)),key)  # detect duplicate literal keys
            parsed[key]=ast.literal_eval(node)
            self.assertEqual(expected[key],parsed[key],key)
            canonical=[json.dumps(v,sort_keys=True) for v in parsed[key].values()]
            self.assertEqual(len(canonical),len(set(canonical)),key)
        lib,seam=parsed['texture_lib'],parsed['texture_lib_seam']
        self.assertEqual(102,len(lib));self.assertEqual(10,len(seam))
        self.assertFalse(set(lib)&set(seam))
        counts=Counter(p['texture_pattern'] for p in lib.values())
        self.assertEqual(set(counts.values()),{1})
        self.assertFalse(any(name.endswith(' sanft') for name in lib))
        seam_counts=Counter(p['texture_pattern'] for p in seam.values())
        self.assertEqual({'SEAM_BARK','SEAM_RIDGE','SEAM_NIET','SEAM_SUTURE','SEAM_ZIP'},set(seam_counts))
        self.assertEqual({2},set(seam_counts.values()))
        for name,preset in seam.items():
            if name.endswith(' sanft'):continue
            softer=seam[name+' sanft']
            self.assertEqual(preset['texture_pattern'],softer['texture_pattern'])
            self.assertLess(softer['texture_amp'],preset['texture_amp'])

        # Real macro and parser: a user variant stays on its own shelf through
        # save and library/seam loads; no print or selection is invoked.
        from test_release43_flow_sd import Rig
        from copy import deepcopy
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.register('_PACE',lambda c:None,extended=True)
            saved=r.p['save_variables']['variables']
            user={'MeinLook':{'texture_mode':'BUMPS','texture_pattern':'WAVES','texture_amp':0.123}}
            saved['texture_user_presets']=deepcopy(user)
            saved.update(texture_mode='BUMPS',texture_pattern='RIDGES',texture_amp=0.31)
            originals=deepcopy(r.p['gcode_macro _GEN_PRESET'])
            r.cmd('_GEN_PRESET GEN=texture ACTION=save NAME=Eigener')
            self.assertEqual(user['MeinLook'],saved['texture_user_presets']['MeinLook'])
            self.assertIn('Eigener01',saved['texture_user_presets'])
            for shelf in ('lib','seam','user'):
                before=deepcopy(saved['texture_user_presets'])
                r.cmd('_GEN_PRESET GEN=texture ACTION=load SRC='+shelf+' SLOT=0')
                self.assertEqual(before,saved['texture_user_presets'])
                expected_shelf = {'lib': lib, 'seam': seam, 'user': before}[shelf]
                self.assertEqual(saved['texture_preset_name'], sorted(expected_shelf, key=str.lower)[0])
            self.assertEqual(originals,r.p['gcode_macro _GEN_PRESET'])
            # Cleanup must persist a dictionary, not a shell-quoted string.
            # A second operation proves the resulting shelf is still usable.
            saved['texture_user_presets'] = {
                'OwnA': {'texture_pattern': 'RIDGES', 'texture_amp': 0.314},
                'OwnB': {'texture_pattern': 'RIDGES', 'texture_amp': 0.314},
                'Other': {'texture_pattern': 'WAVES', 'texture_amp': 0.527},
            }
            r.cmd('_GEN_PRESET GEN=texture ACTION=cleanup')
            self.assertIsInstance(saved['texture_user_presets'], dict)
            self.assertEqual(set(saved['texture_user_presets']), {'OwnA', 'Other'})
            r.cmd('_GEN_PRESET GEN=texture ACTION=save NAME=AfterCleanup')
            self.assertEqual(set(saved['texture_user_presets']),
                             {'OwnA', 'Other', 'AfterCleanup01'})
            self.assertFalse(any(n in ('SDCARD_PRINT_FILE','_SELECT_FILE','M24') for n,_ in r.events))


if __name__=='__main__':unittest.main()
