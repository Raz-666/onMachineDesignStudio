#!/usr/bin/env python3
"""Read-only axis diagnosis and extended task-source review contracts."""
import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from test_release39_calibration_feedback import CFG, LCD, ROOT, macro, printer, render, variables
from r2_task_source_index import build_index


class AxisTests(unittest.TestCase):
    def p(self):
        p = printer()
        p.update(print_stats={'state':'standby'}, virtual_sdcard={'is_active':False})
        p['configfile']['settings'].update({
            'stepper_x':{'rotation_distance':40},
            'stepper_y':{'rotation_distance':32, 'gear_ratio':[(80,16)]},
            'stepper_z':{'rotation_distance':8},
            'stepper_z1':{'rotation_distance':8}})
        return p

    def safe(self, script):
        commands = [l.strip().split()[0] for l in script.splitlines() if l.strip() and not l.lstrip().startswith('#')]
        self.assertTrue(set(commands) <= {'SET_GCODE_VARIABLE','NOTIFY','M117','RESPOND'}, commands)

    def test_real_klipper_sections_and_measured_ratio_not_inverse_or_write(self):
        for axis,rd in [('X',40),('Y',32),('Z',8)]:
            p=self.p();before=deepcopy(p)
            text=macro('CALIBRATE_STEPS',p,dict(AXIS=axis,DIST='100',MEASURED='100.5'))
            v=variables(text)
            self.assertEqual((axis,rd,.5,1),(v['axis'],v['rotation'],v['deviation'],v['valid']))
            self.assertEqual(before,p);self.safe(text)
            self.assertIn('NICHT',text);self.assertIn('unveraendert',text)

    def test_invalid_numbers_and_axes_invalidate_old_result(self):
        for field in ('DIST','MEASURED'):
            for bad in ('0','-1','nan','inf','-inf','10001','garbage','1e-320'):
                params=dict(AXIS='X',DIST=100,MEASURED=100);params[field]=bad
                text=macro('CALIBRATE_STEPS',self.p(),params)
                self.assertEqual({'valid':0},variables(text));self.safe(text)
        for bad in ('E','XY','', 'X; G28'):
            self.assertEqual({'valid':0},variables(macro('CALIBRATE_STEPS',self.p(),dict(AXIS=bad,DIST=100,MEASURED=100))))

    def test_busy_race_and_paused_even_if_state_is_idle(self):
        for mode,state,active in [('printing','standby',False),('idle','printing',False),('idle','paused',False),('idle','standby',True)]:
            p=self.p();p['gcode_macro _STATE']['mode']=mode;p['print_stats']['state']=state;p['virtual_sdcard']['is_active']=active
            text=macro('CALIBRATE_STEPS',p,dict(AXIS='X',DIST=100,MEASURED=100))
            self.assertEqual({'valid':0},variables(text));self.safe(text)

    def test_missing_invalid_config_is_safe_no_legacy_fallback(self):
        for bad in ({}, {'steps_per_mm':80}, {'rotation_distance':0}, {'rotation_distance':'nan'}):
            p=self.p();p['configfile']['settings']['stepper_x']=bad
            text=macro('CALIBRATE_STEPS',p,dict(AXIS='X',DIST=100,MEASURED=100))
            self.assertEqual({'valid':0},variables(text));self.safe(text)
        p=self.p();del p['configfile']['settings']['stepper_x']
        self.assertEqual({'valid':0},variables(macro('CALIBRATE_STEPS',p,dict(AXIS='X',DIST=100,MEASURED=100))))

    def test_lcd_no_unguarded_move_or_delayed_save_and_visible_result(self):
        p=self.p();p['gcode_macro CALIBRATE_STEPS']=dict(axis='X',rotation=40,deviation=.5,valid=1)
        for section in LCD.sections():
            if section.startswith('menu __main __maint __steps') and LCD.has_option(section,'gcode'):
                text=render(LCD.get(section,'gcode'),p).strip() if not LCD.get(section,'type')=='input' else LCD.get(section,'gcode')
                self.assertNotRegex(text,r'(?m)^\s*(G[01289][0-9]?|SAVE_CONFIG|UPDATE_DELAYED_GCODE|SAVE_GCODE_STATE)\b')
        for field,expected in [('result','X Abw +0.50%'),('rotation','RD: 40.000')]:
            text=render(LCD.get('menu __main __maint __steps __'+field,'name'),p)
            self.assertEqual(expected,text);self.assertLessEqual(len(text),16)
        p['gcode_macro CALIBRATE_STEPS']['valid']=0
        self.assertEqual('Kein Ergebnis',render(LCD.get('menu __main __maint __steps __result','name'),p))

    def test_lcd_and_actual_web_name_parity_at_numeric_limits(self):
        html=(ROOT/'web/index.html').read_text()
        start=html.index('// ==== R201 live evaluator');end=html.index('// ==== end R201 live evaluator ====')
        script=html[start:end]
        templates=[LCD.get('menu __main __maint __steps __'+f,'name') for f in ('result','rotation')]
        cases=[]
        for deviation in (-100,-.5,0,.5,99.999,100,999999900):
            for valid in (0,1):
                p=self.p();p['gcode_macro CALIBRATE_STEPS']=dict(axis='Z',rotation=10000,deviation=deviation,valid=valid)
                expected=[render(t,p) for t in templates]
                self.assertTrue(all(len(t)<=16 for t in expected),expected)
                cases.append(dict(printer=p,expected=expected))
        # Use the established page harness (no DOM/network needed).
        runner=script + '\nconst cases=' + json.dumps(cases) + ';const templates=' + json.dumps(templates) + ';\n' + \
            'for(const c of cases){const got=templates.map(t=>evalName(t,c.printer));if(JSON.stringify(got)!==JSON.stringify(c.expected))throw new Error(JSON.stringify({got:got,want:c.expected}));}'
        result=subprocess.run(['node','-e',runner],capture_output=True,text=True)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_bad_section_lookup_mutation_fails_actual_oracle(self):
        body=CFG.get('gcode_macro CALIBRATE_STEPS','gcode')
        changed=body.replace("'stepper_' ~ axis|lower",'axis|lower')
        self.assertNotEqual(body,changed)
        self.assertEqual(0,variables(render(changed,self.p(),dict(AXIS='X',DIST=100,MEASURED=100)))['valid'])
        self.assertEqual(1,variables(render(body,self.p(),dict(AXIS='X',DIST=100,MEASURED=100)))['valid'])


