#!/usr/bin/env python3
import copy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
import wave
from botanicals_modul import BotanicalsManager, _erstelle_standard_katalog
from r2_botanicals import export_plan
from r2_brick_fit import brick_fit
from gcode_to_blocks import BlockSettings, GCodeBlockConverter
from r2_extra_generators import run_export
from r2_voice_library import PHRASES, phrase_tokens
from r2_audio_synth import synthesize, RATE
from test_calibration_and_pause_guards import load_macro, render_gcode

ROOT=Path(__file__).resolve().parent.parent


class IntegrationTests(unittest.TestCase):
    def test_all_plants_preserve_counts_and_real_pdf_suffix(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(len(_erstelle_standard_katalog()),25)
            for plant in _erstelle_standard_katalog():
                for posture in ('gerade','geneigt','haengend'):
                    p,data=export_plan(d,plant,posture,1,.6,.16,(10,10,230,230))
                    self.assertFalse(data['print_ready'])
                    actual=sum(len(pl['bauteile']) for pl in data['platten'])
                    expected=sum(row['count'] for row in data['missing_geometry'])
                    self.assertEqual(actual,expected)
                    self.assertTrue(p.with_name('assembly.pdf').read_bytes().startswith(b'%PDF-'))
                    self.assertFalse(list(p.parent.glob('*.gcode')))

    def test_oversize_fails_instead_of_silent_part_drop(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                export_plan(d,'orchidee','gerade',1,.6,.16,(0,0,60,60))

    def test_fit_matches_supplied_formulas(self):
        for nozzle in (.25,.4,.6,.8,1.0):
            p=brick_fit(nozzle,min(.16,nozzle*.5))
            play=round(max(.06,min(.14,nozzle*.18)),3)
            self.assertEqual(p['pitch'],8.)
            self.assertEqual(p['stud_h'],1.7)
            self.assertEqual(p['axle_d'],4.8)
            self.assertEqual(p['pin_hole_d'],4.85)
            self.assertEqual(p['body_play'],play)
            self.assertEqual(p['stud_d'],round(4.8-play*.5,3))
        for nozzle in (0,float('nan'),2):
            with self.assertRaises(ValueError): brick_fit(nozzle)

    def convert(self,body,include=False):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name);src=root/'source.gcode';src.write_text(body)
        before=hashlib.sha256(src.read_bytes()).hexdigest()
        conv=GCodeBlockConverter(BlockSettings(src,1,1,1,root,include))
        return conv,src,before

    def test_relative_missing_axes_and_retract_do_not_create_false_voxels(self):
        conv,src,before=self.convert('G21\nG90\nM83\nG92 X10 Y20 Z0 E0\n;TYPE:WALL-OUTER\nG91\nG1 X2 E1\nG1 E-1\nG1 Y2 E1\nG1 Y1 E1\n')
        cells=conv.scanne_bloecke()
        self.assertTrue(all(10<=x<=12 and 20<=y<=23 for x,y,z in cells))
        self.assertNotIn((12,21,0),cells)  # moving unretract alone deposits nothing
        path=conv.exportiere_stl();raw=path.read_bytes();n=struct.unpack('<I',raw[80:84])[0]
        self.assertEqual(len(raw),84+50*n)
        self.assertEqual(before,hashlib.sha256(src.read_bytes()).hexdigest())
        self.assertFalse(list(path.parent.glob('*.gcode')))
        from r2_job_service import validate_job_output
        self.assertTrue(validate_job_output(path, root_dir=self.tmp.name)['ok'])

    def test_aux_removed_and_unknown_or_arc_rejected(self):
        header='G21\nG90\nM83\nG92 X0 Y0 Z0 E0\n'
        conv,_,_=self.convert(header+';TYPE:SUPPORT\nG1 X4 E1\n;TYPE:WALL-OUTER\nG1 Y3 E1\n')
        conv.scanne_bloecke();self.assertEqual(conv.skipped_aux,1)
        self.assertTrue(all(c[0]==4 for c in conv.objekt_bloecke))
        for extra in ('M999\n','G2 X4 Y0 I2 J0 E1\n','G1 X4 E1\n'):
            conv,_,_=self.convert(header+extra)
            with self.assertRaises(ValueError): conv.scanne_bloecke()

    def test_legacy_blocks_print_entry_delegates_to_integrated_generator(self):
        body='G21\nG90\nM83\nG92 X0 Y0 Z0 E0\n;TYPE:WALL-OUTER\nG1 X4 E1\n'
        conv,src,before=self.convert(body)
        output=conv.erzeuge_block_gcode(nozzle=.4,layer_h=.2)
        text=output.read_text()
        self.assertIn('R2 BLOCKS supported occupancy print',text)
        self.assertIn('PRINT_END',text)
        self.assertEqual(before,hashlib.sha256(src.read_bytes()).hexdigest())
        self.assertNotEqual(output,src)

    def test_blocks_missing_shapely_explains_system_dependency(self):
        import builtins
        from unittest.mock import patch
        real=builtins.__import__
        def without_shapely(name,*args,**kwargs):
            if name.startswith('shapely'): raise ModuleNotFoundError(name)
            return real(name,*args,**kwargs)
        conv,_,_=self.convert('G21\nG90\nM83\nG92 X0 Y0 Z0 E0\n;TYPE:WALL-OUTER\nG1 X4 E1\n')
        with patch('builtins.__import__',side_effect=without_shapely):
            with self.assertRaisesRegex(RuntimeError,'python3-shapely'):
                conv.erzeuge_block_gcode()

    def test_blocks_cli_print_option_generates_file(self):
        import os,subprocess,sys
        conv,src,before=self.convert('G21\nG90\nM83\nG92 X0 Y0 Z0 E0\n;TYPE:WALL-OUTER\nG1 X4 E1\n')
        root=Path(self.tmp.name)
        env=dict(os.environ,PYTHONPATH=str(Path(__file__).resolve().parent)+os.pathsep+os.environ.get('PYTHONPATH',''))
        run=subprocess.run([sys.executable,str(Path(__file__).with_name('gcode_to_blocks.py')),
                            str(src),'--out',str(root),'--x','1','--y','1','--z','1',
                            '--print','--nozzle','.4','--layer-height','.2'],
                           text=True,capture_output=True,env=env,check=True)
        out=Path(run.stdout.strip().splitlines()[-1])
        self.assertTrue(out.is_file())
        self.assertIn('PRINT_END',out.read_text())
        self.assertEqual(before,hashlib.sha256(src.read_bytes()).hexdigest())

    def test_source_escape_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                run_export('blocks',{'blocks_src':'../../outside.gcode'},d,.6,(0,0,220,220))

    def test_all_voice_variants_are_bounded_and_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            hashes=set()
            for name,choices in PHRASES.items():
                for index in range(len(choices)):
                    tokens=phrase_tokens(name,index)
                    p=Path(d)/'voice.wav';synthesize(tokens,p)
                    with wave.open(str(p)) as w:
                        self.assertLess(w.getnframes(),RATE*8+1)
                        self.assertEqual(w.getsampwidth(),2)
                    hashes.add(hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertGreater(len(hashes),30)
            synthesize(phrase_tokens('r2_start',0,True),Path(d)/'theme.wav')

    def test_named_host_and_missing_host_never_touch_mcu_beeper(self):
        # Set tunes explicitly like Klipper exposes macro variables.
        body=load_macro('macros/02_sounds.cfg','gcode_macro _SOUND_LIB')
        body="{% set tunes = {'r2_happy':'1000:100'} %}\n"+body
        for source in ('klinke','hdmi'):
            for installed in (True,False):
                printer={'save_variables':{'variables':{'audio_source':source}},
                         'configfile':{'settings':{'gcode_shell_command r2_audio_play':{}} if installed else {}},
                         'gcode_macro _STATE':{'mode':'idle'}}
                result=render_gcode(body,printer,{'NAME':'r2_happy'})
                self.assertFalse(any('SET_PIN' in r or r.startswith('M300') or r.startswith('G4') for r in result))
                if installed:self.assertTrue(any('voice r2_happy' in r for r in result))
                else:self.assertTrue(any('unavailable' in r for r in result))

    def test_idle_guards(self):
        body=load_macro('macros/02_sounds.cfg','delayed_gcode _R2_IDLE_VOICE_TICK')
        base={'save_variables':{'variables':{'sound_idle_on':True,'audio_source':'klinke'}},
              'gcode_macro _R2_IDLE_VOICE':{'minutes':29,'next_after':30},
              'configfile':{'settings':{'gcode_shell_command r2_audio_play':{}}},
              'gcode_macro _STATE':{'mode':'idle'},'print_stats':{'state':'standby'},
              'idle_timeout':{'state':'Idle'},'extruder':{'target':0,'temperature':25},
              'heater_bed':{'target':0,'temperature':25}}
        self.assertTrue(any('voice r2_idle' in r for r in render_gcode(body,base)))
        mutations=[('print_stats','state','printing'),('print_stats','state','paused'),
                   ('idle_timeout','state','Ready'),('extruder','target',200),
                   ('extruder','temperature',80),('heater_bed','temperature',55),
                   ('gcode_macro _STATE','mode','homing'),
                   ('gcode_macro _R2_IDLE_VOICE','minutes',28)]
        for section,key,value in mutations:
            p=copy.deepcopy(base);p[section][key]=value
            self.assertFalse(any('RUN_SHELL_COMMAND' in r for r in render_gcode(body,p)))
        for key,value in [('audio_source','beep'),('sound_on',False),('sound_idle_on',False)]:
            p=copy.deepcopy(base);p['save_variables']['variables'][key]=value
            self.assertFalse(any('RUN_SHELL_COMMAND' in r for r in render_gcode(body,p)))

    def test_hollow_stud_does_not_double_extrude_same_ring(self):
        import r2_postproc as pp
        import re
        with tempfile.TemporaryDirectory() as d:
            path,info=pp.make_bricks([('B1x1',1)],layer_h=.2,nozzle=.6,out_dir=d,brim=0)
            text=Path(path).read_text()
            self.assertIn('body n*8.0-0.108',text)
            self.assertIn('stud O4.746',text)
            last=text.split(';LAYER_CHANGE')[-1]
            part=last.split('EXCLUDE_OBJECT_START NAME=')[1].split('EXCLUDE_OBJECT_END')[0]
            self.assertEqual(len(re.findall(r'^G1 .* E',part,re.M)),20)

    def test_menu_requests_confirm_and_do_not_select_for_print(self):
        printer={'save_variables':{'variables':{}},
                 'gcode_macro _STATE':{'gen_arm':''},
                 'gcode_macro _PREVIEW':{'name':'source.gcode'}}
        cases=[('GEN_BOTANICALS',{},'botanicalparts','_BOTANICAL_PARTS_REQUEST'),
               ('GEN_BOTANICALS',{'MODE':'PARTS'},'botanicalparts','_BOTANICAL_PARTS_REQUEST'),
               ('GEN_BOTANICALS',{'MODE':'AUDIT'},'botanicals','_GEN_QUEUE_INTAKE KIND=botanicals'),
               ('GEN_BOTANICALS',{'MODE':'NATIVE'},'botanicalnative','_GEN_QUEUE_INTAKE KIND=botanicals'),
               ('GEN_BLOCKS',{},'blocks','_GEN_QUEUE_INTAKE KIND=blocks')]
        for macro,options,key,request in cases:
            with self.subTest(macro=macro,mode=options.get('MODE','default')):
                body=load_macro('macros/19_bricks.cfg','gcode_macro '+macro)
                for arm in ('', 'unrelated'):
                    printer['gcode_macro _STATE']['gen_arm']=arm
                    result=render_gcode(body,printer,dict(options,CONFIRM=1))
                    self.assertTrue(any(r.startswith('_GEN_ARM KEY='+key+' ') for r in result),result)
                    self.assertFalse(any(r.startswith(('_GEN_GO','_GEN_QUEUE_INTAKE','_BOTANICAL_PARTS_REQUEST','SAVE_VARIABLE')) for r in result),result)
                printer['gcode_macro _STATE']['gen_arm']=key
                result=render_gcode(body,printer,dict(options,CONFIRM=1))
                self.assertTrue(any(r.startswith('_GEN_GO KEY='+key) for r in result),result)
                self.assertTrue(any(r.startswith(request) for r in result),result)
                self.assertFalse(any(any(token in r for token in ('SDCARD_PRINT_FILE','_SELECT_FILE','PRINT_START','M24')) for r in result),result)

    def test_kit_uses_same_fit_not_legacy_clearance(self):
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'cube.gcode'
            src.write_text('G90\nM83\nG1 X10 Y10 Z0.2\n;TYPE:WALL-OUTER\n'
                           'G1 X26 Y10 E1\nG1 X26 Y26 E1\nG1 X10 Y26 E1\nG1 X10 Y10 E1\n')
            path,info=pp.make_brick_kit(str(src),detail='BIG',out_dir=d,nozzle=.6)
            self.assertEqual(info['fit_profile']['body_play'],.108)
            self.assertEqual(info['fit_profile']['stud_d'],4.746)
            self.assertFalse(info['fit_physically_verified'])
            self.assertTrue(Path(path).exists())

    def test_new_channels_are_primed_frozen_and_queued(self):
        # Execute the actual watcher AST fragments and real queue/journal in an
        # isolated environment. No watcher, Moonraker, or printer is started.
        import ast
        import os
        import r2_postproc as pp
        from r2_durable_queue import DurableQueue
        from test_queue_lifecycle_block import WATCH, QueueLifecycle
        keys=('botanicals_nonce','blocks_nonce')
        self.assertTrue(set(keys).issubset(pp.NONCE_KEYS))
        def compile_nodes(nodes):
            return compile(ast.fix_missing_locations(ast.Module(body=copy.deepcopy(nodes),type_ignores=[])), '<watcher fragment>', 'exec')
        def assign(name):
            return [n for n in ast.walk(WATCH) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
        prime=[n for n in ast.walk(WATCH) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
               and isinstance(n.value.func,ast.Attribute) and isinstance(n.value.func.value,ast.Name)
               and n.value.func.value.id=='last_extra_nonces' and n.value.func.attr=='update']
        self.assertEqual(1,len(prime))
        freeze=assign('_freeze133');dialogs=assign('_dialog_jobs')
        filters=[n for n in assign('rv') if isinstance(n.value,ast.DictComp) and any(isinstance(x,ast.Name) and x.id=='_freeze133' for x in ast.walk(n.value))]
        self.assertEqual((1,1,1),(len(freeze),len(dialogs),len(filters)))
        loop=[n for n in ast.walk(WATCH) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='_extra_kind']
        self.assertEqual(1,len(loop))
        with tempfile.TemporaryDirectory() as data:
            root=Path(data)/'gcodes';root.mkdir();(root/'source.gcode').write_text('G1 X1 E1\n')
            state,registry,messages,env=QueueLifecycle().make_queue(root)
            journal=DurableQueue(data);self.addCleanup(journal.close)
            state.update(durable_journal=journal,durable_jobs={},durable_ready=True)
            values={'botanicals_nonce':11,'blocks_nonce':12,'blocks_src':'source.gcode','blocks_x':4,
                    'botanical_export_mode':'AUDIT'}
            env.update(_np=values,last_extra_nonces={},rv=dict(values),directory=str(root),os=os,
                       _file_fix_target=lambda directory,rel:(rel,str(root/rel)),
                       _preview_key=lambda *args:('source-revision',4),
                       _durable_job=lambda kind,payload:lambda: [],
                       _bed_limits=lambda cfg:(0,0,220,220),_gen_nozzle=lambda _:0.4,
                       _job_tick=lambda:None,_job_report=lambda script:messages.append(script))
            exec(compile_nodes(prime),env)
            self.assertEqual({key:values[key] for key in keys},env['last_extra_nonces'])
            exec(compile_nodes(loop),env)
            self.assertEqual([],state['queue'])  # stored boot nonces are not replayed
            values.update(botanicals_nonce=13,blocks_nonce=14)
            exec(compile_nodes(freeze+dialogs),env)
            env.update(rv=dict(values),_dialog_ready=False)
            exec(compile_nodes(filters),env)
            self.assertTrue(all(key not in env['rv'] for key in keys))
            exec(compile_nodes(loop),env)
            self.assertEqual([],state['queue'])  # printing: both nonces frozen
            env.update(rv=dict(values),_dialog_ready=True)
            exec(compile_nodes(filters),env)
            self.assertNotIn('botanicals_nonce',env['rv'])
            self.assertIn('blocks_nonce',env['rv'])  # explicitly held start dialog only
            env['rv']=dict(values)
            exec(compile_nodes(loop),env)
            self.assertEqual(['Botanicals','Blocks'],[job[0] for job in state['queue']])
            self.assertEqual({'botanicals_nonce':13,'blocks_nonce':14},env['last_extra_nonces'])
            entries=journal.queued();self.assertEqual(1,len(entries))
            self.assertEqual('blocks',entries[0][1])
            self.assertEqual('source.gcode',entries[0][2]['source'])
            self.assertEqual(4,entries[0][2]['values']['blocks_x'])
            exec(compile_nodes(loop),env)
            self.assertEqual(2,len(state['queue']))  # no duplicate on next poll
            self.assertFalse(any(any(word in msg for word in ('_SELECT_FILE','SDCARD_PRINT_FILE','PRINT_START','M24')) for msg in messages),messages)


if __name__=='__main__':unittest.main(verbosity=2)
