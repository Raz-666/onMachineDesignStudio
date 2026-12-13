#!/usr/bin/env python3
"""Motionless LCD tension estimate, not a tension sensor or printer approval."""
import configparser
import hashlib
from copy import deepcopy
from decimal import Decimal,localcontext
import itertools
import json
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from test_release39_calibration_feedback import render
from test_release43_flow_sd import ENV
from test_release80_calibration_heat import CASES,rig,Rig

ROOT=Path(__file__).resolve().parents[1]
FIELDS={'SPAN':'span','MASS':'mass','F1':'f1','F2':'f2','F3':'f3','TARGET':'target'}
LIMITS={'SPAN':(1,2000),'MASS':(.01,100),'F1':(.1,1000),'F2':(.1,1000),'F3':(.1,1000),'TARGET':(.01,1000)}
MENU='menu __main __maint __belt __tension'


def ui(r):return r.p['gcode_macro _BELT_TENSION_UI']
def setup(r):r.cmd('BELT_TENSION_SET SPAN=200 MASS=6 TARGET=15 F1=99 F2=100 F3=101')
def calc(r):r.cmd('BELT_TENSION_CALCULATE');return deepcopy(ui(r)['result'])

def independent(span,mass,frequencies,target=0):
    # Decimal SI formula; independent of template operations/rounding.
    with localcontext()as ctx:
        ctx.prec=40
        span=Decimal(str(span))/1000;mass=Decimal(str(mass))/1000
        f=sorted(Decimal(str(v))for v in frequencies);median=f[1]
        tension=mass*(2*span*median)**2
        return dict(tension=float(tension),median=float(median),spread=float((f[2]-f[0])*100/median),
            target_frequency=float((Decimal(str(target))/mass).sqrt()/(2*span))if target else 0,
            delta=float(tension-Decimal(str(target)))if target else 0)


def output(r):return '\n'.join(p.get('MSG','')for n,p in r.events if n=='RESPOND')


