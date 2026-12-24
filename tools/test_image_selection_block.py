#!/usr/bin/env python3
"""Offline image selection, parser and source-boundary regression tests.

No Moonraker, printer, image deletion outside temporary directories, or movement.
Stat/name checks are not a concurrent-writer reservation or image validity proof.
"""
from pathlib import Path
import ast
import configparser
import os
import tempfile
import unittest

import r2_postproc as pp
from test_release43_flow_sd import Rig, ENV

ROOT = Path(__file__).resolve().parents[1]


class ImageNames(unittest.TestCase):
    def test_root_catalog_is_regular_safe_and_ordered(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for name in ('first.png', 'zweites bild.JPG', 'quote".png', "apost'rophe.jpg",
                         'x;M112.png', 'hash#name.jpg', 'back\\slash.png', 'newline\nname.png'):
                (root / name).write_bytes(name.encode())
            (root / 'dir.png').mkdir()
            (root / 'link.png').symlink_to(root / 'first.png')
            os.mkfifo(root / 'fifo.png')
            os.utime(root / 'first.png', (100, 100))
            os.utime(root / 'zweites bild.JPG', (200, 200))
            self.assertEqual(['zweites bild.JPG', 'first.png'], [name for _, name in pp._root_image_entries(d)])
            self.assertEqual(root / 'first.png', Path(pp._root_image_path(d, 'first.png')))
            for name in ('link.png', 'dir.png', 'fifo.png', '../first.png', '/first.png',
                         'a/first.png', 'hash#name.jpg', 'x;M112.png', 'unknown.png'):
                with self.subTest(name=name), self.assertRaises((ValueError, OSError)):
                    pp._root_image_path(d, name)

    def test_actual_delete_watcher_block_refuses_traversal_and_symlink(self):
        source = (ROOT / 'tools/r2_postproc.py').read_text()
        watch = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
        nodes = [n for n in ast.walk(watch) if isinstance(n, ast.Try) and n.body
                 and isinstance(n.body[0], ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == '_dn89' for t in n.body[0].targets)]
        self.assertEqual(1, len(nodes))
        code = compile(ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[])), '<actual watcher>', 'exec')
        class Skip(Exception): pass
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root/'real.png').write_bytes(b'original')
            (root/'link.png').symlink_to(root/'real.png')
            notices=[]
            env={'rv':{}, 'last_litho_del_nonce':None, 'directory':d,
                 '_safe_image_name':pp._safe_image_name, '_root_image_path':pp._root_image_path,
                 '_moonraker_gcode':notices.append, '_SkipHandler':Skip, 'os':os}
            for nonce, name in enumerate(('../real.png','link.png','bad;M112.png'), 1):
                env['rv']={'litho_del_nonce':str(nonce),'litho_del_file':name}
                exec(code, env)
                self.assertEqual(b'original', (root/'real.png').read_bytes())
            self.assertTrue((root/'link.png').is_symlink())
            self.assertFalse(any('bad;M112' in n for n in notices))
            env['rv']={'litho_del_nonce':'4','litho_del_file':'real.png'}
            exec(code, env)
            self.assertFalse((root/'real.png').exists())
            self.assertTrue(any('Image deleted:' in n for n in notices))

    def test_copy_blocks_hash_injection_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, 'sub', 'img#name.png')
            src.parent.mkdir(); src.write_bytes(b'original')
            with self.assertRaises(ValueError): pp._copy_picked_image(d, 'sub/img#name.png')
            self.assertEqual(b'original', src.read_bytes())
            self.assertEqual([], list(Path(d).glob('.r2-img-*.tmp')))


