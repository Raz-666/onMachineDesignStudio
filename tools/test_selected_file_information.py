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
            enable=ENV.from_string(cfg.get('menu __main __start __info __preset','enable')).render(printer=r.p)
            self.assertEqual('True',enable);self.assertIn('Preset PLA',title('__main __start __info __preset'))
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
        exprs=[nodes[k]['name'] for k in ('__main __start','__main __start __info __speeds','__main __start __info __temps','__main __start __info __preset')]
        script=html[a:b]+'\nconst e='+json.dumps(exprs)+'''\nconst p={'gcode_macro _STATE':{file_type:'unknown',file_material:'PLA',file_hotend_first:0,file_bed:0,file_feat_spd_wallouter:0,file_speed_outer:0,file_speed_first:30},'gcode_macro _PREVIEW':{name:'x.gcode',type:'MARKED',hotend:0,bed:0},'gcode_macro _MATERIALS':{presets:{PLA:{hot1:210,bed1:60}}}};
let v=e.map(x=>evalName(x,p));
if (!v[0].includes('?/?C') || !v[1].includes('L1 30mm/s') || !v[2].includes('?') || !v[3].includes('210/60')) throw Error(JSON.stringify(v));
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