class BeltCalculator(unittest.TestCase):
    def new(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);return Rig(temp.name)

    def test_empty_new_install_never_invents_a_measurement(self):
        r=self.new();self.assertEqual({k:0 for k in FIELDS.values()},{k:ui(r)[k]for k in FIELDS.values()})
        self.assertFalse(calc(r));self.assertIn('echte 3er-Messung',output(r))

    def test_si_formula_median_spread_target_and_input_snapshot(self):
        r=self.new();setup(r);v=calc(r);expected=independent(200,6,[99,100,101],15)
        for k,want in expected.items():self.assertAlmostEqual(want,v[k],places=10,msg=k)
        self.assertEqual(9.6,v['tension']);self.assertEqual(125,v['target_frequency']);self.assertEqual(-5.4,v['delta'])
        self.assertEqual(dict(span=200,mass=6,f1=99,f2=100,f3=101,target=15),{k:v[k]for k in FIELDS.values()})
        self.assertIn('Naeherung',output(r));self.assertIn('keine Abnahme',output(r))

    def test_permutations_use_median_not_first_sample_or_mean(self):
        r=self.new()
        for values in itertools.permutations([50,100,200]):
            r.cmd('BELT_TENSION_SET SPAN=200 MASS=6 TARGET=0 F1=%s F2=%s F3=%s'%values)
            v=calc(r);self.assertEqual(100,v['median']);self.assertEqual(150,v['spread']);self.assertEqual(9.6,v['tension'])
            self.assertEqual(50,v['minimum']);self.assertEqual(200,v['maximum'])

    def test_dimensions_and_square_scaling_against_decimal_oracle(self):
        r=self.new()
        for span,mass,f in ((100,10,50),(200,10,50),(100,20,50),(100,10,100),(1,.01,.1),(2000,100,1000)):
            r.cmd(f'BELT_TENSION_SET SPAN={span} MASS={mass} F1={f} F2={f} F3={f} TARGET=0');v=calc(r)
            expected=independent(span,mass,[f,f,f]);self.assertAlmostEqual(expected['tension'],v['tension'],places=10)
            self.assertEqual(0,v['spread']);self.assertEqual(0,v['target_frequency']);self.assertEqual(0,v['delta'])

    def test_missing_target_is_not_zero_newton_recommendation(self):
        r=self.new();r.cmd('BELT_TENSION_SET SPAN=200 MASS=6 F1=100 F2=100 F3=100');v=calc(r)
        self.assertEqual(0,v['target']);self.assertEqual(9.6,v['tension']);self.assertIn('Hersteller-Soll fehlt',output(r))

    def test_partial_entry_cannot_calculate_until_all_three_samples_are_present(self):
        r=self.new();r.cmd('BELT_TENSION_SET SPAN=200 MASS=6 TARGET=15');self.assertFalse(calc(r))
        for key in ('F1','F2'):
            r.cmd(f'BELT_TENSION_SET {key}=100');self.assertFalse(calc(r))
        r.cmd('BELT_TENSION_SET F3=100');self.assertEqual(9.6,calc(r)['tension'])

    def test_geometry_edits_and_first_sample_begin_new_series_and_invalidate_result(self):
        r=self.new()
        for change in ('SPAN=250','MASS=7','TARGET=20','F2=105','F1=95'):
            setup(r);self.assertTrue(calc(r));r.cmd('BELT_TENSION_SET '+change)
            self.assertFalse(ui(r)['result']);provided=change.split('=')[0]
            for key in ('F1','F2','F3'):
                if key!=provided:self.assertEqual(0,ui(r)[key.lower()],change)
            self.assertFalse(calc(r))
        setup(r);r.cmd('BELT_TENSION_SET SPAN=250');self.assertTrue(all(ui(r)[k]==0 for k in ('f1','f2','f3')))
        setup(r);r.cmd('BELT_TENSION_SET F1=95');self.assertEqual(0,ui(r)['f2']);self.assertEqual(0,ui(r)['f3'])

    def test_new_measurement_retains_specification_reset_clears_everything(self):
        r=self.new();setup(r);calc(r);r.cmd('BELT_TENSION_NEW')
        self.assertEqual((200,6,15),(ui(r)['span'],ui(r)['mass'],ui(r)['target']))
        self.assertEqual((0,0,0,{}),(ui(r)['f1'],ui(r)['f2'],ui(r)['f3'],ui(r)['result']))
        r.cmd('BELT_TENSION_RESET');self.assertTrue(all(ui(r)[k]==0 for k in FIELDS.values()));self.assertFalse(calc(r))

    def test_set_validation_is_atomic_for_all_fields_and_no_typo_parameter_is_ignored(self):
        r=self.new();setup(r);calc(r)
        for key,(low,high)in LIMITS.items():
            for bad in ('nan','inf','-inf','garbage',str(-low),str(low/2),str(high+.1)):
                before=deepcopy(ui(r));r.cmd(f'BELT_TENSION_SET {key}={bad}');self.assertEqual(before,ui(r),(key,bad))
        for cmd in ('BELT_TENSION_SET FREQUENCY=100','BELT_TENSION_SET SPAN=250 MASS=oops','BELT_TENSION_SET APPLY=1','BELT_TENSION_SET'):
            before=deepcopy(ui(r));r.cmd(cmd);self.assertEqual(before,ui(r),cmd)

    def test_calculate_revalidates_damaged_state_and_clears_stale_result(self):
        r=self.new()
        for key in FIELDS.values():
            for bad in (float('nan'),float('inf'),-1,None,'bad'):
                setup(r);calc(r);ui(r)[key]=bad;self.assertFalse(calc(r),(key,bad))

    def test_all_commands_are_ram_only_and_have_no_machine_or_preference_side_effects(self):
        for state in ('standby','printing','paused'):
            r=self.new();r.stats.state=state
            # Rendering refreshes virtual-SD and pause-resume mirrors. Populate
            # them before the baseline so fixture bookkeeping is not a device effect.
            r.sync()
            before=deepcopy(r.p);before.pop('gcode_macro _BELT_TENSION_UI');before.pop('virtual_sdcard');before.pop('print_stats')
            start=len(r.events);setup(r);calc(r);r.cmd('BELT_TENSION_NEW\nBELT_TENSION_RESET')
            after=deepcopy(r.p);after.pop('gcode_macro _BELT_TENSION_UI');after.pop('virtual_sdcard');after.pop('print_stats')
            self.assertEqual(before,after)
            self.assertTrue(all(n in ('SET_GCODE_VARIABLE','RESPOND')for n,p in r.events[start:]))
            self.assertTrue(all(p['MACRO']=='_BELT_TENSION_UI'for n,p in r.events[start:]if n=='SET_GCODE_VARIABLE'))

    def test_all_six_active_sd_jobs_keep_snapshot_preferences_and_next_extrusion_unchanged(self):
        for case in CASES:
            with self.subTest(tool=case[0]),rig(case)as r:
                frozen=deepcopy(r.f);prefs=deepcopy(r.p['save_variables']['variables']);moves=len(r.moves)
                setup(r);self.assertTrue(calc(r));self.assertEqual(frozen,r.f);self.assertEqual(prefs,r.p['save_variables']['variables']);self.assertEqual(moves,len(r.moves))
                r.cmd('RESUME');r.finish();self.assertEqual('complete',r.stats.state)

    def test_lcd_only_sequence_and_empty_result_templates(self):
        c=configparser.RawConfigParser(interpolation=None);c.read(ROOT/'menus/lcd_menues.cfg');r=self.new()
        def lcd(cmd,field=None,value=None):
            r.cmd(ENV.from_string(c.get(MENU+' __'+(field or cmd),'gcode')).render(printer=r.p,menu={'input':value}))
        for state in ('empty','populated','no_target','new'):
            if state=='populated':
                for field,value in (('span',200),('mass',6),('target',15),('f1',99),('f2',100),('f3',101)):lcd('',field,value)
                lcd('calculate');self.assertEqual(9.6,ui(r)['result']['tension'])
            elif state=='no_target':
                r.cmd('BELT_TENSION_SET SPAN=200 MASS=6 TARGET=0 F1=99 F2=100 F3=101');lcd('calculate')
            elif state=='new':lcd('new')
            for sec in c.sections():
                if not sec.startswith(MENU):continue
                value=None
                if c.get(sec,'type')=='input':
                    field=sec.rsplit(' __',1)[1];value=ui(r)[field]
                for key in ('enable','name'):
                    if c.has_option(sec,key):
                        text=ENV.from_string(c.get(sec,key)).render(printer=r.p,menu={'input':value}).strip()
                        if key=='name':self.assertLessEqual(len(text),20,(sec,text))
        lcd('reset');self.assertFalse(ui(r)['result'])

    def test_wrong_unit_and_wrong_median_counter_mutations_fail_decimal_oracle(self):
        for old,new in (('/ 1000000000','/ 1000000'),('/ 1000000000','/ 1000000000000'),
                        ('set median = freq[1]','set median = (freq[0]+freq[1]+freq[2])/3')):
            r=self.new();section='gcode_macro BELT_TENSION_CALCULATE';body=r.cfg.get(section,'gcode');self.assertIn(old,body)
            r.cfg.set(section,'gcode',body.replace(old,new,1));r.cmd('BELT_TENSION_SET SPAN=200 MASS=6 F1=50 F2=100 F3=200')
            self.assertNotAlmostEqual(independent(200,6,[50,100,200])['tension'],calc(r)['tension'])

    def test_shipped_browser_evaluator_matches_lcd_for_empty_and_populated_snapshots(self):
        html=(ROOT/'web/index.html').read_text();a='// ==== R201 live evaluator';b='// ==== end R201 live evaluator ===='
        js=html[html.index(a):html.index(b)+len(b)]
        c=configparser.RawConfigParser(interpolation=None);c.read(ROOT/'menus/lcd_menues.cfg');r=self.new()
        for command in ('BELT_TENSION_RESET','BELT_TENSION_SET SPAN=200 MASS=6 TARGET=15 F1=99 F2=100 F3=101',
                        'BELT_TENSION_SET SPAN=2000 MASS=100 TARGET=0 F1=1000 F2=1000 F3=1000',
                        'BELT_TENSION_SET SPAN=1 MASS=.01 TARGET=1000 F1=.1 F2=.1 F3=.1'):
            r.cmd(command);calc(r);rows=[];expected=[]
            for sec in c.sections():
                if not sec.startswith(MENU):continue
                value=ui(r)[sec.rsplit(' __',1)[1]]if c.get(sec,'type')=='input'else None
                name=c.get(sec,'name');enable=c.get(sec,'enable',fallback='{True}')
                rows.append(dict(name=name,enable=enable,value=value))
                ctx=dict(printer=r.p,menu={'input':value})
                expected.append(dict(name=ENV.from_string(name).render(**ctx),enable=ENV.from_string(enable).render(**ctx)=='True'))
            payload={'gcode_macro _BELT_TENSION_UI':deepcopy(ui(r))}
            harness=js+'\nconst PR='+json.dumps(payload)+';const rows='+json.dumps(rows)+';console.log(JSON.stringify(rows.map(r=>({name:evalName(r.name,PR,r.value),enable:evalEnable(r.enable,PR)}))));'
            got=subprocess.check_output(['node','-e',harness],text=True)
            self.assertEqual(expected,json.loads(got),command)

    def test_legacy_calibrate_belt_body_is_unchanged_from_82(self):
        fixture=ROOT/'testfixtures/belt_diagnostic_26_82.cfg'
        self.assertEqual('45bb787c8c723793e5601bfd62341565760709fe70534be243805a1954b14a1c',hashlib.sha256(fixture.read_bytes()).hexdigest())
        # This regression must work in a shallow checkout, without any git call.
        with patch('subprocess.check_output',side_effect=AssertionError('history access forbidden')):
            old=configparser.RawConfigParser(interpolation=None);old.read(fixture)
            new=configparser.RawConfigParser(interpolation=None);new.read(ROOT/'macros/12_maintenance.cfg')
            self.assertEqual(old.get('gcode_macro CALIBRATE_BELT','gcode'),new.get('gcode_macro CALIBRATE_BELT','gcode'))

    def test_lcd_edits_route_through_validator_and_results_fit_20_columns(self):
        c=configparser.RawConfigParser(interpolation=None);c.read(ROOT/'menus/lcd_menues.cfg');r=self.new();setup(r);calc(r)
        for key,field in FIELDS.items():
            sec=MENU+' __'+field;self.assertEqual('input',c.get(sec,'type'))
            self.assertIn('BELT_TENSION_SET '+key+'={menu.input}',c.get(sec,'gcode'))
            label=ENV.from_string(c.get(sec,'name')).render(printer=r.p,menu={'input':c.getfloat(sec,'input_max')})
            self.assertLessEqual(len(label),16,(sec,label))
        for title in ('span','mass','samples','compare','model'):
            self.assertTrue(c.has_section(MENU+' __guide __'+title))
        for values in ('SPAN=200 MASS=6 TARGET=15 F1=99 F2=100 F3=101','SPAN=2000 MASS=100 TARGET=0 F1=1000 F2=1000 F3=1000','SPAN=1 MASS=.01 TARGET=1000 F1=.1 F2=.1 F3=.1'):
            r.cmd('BELT_TENSION_SET '+values);calc(r)
            for suffix in ('estimate','median','spread','target_value','target_frequency','delta','warning'):
                text=render(c.get(MENU+' __'+suffix,'name'),r.p).strip();self.assertLessEqual(len(text),20,(suffix,text))
        r.cmd('BELT_TENSION_NEW');self.assertFalse(ui(r)['result'])
        self.assertEqual('BELT_TENSION_CALCULATE',c.get(MENU+' __calculate','gcode').strip())
        self.assertEqual('BELT_TENSION_NEW',c.get(MENU+' __new','gcode').strip())
        self.assertEqual('BELT_TENSION_RESET',c.get(MENU+' __reset','gcode').strip())


if __name__=='__main__':unittest.main(verbosity=2)
