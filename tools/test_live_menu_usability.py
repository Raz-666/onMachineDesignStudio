#!/usr/bin/env python3
"""Live menu presentation, action preservation and LCD/web parity."""
import configparser
import json
import re
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def parse(text):
    c=configparser.RawConfigParser(interpolation=None, strict=False)
    c.read_string(text)
    return c

def children(c,parent):
    prefix='menu '+parent+' '
    return [s[len(prefix):] for s in c.sections() if s.startswith(prefix) and ' ' not in s[len(prefix):]]

class LiveMenuUsability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now=parse((ROOT/'menus/lcd_menues.cfg').read_text())
        # Frozen 107k direct children: preserves complete inputs and action commands.
        cls.old=configparser.RawConfigParser(interpolation=None,strict=False)
        cls.old.read_dict(json.loads((ROOT/'testfixtures/live_menu_107k.json').read_text()))
        cls.parents={
            '__main __live __lmo __vel':['__accrelease'],
            '__main __live __lmo __extr':['__parelease','__smoothrelease','__pareleaseall'],
            '__main __live __lmo __lrm':['__free_len','__free_spd','__free_unret','__free_extra','__free_all'],
            '__main __live __temp':['__hotrelease','__bedrelease','__tempsrelease'],
        }
    def test_normal_controls_remain_first_and_in_original_order(self):
        for parent,ids in self.parents.items():
            with self.subTest(parent=parent):
                before=[x for x in children(self.old,parent) if x not in ids and x!='__acceffective']
                after=[x for x in children(self.now,parent) if x not in ('__acceffective','__priority')]
                self.assertEqual(before,after)
        self.assertEqual(['__spd','__mv','__acc','__mcr','__scv','__acceffective'], children(self.now,'__main __live __lmo __vel'))
        self.assertEqual(['__lret','__lretspd','__lunret','__lunretx','__priority'], children(self.now,'__main __live __lmo __lrm'))
    def test_normal_control_bodies_are_unchanged(self):
        for parent,ids in self.parents.items():
            for child in children(self.old,parent):
                if child not in ids and not (parent == '__main __live __lmo __extr' and child == '__irfl'):
                    sec='menu '+parent+' '+child
                    self.assertEqual(dict(self.old.items(sec)),dict(self.now.items(sec)),sec)
    def test_live_rows_use_sliced_job_values_and_all_custom_groups(self):
        from jinja2 import Environment
        env=Environment(variable_start_string='{', variable_end_string='}')
        printer={'gcode_macro _STATE': {'ignore_overrides':True,'live_features':{},'file_types':'WALL-INNER'},
                 'save_variables': {'variables': {'ovf_wallouter_on':True,'ovf_wallouter_spd':45,
                                                    'ovf_wallouter_acc':1700,'ovf_wallouter_flw':80,
                                                    'ovf_wallouter_pa':.12}}}
        for group,neutral,idx in [('spfe',100,1),('acfe',0,2),('flfe',100,3),('pafe',0,4)]:
            sec='menu __main __live __'+group+' __ow'
            self.assertFalse(self.now.has_option(sec,'enable'))
            exp=self.now.get(sec,'input')
            self.assertEqual(neutral,float(env.from_string(exp).render(printer=printer)))
            printer['gcode_macro _STATE']['live_features']['wallouter']=[1,120,2300,115,.06]
            self.assertEqual([1,120,2300,115,.06][idx],float(env.from_string(exp).render(printer=printer)))
            printer['gcode_macro _STATE']['live_features'].clear()
            printer['gcode_macro _STATE']['ignore_overrides']=False
            self.assertEqual([1,45,1700,80,.12][idx],float(env.from_string(exp).render(printer=printer)))
            printer['gcode_macro _STATE']['ignore_overrides']=True
            for i in range(1,10):
                section='menu __main __live __'+group+' __c'+str(i)
                self.assertTrue(self.now.has_section(section),section)
                self.assertIn('NAME=feat_',self.now.get(section,'gcode'))
        self.assertTrue(self.now.has_section('menu __main __live __spfe __irspd'))

    def test_feature_activators_remain_available_for_incomplete_file_inventory(self):
        nodes={}
        def walk(n):
            nodes[n['id']]=n
            for child in n.get('children',[]): walk(child)
        walk(json.loads((ROOT/'web/menu_structure.json').read_text())['tree'])
        codes=('ow','iw','sp','so','tp','bt','br','gp','su','ir','sk','bm','oh','ib','pt','cu')
        for code in codes:
            ident='__main __preprint __feat __'+code+' __on'
            section='menu '+ident
            with self.subTest(code=code):
                self.assertTrue(self.now.has_section(section))
                self.assertFalse(self.now.has_option(section,'enable'))
                self.assertNotIn('enable',nodes[ident])
                action=self.now.get(section,'gcode')
                self.assertIn('SET_OVERRIDE_VALUE NAME=feat_on_',action)
                self.assertIn('not seen in this file yet',action)
                self.assertEqual(action.strip(),'\n'.join(nodes[ident]['gcode']).strip())

    def test_web_evaluates_same_live_inputs_as_lcd(self):
        import subprocess
        html=(ROOT/'web/index.html').read_text()
        a,b='// ==== R201 live evaluator','// ==== end R201 live evaluator ===='
        js=html[html.index(a):html.index(b)+len(b)]
        expr=self.now.get('menu __main __live __spfe __ow','input')
        js += '\nconst ex='+json.dumps(expr)+';\n'
        js += """
const p={'gcode_macro _STATE':{ignore_overrides:true,live_features:{}},'save_variables':{variables:{ovf_wallouter_on:true,ovf_wallouter_spd:45}}};
if(evalName(ex,p)!=='100')throw new Error('sliced baseline '+evalName(ex,p));
p['gcode_macro _STATE'].live_features.wallouter=[1,120,0,100,0];
if(evalName(ex,p)!=='120')throw new Error('sliced edit '+evalName(ex,p));
p['gcode_macro _STATE'].ignore_overrides=false;
if(evalName(ex,p)!=='45')throw new Error('legacy '+evalName(ex,p));
"""
        result=subprocess.run(['node','-'],input=js,text=True,capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_image_algorithm_commands_match_web_and_lcd_for_all_values(self):
        import subprocess
        from jinja2 import Environment
        html=(ROOT/'web/index.html').read_text()
        a,b='// ==== R201 live evaluator','// ==== end R201 live evaluator ===='
        js=html[html.index(a):html.index(b)+len(b)]
        env=Environment(variable_start_string='{',variable_end_string='}')
        cases=[]
        for group,key,values in (('litho','litho_mapping',['LINEAR','BEER','invalid']),
                                  ('cpic','colorpic_algorithm',['LINEAR','KMEANS','ADAPTIVE','invalid']),
                                  ('stencil','stencil_algorithm',['LINEAR','KMEANS','ADAPTIVE','invalid'])):
            body=self.now.get('menu __main __gen __'+group+' __set __alg273','gcode')
            for value in values:
                printer={'save_variables':{'variables':{key:value}}}
                lcd=[line.strip() for line in env.from_string(body).render(printer=printer).splitlines() if line.strip()]
                cases.append({'lines':body.splitlines(),'printer':printer,'expected':lcd})
        js+='\nconst cases='+json.dumps(cases)+';\n'+"""
for(const c of cases){
 const out=renderGcode(c.lines,c.printer,42);
 const got=out===null?null:out.map(x=>x.trim()).filter(Boolean);
 if(JSON.stringify(got)!==JSON.stringify(c.expected))throw Error(JSON.stringify({c,got}));
}
"""
        result=subprocess.run(['node','-'],input=js,text=True,capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_no_release_submenus_or_extra_controls(self):
        for parent in self.parents:
            if parent != '__main __live __lmo __lrm':
                self.assertFalse(any(s.startswith('menu '+parent+' __priority') for s in self.now.sections()))
    def test_web_menu_has_identical_order_and_actions(self):
        nodes={}
        def walk(n):
            nodes[n['id']]=n
            for c in n.get('children',[]):walk(c)
        walk(json.loads((ROOT/'web/menu_structure.json').read_text())['tree'])
        for parent,ids in self.parents.items():
            self.assertEqual([parent+' '+x for x in children(self.now,parent)],[x['id'] for x in nodes[parent]['children']])
        parent='__main __live __lmo __lrm __priority'
        self.assertEqual(['__help','__free_len','__free_spd','__free_unret','__free_extra','__free_all'],children(self.now,parent))
        self.assertEqual([parent+' '+x for x in children(self.now,parent)],[x['id'] for x in nodes[parent]['children']])
        for child,field in (('__free_len','LENGTH'),('__free_spd','SPEED'),('__free_unret','UNRETRACT_SPEED'),('__free_extra','EXTRA'),('__free_all','ALL')):
            ident=parent+' '+child
            action=self.now.get('menu '+ident,'gcode').strip()
            self.assertEqual('RELEASE_LIVE_RETRACTION FIELD='+field,action)
            self.assertEqual(action,'\n'.join(nodes[ident]['gcode']).strip())
        helptext=self.now.get('menu '+parent+' __help','gcode')
        self.assertIn('Current retraction value stays',helptext)

if __name__=='__main__':unittest.main(verbosity=2)
