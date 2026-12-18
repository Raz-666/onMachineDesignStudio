"""Selected file information comes from the actual held file, before motion."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import unittest
import r2_postproc as pp
from test_release43_flow_sd import Rig

class SelectedInfo(unittest.TestCase):
    def test_generated_files_populate_real_card_and_state(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='waiting'
            makers=[lambda:pp.make_shape(height=3,top=3,base=3,out_dir=d),
                    lambda:pp.make_seal(out_dir=d),
                    lambda:pp.make_angles(out_dir=d)]
            for make in makers:
                path,info=make();path=path[0] if isinstance(path,list) else path
                peek=pp._peek_file_info(path);self.assertTrue(peek['_RAW'])
                r.cmd('_FILE_INFO_RESET')
                with patch.object(pp,'_moonraker_status',return_value={}):
                    lines,_=pp._preview_script(path)
                r.cmd('\n'.join(lines))
                s=r.p['gcode_macro _STATE'];pv=r.p['gcode_macro _PREVIEW']
                self.assertEqual(Path(path).name,pv['name'])
                self.assertEqual(peek['MATERIAL'],s['file_material'])
                self.assertEqual(float(peek['LAYER_HEIGHT']),s['file_layer_height'])
                self.assertGreater(s['total_layers'],0)
                self.assertGreater(s['file_speed_first'],0)
                self.assertGreater(s['file_speed_travel'],0)
                # Generator delegates temperatures to PRINT_START / material;
                # do not present those as explicitly encoded file temperatures.
                self.assertEqual(0,pv['hotend']);self.assertEqual(0,pv['bed'])

    def test_heater_word_order_other_tool_and_comments(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'foreign.gcode';path.write_text(''';M104 S999
M104 T1 S270
M109 T0 S213
M190 S64
M106 P1 S255
M106 P0 S128
;LAYER_CHANGE
G1 X1 Y1 E1
''')
            v=pp._peek_file_info(str(path))
            self.assertEqual(('213','64','50'),(v['HOTEND'],v['BED'],v['FAN']))

    def test_unknown_fields_do_not_reuse_previous_file_values(self):
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);r.p['gcode_macro _STATE']['mode']='waiting'
            path=Path(d)/'unknown.gcode';path.write_text('G90\nM83\nG1 X10 Y10 E1\n')
            r.cmd('_FILE_INFO MATERIAL=PLA LAYER_HEIGHT=0.2 SPEED_FIRST=44 FS_WALL_OUTER=55')
            r.cmd('_FILE_INFO_RESET')
            with patch.object(pp,'_moonraker_status',return_value={}):lines,_=pp._preview_script(str(path))
            r.cmd('\n'.join(lines))
            s=r.p['gcode_macro _STATE'];self.assertEqual('?',s['file_material'])
            self.assertEqual(0,s['file_speed_first']);self.assertEqual(0,s['file_feat_spd_wallouter'])
            self.assertEqual('unknown.gcode',r.p['gcode_macro _PREVIEW']['name'])

    def test_start_menu_renders_unknown_and_fallbacks_honestly(self):
        import configparser
        from test_release43_flow_sd import ENV
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d);s=r.p['gcode_macro _STATE'];pv=r.p['gcode_macro _PREVIEW']
            s.update(mode='waiting',file_material='PLA',file_speed_first=30,file_speed_outer=0,file_feat_spd_wallouter=0,file_hotend_first=0,file_bed=0)
            pv.update(name='part.gcode',type='MARKED',hotend=0,bed=0)
            cfg=configparser.RawConfigParser(interpolation=None,strict=False)
            cfg.read(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg')
            def title(sec):return ENV.from_string(cfg.get('menu '+sec,'name')).render(printer=r.p)
            self.assertIn('?/?C',title('__main __start'))
            self.assertIn('30mm/s',title('__main __start __info __speeds'))
            self.assertIn('?',title('__main __start __info __temps'))
            pv.update(hotend=213,bed=64);s.update(file_hotend_first=213,file_bed=64)
            self.assertIn('213/64C',title('__main __start'))
            self.assertIn('213',title('__main __start __info __temps'))

    def test_web_embedded_menu_evaluates_same_selected_file_fallbacks(self):
        import json,subprocess
        root=Path(__file__).resolve().parents[1]
        html=(root/'web/index.html').read_text();a=html.index('// ==== R201 live evaluator');b=html.index('// ==== end R201 live evaluator ====')
        doc=json.loads((root/'web/menu_structure.json').read_text());nodes={}
        def visit(n):
            nodes[n['id']]=n
            for child in n.get('children',[]):visit(child)
        visit(doc['tree'])
        exprs=[nodes[k]['name'] for k in ('__main __start','__main __start __info __speeds','__main __start __info __temps')]
        script=html[a:b]+'\nconst e='+json.dumps(exprs)+'''\nconst p={'gcode_macro _STATE':{file_type:'unknown',file_material:'PLA',file_hotend_first:0,file_bed:0,file_feat_spd_wallouter:0,file_speed_outer:0,file_speed_first:30},'gcode_macro _PREVIEW':{name:'x.gcode',type:'MARKED',hotend:0,bed:0},'gcode_macro _MATERIALS':{presets:{PLA:{hot1:210,bed1:60}}}};
let v=e.map(x=>evalName(x,p));
if (!v[0].includes('?/?C') || !v[1].includes('L1 30mm/s') || !v[2].includes('?')) throw Error(JSON.stringify(v));
'''
        result=subprocess.run(['node','-'],input=script,text=True,capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_finalized_generator_keeps_file_info_before_print(self):
        from gcode_meta import finalize
        with tempfile.TemporaryDirectory() as d:
            path,_=pp.make_shape(height=3,top=3,base=3,out_dir=d)
            finalize(path,force_generated=True)
            info=pp._peek_file_info(path)
            self.assertTrue(info['_RAW']);self.assertEqual('PLA',info['MATERIAL'])
            self.assertGreater(float(info['SPEED_FIRST']),0)
            self.assertGreater(float(info['SPEED_TRAVEL']),0)

    def test_whole_file_markers_and_explicit_later_temperatures(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'long.gcode'
            p.write_text('_FILE_INFO TYPES=WALL-OUTER\nPRINT_START BED=60 BED_AFTER=55 HOTEND_FIRST=215 HOTEND_AFTER=205\n;TYPE:Outer wall\n' + '; padding\n'*50000 + ';TYPE:Support\n;TYPE:Ironing\n')
            v=pp._peek_file_info(str(p))
            self.assertEqual(('215','205','60','55'),tuple(v[x] for x in ('HOTEND','HOTEND_AFTER','BED','BED_AFTER')))
            self.assertIn('SUPPORT',v['TYPES']);self.assertIn('IRONING',v['TYPES'])
            self.assertIn('SUPPORT',v['_RAW'])

    def test_actual_sd_select_hold_watcher_and_both_menus(self):
        import copy
        import configparser
        from test_preview_lifecycle import callback_code
        from test_release43_flow_sd import ENV
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'chosen.gcode'
            src.write_text('''; R2-D2 post-processed
_FILE_INFO MATERIAL=PLA LAYER_HEIGHT=0.2 TOTAL_LAYERS=10 LINE_WIDTH=0.45 FLOW_RATIO=0.98 NOZZLE=0.4 SPEED_FIRST=24 SPEED_TRAVEL=150 FS_WALL_OUTER=42 FS_SURFACE_TOP=35 TYPES=WALL-OUTER,SURFACE-TOP
M104 S213
M140 S64
G90
M83
LAYER_MARK
G1 X1 Y1 Z0.2 E1 F1440
''')
            r=Rig(d);r.reactor.pause=lambda _:r.sd.work_handler(0)
            r.p['gcode_macro _STATE']['mode']='idle'
            r.p['save_variables']['variables'].update(start_confirm=True,preheat_on=False)
            for n in ('_OPT_PROMPT_RESOLVE','NOTIFY','FILE_PROFILE_AUTO'):
                r.register(n,lambda c:None,extended=True)
            r.cmd('SDCARD_PRINT_FILE FILENAME="chosen.gcode"')
            self.assertEqual('waiting',r.p['gcode_macro _STATE']['mode'])
            self.assertEqual(0,r.sd.file_position);self.assertFalse(r.sd.is_active())
            sv=r.p['save_variables']['variables'];self.assertEqual('chosen.gcode',sv['preview_file'])
            self.assertGreater(int(sv['preview_nonce']),0)
            def status(**kwargs):
                r.sync()
                return {'webhooks':{'state':'ready'}, 'save_variables':copy.deepcopy(r.p['save_variables']),
                        'print_stats':copy.deepcopy(r.p['print_stats']),
                        'gcode_macro _STATE':copy.deepcopy(r.p['gcode_macro _STATE']),
                        'gcode_macro _PREVIEW':copy.deepcopy(r.p['gcode_macro _PREVIEW']),
                        'virtual_sdcard':copy.deepcopy(r.p['virtual_sdcard'])}
            pending=[];events=[]
            ns=dict(PENDING_PREVIEW=pending,_printer_moving=lambda:False,
                    _preview_request_current=pp._preview_request_current,_preview_dup_skip=pp._preview_dup_skip,
                    _preview_script=pp._preview_script,_layer_index_cache={},_preview_last=pp._preview_last,
                    _spawn_job=lambda *a,**k:True,_preview_guard_line=pp._preview_guard_line,
                    _moonraker_gcode=lambda text,**kw:events.append(text) or r.cmd(text) or True,
                    _preview_remember=pp._preview_remember,_preview_key=pp._preview_key)
            exec(callback_code(),ns)
            with patch.object(pp,'_moonraker_status',side_effect=status):
                req=pp._preview_request(d,str(src),'select',sv['preview_nonce'],'chosen.gcode')
                self.assertIsNotNone(req);self.assertTrue(pp._preview_request_current(req))
                ns['push_preview'](req)
            self.assertTrue(events);s=r.p['gcode_macro _STATE'];pv=r.p['gcode_macro _PREVIEW']
            self.assertEqual((213,64,24,150,42,35),tuple(s[x] for x in ('file_hotend_first','file_bed','file_speed_first','file_speed_travel','file_feat_spd_wallouter','file_feat_spd_surfacetop')))
            self.assertEqual({'WALL-OUTER','SURFACE-TOP'},set(s['file_types'].split(',')));self.assertEqual('chosen.gcode',pv['name'])
            cfg=configparser.RawConfigParser(interpolation=None,strict=False);cfg.read(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg')
            def name(section):return ENV.from_string(cfg.get('menu '+section,'name')).render(printer=r.p)
            self.assertIn('213/64C',name('__main __start'));self.assertIn('42',name('__main __start __info __speeds'))
            self.assertIn('213',name('__main __preprint __file __h'));self.assertIn('42',name('__main __preprint __file __spd'))
            self.assertEqual(0,r.sd.file_position);self.assertEqual('waiting',s['mode'])
            r.sd.current_file.close()

    def test_every_feature_row_renders_in_both_menus(self):
        import configparser
        from test_release43_flow_sd import ENV
        with tempfile.TemporaryDirectory() as d:
            r=Rig(d)
            features=['WALL-OUTER','WALL-INNER','SUPPORT','BRIDGE','IRONING','SURFACE-TOP','INFILL-SPARSE','CUSTOM']
            r.p['gcode_macro _STATE']['file_types']=','.join(features)
            cfg=configparser.RawConfigParser(interpolation=None,strict=False)
            cfg.read(Path(__file__).resolve().parents[1]/'menus/lcd_menues.cfg')
            for root in ('__main __start __info','__main __preprint __file'):
                for i,feat in enumerate(features):
                    sec='menu '+root+' __featurelist __f%02d'%i
                    self.assertEqual('True',ENV.from_string(cfg.get(sec,'enable')).render(printer=r.p))
                    self.assertEqual(feat,ENV.from_string(cfg.get(sec,'name')).render(printer=r.p).strip("'"))
                sec='menu '+root+' __featurelist __f%02d'%len(features)
                self.assertEqual('False',ENV.from_string(cfg.get(sec,'enable')).render(printer=r.p))

    def test_frozen_material_values_are_real_print_start_parameters(self):
        import json
        from types import SimpleNamespace
        import r2_queue_intake as intake
        class Macro:
            def get_status(self, eventtime):
                return {'presets':{'PLA':{'hot1':210,'hot2':205,'bed1':60,'bed2':55}}}
        printer=SimpleNamespace(lookup_object=lambda name,default=None: Macro() if name=='gcode_macro _MATERIALS' else default)
        sv={'material':'PLA','mat_pla_hot1':218,'mat_pla_bed2':58}
        snap=intake.snapshot_material_temperatures(printer,0,sv)
        sv['mat_pla_hot1']=230
        temps=json.loads(snap)
        self.assertEqual({'hot1':218,'hot2':205,'bed1':60,'bed2':58},temps)
        with tempfile.TemporaryDirectory() as d:
            snapshot={'values':{'material':'PLA','r2_material_temperatures':snap},'source':'','revision':[]}
            payload=pp._intake_payload('shape',snapshot,d)
            self.assertEqual(temps,payload['material_temperatures'])
            for maker in (lambda:pp.make_shape(height=3,base=3,top=3,out_dir=d),
                          lambda:pp.make_seal(out_dir=d), lambda:pp.make_angles(out_dir=d),
                          lambda:pp.make_cable_ties(out_dir=d)):
                path,_=maker(); path=path[0] if isinstance(path,list) else path
                pp._freeze_generated_temperatures(path,payload['material_temperatures'])
                peek=pp._peek_file_info(path)
                self.assertEqual(('218','205','60','58'),tuple(peek[k] for k in ('HOTEND','HOTEND_AFTER','BED','BED_AFTER')))
                self.assertRegex(Path(path).read_text(),r'PRINT_START[^\n]*HOTEND_FIRST=218')

    def test_freeze_rejects_ambiguous_file_without_modification(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.gcode';original='PRINT_START\nG1 X1\nPRINT_START\n';p.write_text(original)
            with self.assertRaises(ValueError):
                pp._freeze_generated_temperatures(str(p),{'hot1':210,'hot2':210,'bed1':60,'bed2':60})
            self.assertEqual(original,p.read_text())

    def test_real_intake_and_worker_freeze_before_publication(self):
        import ast,copy,queue
        from types import SimpleNamespace
        from test_queue_intake import IntakeTests
        from test_queue_lifecycle_block import QueueLifecycle, FUNCTIONS
        import r2_queue_intake as intake
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir()
            r,obj=IntakeTests().rig(root)
            vars=r.p['save_variables']['variables'];vars.update(material='PLA',mat_pla_hot1=219,mat_pla_bed2=57)
            class Macro:
                def get_status(self,now):return {'presets':{'PLA':{'hot1':210,'hot2':205,'bed1':60,'bed2':55}}}
            class Variables:
                def get_status(self,now):return {'variables':vars}
            def lookup(name,default=None):
                if name=='save_variables':return Variables()
                if name=='gcode_macro _MATERIALS':return Macro()
                return default
            obj.printer=SimpleNamespace(lookup_object=lookup)
            r.cmd('_GEN_QUEUE_INTAKE KIND=shape')
            request=obj.pending.get_nowait();vars['mat_pla_hot1']=240
            intake.persist(*request)
            from r2_durable_queue import DurableQueue
            journal=DurableQueue(d);self.addCleanup(journal.close)
            jid,kind,snapshot=journal.queued()[0]
            self.assertEqual('intake:shape',kind)
            payload=pp._intake_payload('shape',snapshot,str(root))
            state,reg,messages,env=QueueLifecycle().make_queue(root)
            env['_job_report']=lambda *_:None
            node=copy.deepcopy(FUNCTIONS['_durable_job'])
            exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])), '<worker>', 'exec'),env)
            output=env['_durable_job']('shape',payload)()[0]
            info=pp._peek_file_info(output)
            self.assertEqual(('219','205','60','57'),tuple(info[k] for k in ('HOTEND','HOTEND_AFTER','BED','BED_AFTER')))

    def test_foreign_slicer_metadata_from_footer_without_fabricating_units(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'foreign.gcode'
            p.write_text('G90\n;TYPE:Outer wall\nG1 X1 E1\n' + '; filler\n'*50000 +
                         '; layer_height = 0.16\n; filament_flow_ratio = 0.94\n'
                         '; initial_layer_speed = 25\n; travel_speed = 150\n'
                         '; outer_wall_speed = 80%\n; filament_type = PETG\n')
            v=pp._peek_file_info(str(p))
            self.assertEqual(('0.16','0.94','25','150','PETG'),tuple(v[k] for k in ('LAYER_HEIGHT','FLOW_RATIO','SPEED_FIRST','SPEED_TRAVEL','MATERIAL')))
            self.assertNotIn('SPEED_OUTER',v)
            self.assertIn('LAYER_HEIGHT=0.16',v['_RAW'])
