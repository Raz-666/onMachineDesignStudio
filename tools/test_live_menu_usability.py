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
                after=[x for x in children(self.now,parent) if x not in ('__priority','__acceffective')]
                self.assertEqual(before,after)
        self.assertEqual(['__spd','__mv','__acc','__mcr','__scv','__acceffective','__priority'], children(self.now,'__main __live __lmo __vel'))
        self.assertEqual(['__lret','__lretspd','__lunret','__lunretx','__priority'], children(self.now,'__main __live __lmo __lrm'))
    def test_normal_control_bodies_are_unchanged(self):
        for parent,ids in self.parents.items():
            for child in children(self.old,parent):
                if child not in ids:
                    sec='menu '+parent+' '+child
                    self.assertEqual(dict(self.old.items(sec)),dict(self.now.items(sec)),sec)
    def test_each_release_has_identical_command_and_short_english_label(self):
        for parent,ids in self.parents.items():
            for name in ids:
                before='menu '+parent+' '+name; after='menu '+parent+' __priority '+name
                self.assertEqual(self.old.get(before,'gcode'),self.now.get(after,'gcode'))
                label=self.now.get(after,'name')
                self.assertTrue(label.startswith('Release '),label)
                self.assertLessEqual(len(label),16,label)
    def test_help_explains_no_immediate_reset_and_lcd_receives_message(self):
        for parent in self.parents:
            section='menu '+parent+' __priority __help'
            g=self.now.get(section,'gcode').lower()
            self.assertIn('m117 ',g);self.assertIn('current',g)
            self.assertTrue('unchanged' in g or 'without changing' in g,section)
    def test_web_menu_has_identical_order_and_actions(self):
        nodes={}
        def walk(n):
            nodes[n['id']]=n
            for c in n.get('children',[]):walk(c)
        walk(json.loads((ROOT/'web/menu_structure.json').read_text())['tree'])
        for parent,ids in self.parents.items():
            self.assertEqual([parent+' '+x for x in children(self.now,parent)],[x['id'] for x in nodes[parent]['children']])
            for name in ids:
                ident=parent+' __priority '+name
                self.assertEqual(self.now.get('menu '+ident,'gcode').strip().splitlines(), nodes[ident]['gcode'])
        self.assertNotIn('LIVE frei', (ROOT/'menus/lcd_menues.cfg').read_text())

if __name__=='__main__':unittest.main(verbosity=2)