class SourceTests(unittest.TestCase):
    def test_deterministic_traceable_registry_and_comments(self):
        x=build_index();self.assertEqual(x,build_index())
        self.assertEqual('r2-task-source-index/2',x['schema'])
        rows=x['source_records'];self.assertEqual(len(rows),len({r['id'] for r in rows}))
        for filename in ('REGISTER-81-26.31.md','ANALYSE-RESTAUFTRAEGE-26.38.md','KALIBRIERUNG-NUTZERBEFUNDE-26.39.md'):
            self.assertTrue(any(r['source']=='docs-notes/'+filename and r['kind']=='registry-row-preserve-assessment' for r in rows),filename)
        for row in rows:
            self.assertFalse(row['completion_claim'])
            self.assertEqual(hashlib.sha256(row['text'].encode()).hexdigest(),row['text_sha256'])
        self.assertTrue(any(r['source']=='tools/r2_cake.py' and 'NotImplemented' in r['text'] for r in rows))

    def test_nested_marker_duplicate_text_and_privacy_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('STARTBRIEFING-CROSSWALK.tsv','MASTERKONZEPT-ABSCHNITTE.tsv','BACKLOG-DISPOSITION.tsv'):
                target=root/'analyse'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy(ROOT/'analyse'/name,target)
            for name in ('analyse/uebergabe-quellen/R2-D2 – Gesamtbriefing für die Coding-GPT.md','docs-notes/MASTER-TODO.md'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy(ROOT/name,target)
            fixtures={
                'analyse/nested/report.md':'Rest offen: original support\n',
                'tools/safe.py':'# TODO wire real adapter\ns="TODO not a comment"\n# TODO wire real adapter\n',
                'analyse/uebergabe-quellen/private.md':'TODO PRIVATE_MACHINE\n',
                'docs-notes/verification-00/log.md':'TODO PRIVATE_MACHINE\n',
                'SESSION_STATE.md':'TODO PRIVATE_MACHINE\n',
                'tools/private/private.md':'TODO PRIVATE_MACHINE\n',
                'macros/printer.cfg':'# TODO PRIVATE_MACHINE\n'}
            for name,text in fixtures.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            x=build_index(root);encoded=json.dumps(x['source_records'])+json.dumps(x['historical_report_candidates'])
            self.assertNotIn('PRIVATE_MACHINE',encoded);self.assertNotIn('not a comment',encoded)
            rows=[r for r in x['source_records'] if r['source']=='tools/safe.py']
            self.assertEqual(2,len(rows));self.assertEqual(rows[0]['text_sha256'],rows[1]['text_sha256'])
            self.assertNotEqual(rows[0]['id'],rows[1]['id'])
            self.assertTrue(any(r['source']=='analyse/nested/report.md' for r in rows+x['historical_report_candidates']))


if __name__=='__main__':
    unittest.main(verbosity=2)
