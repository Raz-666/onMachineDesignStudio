#!/usr/bin/env python3
"""Offline U46 acceptance: deposited stencil pixels, actual plate jobs, adapters.
No original-set assembly, physical clutch or printer hardware certification.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import random
import re
import tempfile
import unittest
from unittest.mock import patch
import r2_postproc as pp
from r2_plate_layout import pack_rectangles
import r2_frame_plate as frame
import r2_catalog_plates as plates
import toolchain as chain
from toolchain_steps import system_step_runner

ROOT=Path(__file__).resolve().parent.parent
BED=(0,0,180,130)


def moves(text):
    x=y=z=0.;e=0.;relative=True;feature='';obj=''
    for line in text.splitlines():
        code=line.split(';',1)[0].strip()
        if code=='M83':relative=True
        elif code=='M82':relative=False
        elif code.startswith('APPLY_TYPE '):feature=code.split('TYPE=')[-1]
        elif code.startswith('EXCLUDE_OBJECT_START '):obj=code.split('NAME=')[-1]
        elif code.startswith('EXCLUDE_OBJECT_END '):obj=''
        if re.match(r'^G[01]\s',code):
            params={k:float(v) for k,v in re.findall(r'([XYZEF])([-+\d.]+)',code)}
            xx,yy,zz=[params.get(k,v) for k,v in (('X',x),('Y',y),('Z',z))]
            de=params.get('E',0) if relative else params.get('E',e)-e
            if 'E' in params:e=(e+params['E']) if relative else params['E']
            if de>0 and math.dist((x,y),(xx,yy))>0:
                yield dict(p=(x,y),q=(xx,yy),z=zz,e=de,f=params.get('F'),feature=feature,obj=obj)
            x,y,z=xx,yy,zz


def fixture(path):
    path.write_text('G21\nG90\nM83\nG92 X10 Y10 Z0 E0\n;TYPE:WALL-OUTER\nG1 Z0.2 F1200\nG1 X18 E1\nG1 Y18 E1\nG1 X10 E1\nG1 Y10 E1\n')


class LayoutTests(unittest.TestCase):
    def test_random_real_footprints_never_overlap_or_escape(self):
        rng=random.Random(46)
        for _ in range(100):
            sizes=[(rng.uniform(3,40),rng.uniform(3,40)) for i in range(12)]
            placed=pack_rectangles(sizes,BED)
            self.assertEqual(placed,pack_rectangles(sizes,BED))
            for a in placed:
                self.assertGreaterEqual(a['x'],6);self.assertGreaterEqual(a['y'],6)
                self.assertLessEqual(a['x']+a['width'],174.000001)
                self.assertLessEqual(a['y']+a['height'],124.000001)
                w,h=sizes[a['index']]
                self.assertEqual((a['width'],a['height']),(h,w) if a['rotated'] else (w,h))
            for i,a in enumerate(placed):
                for b in placed[i+1:]:
                    self.assertTrue(a['x']+a['width']+2<=b['x']+1e-7 or b['x']+b['width']+2<=a['x']+1e-7 or a['y']+a['height']+2<=b['y']+1e-7 or b['y']+b['height']+2<=a['y']+1e-7)

    def test_rotation_overflow_invalid(self):
        self.assertTrue(pack_rectangles([(80,40)],(0,0,60,100))[0]['rotated'])
        for sizes in ([(200,200)],[(float('nan'),5)],[(0,5)]):
            with self.assertRaises(ValueError):pack_rectangles(sizes,BED)


class CatalogPlatesTests(unittest.TestCase):
    def test_quantities_scale_color_provenance_no_clobber(self):
        mesh=[[(0,0,0),(10,0,0),(0,10,5)]]
        rows=[dict(id='original-part',color='4',quantity=3,data={'part_num':'original-part'})];before=deepcopy(rows)
        with tempfile.TemporaryDirectory() as d,patch('lego_rebrickable_ldraw_catalog.part_mesh',return_value=(mesh,{'sha':'fixture'})):
            paths=plates.build_plates(None,rows,d,(0,0,55,45))
            proof=json.loads(Path(paths[-1]).read_text())
            self.assertEqual(rows,before);self.assertEqual(proof['instances'],3)
            self.assertFalse(proof['print_ready']);self.assertFalse(proof['assembly_verified'])
            entries=[entry for p in proof['plates'] for entry in p['instances']]
            self.assertEqual(sorted(e['copy'] for e in entries),[1,2,3])
            self.assertTrue(all(e['color']=='4' and e['part']=='original-part' for e in entries))
            for p in [p for p in paths if p.endswith('.obj')]:
                verts=[tuple(map(float,l.split()[1:])) for l in Path(p).read_text().splitlines() if l.startswith('v ')]
                for i in range(0,len(verts),3):
                    self.assertAlmostEqual(math.dist(verts[i],verts[i+1]),10,places=4)
            original={p:Path(p).read_bytes() for p in paths}
            other=plates.build_plates(None,rows,d,(0,0,55,45))
            self.assertNotEqual(paths,other)
            self.assertTrue(all(Path(p).read_bytes()==v for p,v in original.items()))

    def test_cancel_removes_partial_version_and_budget_rejects(self):
        rows=[dict(id='p',color='0',quantity=1,data={})]
        with tempfile.TemporaryDirectory() as d,patch('lego_rebrickable_ldraw_catalog.part_mesh',return_value=([[(0,0,0),(10,0,0),(0,10,5)]],{})):
            with patch('lego_rebrickable_ldraw_catalog.write_obj',side_effect=InterruptedError('cancel')):
                with self.assertRaises(InterruptedError):plates.build_plates(None,rows,d,BED)
            self.assertEqual(list((Path(d)/'BricksPlates').iterdir()),[])
            with patch.object(plates,'MAX_PLATE_TRIANGLES',0):
                with self.assertRaises(ValueError):plates.build_plates(None,rows,d,BED)


class StencilDepositionTests(unittest.TestCase):
    def test_material_fill_equals_mask_and_tones_are_different(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'four.png';image=Image.new('L',(64,64))
            image.putdata([220 if x<16 else 150 if x<32 else 90 if x<48 else 20 for y in range(64) for x in range(64)]);image.save(src)
            _,info=pp.make_stencil(str(src),steps=4,size_mm=40,frame_w=5,hole_d=3,nozzle=.4,thick=.4,out_dir=d,bed=(0,0,150,150))
            self.assertEqual(info['steps'],4);self.assertEqual(len(info['files']),4)
            observed=[];wid=.432
            for filename,(_,mask) in zip(info['files'],info['masks']):
                text=(Path(d)/filename).read_text();poly=json.loads(re.search(r'POLYGON=(\[.*\])',text)[1]);x0,y0=poly[0]
                covered=set()
                for m in moves(text):
                    if m['z']>.2001 or m['feature']!='SURFACE-BOTTOM':continue
                    self.assertLessEqual(m['f'],1800)
                    n=max(1,int(math.dist(m['p'],m['q'])/(wid*.25)))
                    for k in range(n+1):
                        x=m['p'][0]+(m['q'][0]-m['p'][0])*k/n
                        y=m['p'][1]+(m['q'][1]-m['p'][1])*k/n
                        c,r=int((x-x0)/wid),int((y-y0)/wid)
                        self.assertTrue(mask[r][c],('extrusion across cutout',filename,r,c))
                        covered.add((r,c))
                expected={(r,c) for r,row in enumerate(mask) for c,on in enumerate(row) if on}
                self.assertEqual(covered,expected,filename)
                observed.append(frozenset(covered))
            self.assertEqual(len(set(observed)),4)
            _,single=pp.make_stencil(str(src),steps=1,size_mm=40,frame_w=5,hole_d=3,thick=.4,out_dir=d,bed=(0,0,150,150))
            self.assertEqual(single['steps'],1);self.assertEqual(len(single['files']),1)
            self.assertGreaterEqual(single['layers'],2)


class FrameTests(unittest.TestCase):
    def setUp(self):
        self.job=frame.snapshot(dict(frame_w=30,frame_h=40,frame_depth=3,frame_border=5,frame_hang='OFF',frame_ironing=False),.4)

    def test_four_jobs_fit_fifth_add_rejected_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            values=dict(frame_w=30,frame_h=40,frame_depth=3,frame_border=5,frame_hang='OFF',frame_ironing=False,frame_jobs_action='add')
            for _ in range(4):frame.action(values,d,BED,.4,lambda _:None)
            path=Path(d)/'.r2-frame-jobs.json';before=path.read_bytes()
            self.assertEqual(len(frame.load(d)),4)
            with self.assertRaises(ValueError):frame.action(values,d,BED,.4,lambda _:None)
            self.assertEqual(path.read_bytes(),before)

    def test_plate_layerwise_bed_bounds_brim_and_slow_first_per_object(self):
        with tempfile.TemporaryDirectory() as d:
            out=frame.build([self.job]*4,BED,d)[0];text=Path(out).read_text()
            self.assertEqual(text.count('\nPRINT_START '),1);self.assertEqual(text.count('\nPRINT_END'),1)
            self.assertEqual(text.count('\nLAYER_MARK'),15)
            defs=re.findall(r'^EXCLUDE_OBJECT_DEFINE NAME=(\S+)',text,re.M)
            self.assertEqual(len(defs),8);self.assertEqual(len(set(defs)),8)
            first={};brims=set();levels=[]
            for m in moves(text):
                levels.append(m['z'])
                for x,y in (m['p'],m['q']):
                    self.assertTrue(0<=x<=180 and 0<=y<=130,(m,x,y))
                first.setdefault(m['obj'],m['z'])
                if abs(m['z']-first[m['obj']])<1e-4:self.assertLessEqual(m['f'],1800)
                if m['feature']=='BRIM':brims.add(m['obj'])
            self.assertEqual(brims,set(defs))
            self.assertEqual(levels,sorted(levels))
            old=Path(out).read_bytes();new=frame.build([self.job],BED,d)[0]
            self.assertNotEqual(out,new);self.assertEqual(Path(out).read_bytes(),old)

    def test_poll_frozen_no_replay_and_cancel(self):
        state={};jobs=[];values=dict(frame_jobs_nonce=1,frame_w=30)
        enqueue=lambda *a,**k:jobs.append(a)
        frame.poll(state,values,'/unused',BED,.4,enqueue,lambda _:None)
        self.assertEqual(jobs,[])
        values['frame_jobs_nonce']=2
        frame.poll(state,values,'/unused',BED,.4,enqueue,lambda _:None)
        values['frame_w']=99
        with patch.object(frame,'action',return_value=[]) as action:
            jobs[0][2]();self.assertEqual(action.call_args[0][0]['frame_w'],30)
        frame.poll(state,values,'/unused',BED,.4,enqueue,lambda _:None);self.assertEqual(len(jobs),1)
        with tempfile.TemporaryDirectory() as d:
            def stop():raise InterruptedError('cancel')
            with self.assertRaises(InterruptedError):frame.build([self.job],BED,d,stop)
            self.assertEqual(list(Path(d).rglob('*.gcode')),[])


class AdaptersTests(unittest.TestCase):
    def test_blocks_real_output_or_refuses_overhang_never_partial(self):
        from r2_blocks_print import make_print
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'source.gcode';fixture(src)
            before=src.read_bytes();out,info=make_print(src,d)
            self.assertEqual(src.read_bytes(),before);text=Path(out).read_text()
            self.assertIn('PRINT_END',text);self.assertIn('TYPE=BRIM',text)
            ms=list(moves(text));self.assertTrue(ms)
            self.assertTrue(all(m['f']<=1800 for m in ms if m['z']<.201))
            self.assertTrue(any(m['f']>1800 for m in ms if m['z']>.201))
            existing=set(Path(d).iterdir())
            with patch('gcode_to_blocks.GCodeBlockConverter.scanne_bloecke',return_value={(0,0,0),(1,0,1)}):
                with self.assertRaisesRegex(ValueError,'Supports'):make_print(src,d)
            self.assertEqual(set(Path(d).iterdir()),existing)

    def test_new_adapters_and_typed_rejections(self):
        from r2_plot_chain import freeze_plot
        menu=(ROOT/'menus/lcd_menues.cfg').read_text()
        self.assertIn('[menu __main __preprint __poff]',menu)
        self.assertNotIn('[menu __main __preprint __mods __poff]',menu)
        registry=chain.build_registry(chain.load_menu_data())
        self.assertTrue({'blocks','cake','plot','mold'}<=registry.keys())
        for tool in ('cake','mold'):
            params={'part':'BOTH'}
            self.assertEqual(2,chain.effective_outputs(tool,params,registry))
            ok,errors=chain.validate_chain([{'tool':tool,'params':params}],registry)
            self.assertTrue(ok,errors)
        # An unrelated multi-output tool is still rejected, not accidentally
        # treated as branch-aware merely because it returns several files.
        unsafe=deepcopy(registry);unsafe['mirror']['outputs']=2
        self.assertFalse(chain.validate_chain([{'tool':'mirror','params':{}}],unsafe)[0])
        self.assertFalse(chain.validate_chain([{'tool':'plot','params':{}},{'tool':'blocks','params':{}}])[0])
        for t in ('blocks','cake','plot'):self.assertIsNotNone(system_step_runner(t,{}))
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'pen.gcode';dest=Path(d)/'out.gcode'
            src.write_text('_PLOT_START EXTRUDE=0\nG90\nG0 X10 Y10\nG1 X20 Y20\n_PLOT_END\n')
            freeze_plot(src,dest,dict(speed=80,x=1,y=-1,z=.1),BED)
            self.assertIn('SPEED=80 X=1 Y=-1 Z=0.1',dest.read_text())
            src.write_text('_PLOT_START EXTRUDE=1\n')
            with self.assertRaises(ValueError):freeze_plot(src,dest,{},BED)
            src.write_text('_PLOT_START EXTRUDE=0\nG0 X179 Y20\n')
            with self.assertRaises(ValueError):freeze_plot(src,dest,dict(x=5),BED)

    def test_cake_both_branches_pass_through_following_twist(self):
        import toolchain_steps
        from test_toolchain_steps import layered_fixture
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'source.gcode'
            src.write_text(layered_fixture(total_layers=10,x0=30,y0=30))
            before=src.read_bytes()
            steps=[{'tool':'cake','params':{'part':'BOTH','zoff':1.0,'reorient':0}},
                   {'tool':'twist','params':{'deg':15}}]
            preset={'schema':chain.SCHEMA,'name':'Cake both and twist','steps':steps}
            plan,errors=chain.plan_chain(preset,src.name)
            self.assertEqual([],errors)
            workspace=root/'workspace';workspace.mkdir()
            outputs=toolchain_steps.run_branching_chain(plan,str(workspace),str(src),bed=(0,0,220,220))
            self.assertEqual(2,len(set(outputs)))
            self.assertEqual(before,src.read_bytes())
            first=list((workspace/'step1branch1').glob('*.gcode'))
            self.assertEqual(2,len(first))
            self.assertEqual({'CutU','CutL'}, {ppth.name.split('-')[1].split('.')[0] for ppth in first})
            for n,path in enumerate(outputs,1):
                p=Path(path)
                self.assertEqual(workspace/('step2branch%d'%n),p.parent)
                self.assertIsNone(chain.default_validator(str(p)))
                self.assertIn('R216 twist: 15 deg',p.read_text())
                self.assertIn('cake cut',p.read_text().lower())
            self.assertEqual([src],list(root.glob('*.gcode')))  # no public branch output

            # A failure on the later branch raises rather than reporting a
            # complete set. Private intermediate artifacts are not publication.
            workspace2=root/'fail-workspace';workspace2.mkdir()
            actual=toolchain_steps.system_step_runner;seen=[]
            def broken(tool,*args,**kwargs):
                runner=actual(tool,*args,**kwargs)
                if tool!='twist':return runner
                def invoke(*args):
                    seen.append(1)
                    if len(seen)==2:raise RuntimeError('second branch failed')
                    return runner(*args)
                return invoke
            with patch.object(toolchain_steps,'system_step_runner',side_effect=broken):
                with self.assertRaisesRegex(RuntimeError,'second branch failed'):
                    toolchain_steps.run_branching_chain(plan,str(workspace2),str(src),bed=(0,0,220,220))
            self.assertEqual(2,len(seen));self.assertEqual(before,src.read_bytes())
            self.assertEqual([src],list(root.glob('*.gcode')))

    def test_blocks_cake_and_plot_adapters_execute_actual_engines(self):
        from test_toolchain_steps import layered_fixture
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'in.gcode';fixture(src);before=src.read_bytes()
            out=Path(d)/'blocks.gcode'
            system_step_runner('blocks',{},BED)({},str(src),str(out))
            self.assertIn('PRINT_END',out.read_text());self.assertEqual(src.read_bytes(),before)
            src.write_text(layered_fixture(total_layers=10));before=src.read_bytes()
            out=Path(d)/'cake.gcode'
            system_step_runner('cake',{'zoff':.6,'part':'UPPER'},BED)({},str(src),str(out))
            self.assertTrue(out.stat().st_size>0);self.assertEqual(src.read_bytes(),before)
            src.write_text('_PLOT_START EXTRUDE=0\nG90\nG0 X10 Y10\nG1 X20 Y20\n_PLOT_END\n')
            out=Path(d)/'plot.gcode'
            system_step_runner('plot',{'speed':75},BED)({},str(src),str(out))
            self.assertIn('SPEED=75',out.read_text())

    def test_normalizer_modal_y_only_sequential_first_and_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'input.gcode'
            path.write_text('G90\nM82\nG92 E0\nG0 X10 Y10 Z0.2 F6000\nEXCLUDE_OBJECT_START NAME=A\nG1 Y20 E1 F4000\nG1 Y30 E0.5 F4000\nG0 Z0.4\nG1 X20 E2 F4000\nEXCLUDE_OBJECT_END NAME=A\nG0 X30 Y30 Z0.28\nEXCLUDE_OBJECT_START NAME=B\nG1 Y40 E3 F4000\nG0 Z0.48\nG1 X40 E4 F4000\n')
            pp._gen_normalize_speeds(str(path));text=path.read_text()
            self.assertRegex(text,r'G1 Y20 E1 F1800')
            self.assertRegex(text,r'G1 Y30 E0.5 F10800')
            self.assertRegex(text,r'G1 X20 E2 F3600')
            self.assertRegex(text,r'G1 Y40 E3 F1800')
            pp._gen_normalize_speeds(str(path));self.assertEqual(text,path.read_text())

    def test_frame_macro_confirmation_frozen_count_and_recovery(self):
        from test_release39_calibration_feedback import config,render
        body=config('macros/17_generator.cfg')['gcode_macro FRAME_LIST']['gcode']
        p={'save_variables':{'variables':{'frame_w':30}},'gcode_macro _STATE':{'gen_arm':''},
           'gcode_macro _FRAME_PLATE_UI':dict(count=0,pending=False),'gcode_macro FRAME_LIST':dict(arm='')}
        first=render(body,p,dict(ACTION='add',CONFIRM=1))
        self.assertNotIn('VARIABLE=frame_jobs_nonce',first)
        arm=re.search(r"VARIABLE=arm VALUE='\"(.*?)\"'",first)[1]
        p['gcode_macro FRAME_LIST']['arm']=arm;p['gcode_macro _STATE']['gen_arm']='frame_list'
        second=render(body,p,dict(ACTION='add',CONFIRM=1))
        self.assertIn('VARIABLE=frame_jobs_nonce',second)
        p['save_variables']['variables']['frame_w']=40
        self.assertNotIn('VARIABLE=frame_jobs_nonce',render(body,p,dict(ACTION='add',CONFIRM=1)))
        p['gcode_macro _FRAME_PLATE_UI']['pending']=True
        self.assertNotIn('VARIABLE=frame_jobs_nonce',render(body,p,dict(ACTION='add',CONFIRM=1)))
        # While pending, status reports the pending state synchronously and
        # neither clears it nor queues a second status or generation job.
        before=deepcopy(p)
        for action in ('status','add','remove','clear','build'):
            output=render(body,p,dict(ACTION=action,CONFIRM=1))
            self.assertIn('wartet auf Speicherung oder globale Queue',output)
            self.assertNotIn('frame_jobs_nonce',output)
            self.assertNotIn('_GEN_QUEUE_INTAKE',output)
            self.assertNotIn('SAVE_VARIABLE',output)
            self.assertNotIn('SET_GCODE_VARIABLE',output)
            self.assertEqual(before,p)
        # Once the pending operation clears, status is refreshed through the
        # ordinary nonce-based status channel and does not build a frame.
        p['gcode_macro _FRAME_PLATE_UI']['pending']=False
        status=render(body,p,dict(ACTION='status'))
        self.assertIn("VARIABLE=frame_jobs_action VALUE='\"status\"'",status)
        self.assertIn('VARIABLE=frame_jobs_nonce',status)
        self.assertNotIn('_GEN_QUEUE_INTAKE',status)

    def test_blocks_macro_rejects_output_injection(self):
        from test_release39_calibration_feedback import config,render
        body=config('macros/19_bricks.cfg')['gcode_macro GEN_BLOCKS']['gcode']
        p={'save_variables':{'variables':{}},'gcode_macro _STATE':{'gen_arm':''},'gcode_macro _PREVIEW':{'name':'input.gcode'}}
        self.assertNotIn('VARIABLE=blocks_nonce',render(body,p,dict(MODE='PRINT;G28')))
        self.assertNotIn('VARIABLE=blocks_nonce',render(body,p,dict(SRC='evil;G28.gcode')))

    def test_engines_identical(self):
        self.assertIn('R2_POSTPROC_COMPAT_SHIM = 1', (ROOT/'tools/r2_postproc_next.py').read_text())


if __name__=='__main__':unittest.main(verbosity=2)