class ImageConfirm(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Rig(self.tmp.name)
        self.r.register('G4', lambda c: None)
        self.requests = []
        self.r.register('_GEN_QUEUE_INTAKE', lambda c: self.requests.append(dict(c.get_command_parameters())), extended=True)
        # UI notification renderer is a recording double in this fixture.
        self.r.register('NOTIFY', lambda c: self.r.events.append(('NOTIFY', dict(c.get_command_parameters()))), extended=True)
        self.state = self.r.p['gcode_macro _STATE']
        self.files = self.r.p['gcode_macro _SDM']
        self.state['mode'] = 'idle'
        self.files['litho_files'] = ['alpha.png', 'beta.jpg']
        self.sv = self.r.p['save_variables']['variables']

    def test_two_presses_bind_name_not_slot_for_all_image_generators(self):
        for macro, key, nonce in [('LITHO_CREATE','litho','litho_nonce'),
                                  ('STENCIL_CREATE','stencil','stencil_nonce'),
                                  ('COLORPIC_CREATE','cpic','colorpic_nonce')]:
            with self.subTest(macro=macro):
                self.state.update(gen_arm='', gen_arm_image='')
                self.sv[nonce] = 0
                self.files['litho_files'] = ['alpha.png', 'beta.jpg']
                self.r.cmd(f'{macro} INDEX=0 CONFIRM=1')
                self.assertEqual(key+'0', self.state['gen_arm'])
                self.assertEqual('alpha.png', self.state['gen_arm_image'])
                self.assertEqual(0, self.sv[nonce])
                self.files['litho_files'] = ['beta.jpg', 'alpha.png']
                self.r.cmd(f'{macro} INDEX=0 CONFIRM=1')
                self.assertEqual(0, self.sv[nonce])
                self.assertEqual('beta.jpg', self.state['gen_arm_image'])
                self.r.cmd(f'{macro} INDEX=0 CONFIRM=1')
                self.assertEqual(0, self.sv[nonce])
                self.assertEqual('beta.jpg', self.requests[-1]['SOURCE'])
                self.assertEqual({'STENCIL_CREATE':'stencil', 'LITHO_CREATE':'litho',
                                  'COLORPIC_CREATE':'colorpic'}[macro], self.requests[-1]['KIND'])
                self.assertEqual('', self.state['gen_arm_image'])
                source = 'stencil_file' if macro == 'STENCIL_CREATE' else 'litho_file'
                self.assertEqual('beta.jpg', self.sv[source])

    def test_invalid_or_empty_slot_never_arms_or_reuses_previous_image(self):
        self.sv['litho_file'] = 'previous.png'
        for macro in ('LITHO_CREATE','STENCIL_CREATE','COLORPIC_CREATE'):
            self.files['litho_files'] = []
            self.r.events.clear()
            self.r.cmd(f'{macro} INDEX=0 CONFIRM=1')
            self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE') for n, _ in self.r.events), macro)
            self.files['litho_files'] = ['x;M112.png']
            self.r.events.clear()
            self.r.cmd(f'{macro} INDEX=0 CONFIRM=1')
            self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE') for n, _ in self.r.events), macro)

    def test_timeout_and_unrelated_generator_disarm_image(self):
        self.r.cmd('LITHO_CREATE INDEX=0 CONFIRM=1')
        self.r.render('_GEN_ARM_CLEAR', kind='delayed_gcode')
        self.assertEqual('', self.state['gen_arm_image'])
        self.r.cmd('LITHO_CREATE INDEX=0 CONFIRM=1')
        self.r.cmd('_GEN_ARM KEY=other')
        self.assertEqual('', self.state['gen_arm_image'])
        self.r.cmd('LITHO_CREATE INDEX=0 CONFIRM=1')
        self.assertNotIn('litho_nonce', self.sv)

    def test_slot_with_every_disallowed_control_never_generates(self):
        for code in list(range(1, 32)) + [127]:
            self.files['litho_files']=['a'+chr(code)+'b.png']
            for macro in ('LITHO_CREATE','STENCIL_CREATE','COLORPIC_CREATE','LITHO_DEL_SLOT','STRINGART_PICK','STRINGART_IMG'):
                with self.subTest(code=code, macro=macro):
                    self.r.events.clear()
                    self.r.cmd(f'{macro} INDEX=0' if macro != 'STRINGART_IMG' else macro)
                    self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE') for n, _ in self.r.events))

    def test_actual_lcd_slot_names_and_exit_follow_current_image(self):
        cfg = configparser.RawConfigParser(interpolation=None, strict=False)
        cfg.read(ROOT / 'menus/lcd_menues.cfg')
        class Menu:
            def __init__(self): self.exits = 0
            def exit(self): self.exits += 1; return ''
        found = 0
        for section in cfg.sections():
            if not cfg.has_option(section, 'gcode'): continue
            gcode = cfg.get(section, 'gcode')
            for macro, key in [('LITHO_CREATE','litho'), ('STENCIL_CREATE','stencil'), ('COLORPIC_CREATE','cpic')]:
                for idx in range(10):
                    if f'{macro} INDEX={idx} CONFIRM=1' not in gcode: continue
                    found += 1
                    self.files['litho_files'] = ['alpha.png'] * 10
                    self.state.update(gen_arm=key+str(idx), gen_arm_image='alpha.png')
                    menu=Menu()
                    name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p, menu=menu)
                    ENV.from_string(gcode).render(printer=self.r.p, menu=menu)
                    self.assertIn('*', name, section)
                    self.assertEqual(1, menu.exits, section)
                    self.files['litho_files'][idx]='beta.jpg'
                    menu=Menu()
                    name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p, menu=menu)
                    ENV.from_string(gcode).render(printer=self.r.p, menu=menu)
                    self.assertNotIn('*', name, section)
                    self.assertEqual(0, menu.exits, section)
                    # Same name but a different inode/mtime revision must
                    # re-arm, and the menu must stay open for confirmation.
                    self.files['litho_files'][idx]='alpha.png'
                    self.files['litho_revs']=['new'] * 10
                    self.state['gen_arm_image_rev']='old'
                    menu=Menu()
                    name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p,menu=menu)
                    ENV.from_string(gcode).render(printer=self.r.p,menu=menu)
                    self.assertNotIn('*',name,section)
                    self.assertEqual(0,menu.exits,section)
                    self.files['litho_revs']=[]
                    self.state['gen_arm_image_rev']=''
        self.assertEqual(30, found)

    def test_actual_stringart_lcd_menu_does_not_exit_on_new_image(self):
        cfg=configparser.RawConfigParser(interpolation=None, strict=False)
        cfg.read(ROOT / 'menus/lcd_menues.cfg')
        section='menu __main __gen __stringart __go'
        class Menu:
            def __init__(self): self.exits=0
            def exit(self): self.exits+=1; return ''
        self.state.update(gen_arm='stringart', gen_arm_image='PHOTO:alpha.png')
        self.sv.update(stringart_pattern=1, stringart_src='alpha.png')
        for image, expected in [('alpha.png',1),('beta.jpg',0)]:
            self.sv['stringart_src']=image;menu=Menu()
            name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p,menu=menu)
            ENV.from_string(cfg.get(section,'gcode')).render(printer=self.r.p,menu=menu)
            self.assertEqual(expected,menu.exits)
            self.assertEqual(bool(expected),'AGAIN' in name)
        self.sv['stringart_src']='alpha.png'
        self.files['litho_revs']=['new-revision', 'other']
        self.state['gen_arm_image_rev']='old-revision';menu=Menu()
        name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p,menu=menu)
        ENV.from_string(cfg.get(section,'gcode')).render(printer=self.r.p,menu=menu)
        self.assertNotIn('AGAIN',name);self.assertEqual(0,menu.exits)

    def test_stringart_spiral_does_not_bind_stale_photo_revision(self):
        self.files['litho_revs']=['photo-revision','other-revision']
        self.sv.update(stringart_src='alpha.png',stringart_pattern=0)
        self.r.cmd('STRINGART_APPLY CONFIRM=1')
        self.assertEqual('SPIRAL',self.state['gen_arm_image'])
        self.assertEqual('',self.state['gen_arm_image_rev'])
        self.r.cmd('STRINGART_APPLY CONFIRM=1')
        self.assertNotIn('stringart_nonce',self.sv)
        self.assertEqual('stringart',self.requests[-1]['KIND'])
        self.assertEqual('0',self.requests[-1]['PATTERN'])

    def test_stringart_confirmation_binds_pattern_and_source(self):
        self.sv.update(stringart_src='alpha.png', stringart_pattern=1)
        self.r.cmd('STRINGART_APPLY CONFIRM=1')
        self.assertEqual('PHOTO:alpha.png', self.state['gen_arm_image'])
        self.sv['stringart_src']='beta.jpg'
        self.r.cmd('STRINGART_APPLY CONFIRM=1')
        self.assertEqual('PHOTO:beta.jpg', self.state['gen_arm_image'])
        self.assertNotIn('stringart_nonce', self.sv)
        self.r.cmd('STRINGART_APPLY CONFIRM=1')
        self.assertNotIn('stringart_nonce', self.sv)
        self.assertEqual('beta.jpg',self.requests[-1]['SOURCE'])
        self.assertEqual('1',self.requests[-1]['PATTERN'])
        self.assertEqual('', self.state['gen_arm_image'])

    def test_plot_text_menu_stays_open_if_filename_changed_after_arming(self):
        cfg=configparser.RawConfigParser(interpolation=None, strict=False)
        cfg.read(ROOT/'menus/lcd_menues.cfg')
        section='menu __main __gen __plot __txt __run'
        class Menu:
            def __init__(self):self.exits=0
            def exit(self):self.exits+=1;return ''
        self.state.update(gen_arm='plottext',gen_arm_image='first.txt')
        self.sv['plot_name_buf']='second'
        menu=Menu()
        name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p,menu=menu)
        ENV.from_string(cfg.get(section,'gcode')).render(printer=self.r.p,menu=menu)
        self.assertNotIn('AGAIN',name);self.assertEqual(0,menu.exits)
        self.sv['plot_name_buf']='first';menu=Menu()
        name=ENV.from_string(cfg.get(section,'name')).render(printer=self.r.p,menu=menu)
        ENV.from_string(cfg.get(section,'gcode')).render(printer=self.r.p,menu=menu)
        self.assertIn('AGAIN',name);self.assertEqual(1,menu.exits)

    def test_delete_is_name_bound_and_busy_guarded(self):
        self.r.cmd('LITHO_DEL_SLOT INDEX=0')
        self.assertEqual('alpha.png', self.state['litho_del_arm'])
        self.files['litho_files'] = ['beta.jpg', 'alpha.png']
        self.r.cmd('LITHO_DEL_SLOT INDEX=0')
        self.assertEqual('beta.jpg', self.state['litho_del_arm'])
        self.assertNotIn('litho_del_nonce', self.sv)
        self.state['mode'] = 'paused'
        self.r.cmd('LITHO_DEL_SLOT INDEX=0')
        self.assertNotIn('litho_del_nonce', self.sv)
        self.state['mode'] = 'idle'
        self.r.cmd('LITHO_DEL_SLOT INDEX=0')
        self.assertEqual('beta.jpg', self.sv['litho_del_file'])
        self.assertEqual(1, self.sv['litho_del_nonce'])

    def test_colorpic_rejects_busy_or_unsafe_direct_before_preference_writes(self):
        for mode, stats in [('printing','printing'), ('paused','paused'), ('filament','standby')]:
            self.state['mode'] = mode; self.r.stats.state = stats
            self.r.events.clear()
            self.r.cmd('GEN_COLORPIC SRC=photo.png WIDTH=99')
            self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE') for n, _ in self.r.events))
        self.state['mode']='idle';self.r.stats.state='standby'
        for cmd in ("GEN_COLORPIC SRC=../bad.png WIDTH=99", "COLORPIC_CREATE SRC=../bad.png"):
            self.r.events.clear();self.r.cmd(cmd)
            self.assertFalse(any(n in ('SAVE_VARIABLE','SET_GCODE_VARIABLE') for n, _ in self.r.events))


if __name__ == '__main__': unittest.main(verbosity=2)
