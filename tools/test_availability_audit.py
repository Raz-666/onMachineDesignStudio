import tempfile
import unittest
from pathlib import Path
from r2_availability_audit import classify, inventory


class AvailabilityAudit(unittest.TestCase):
    def test_real_inventory_reports_hidden_rows_and_replaced_blocks_api(self):
        report=inventory()
        self.assertEqual([],report['menu_unresolved_literal_commands'])
        rows={row['section']:row for row in report['menu_literal_false']}
        self.assertNotIn('__main __gen __rc __colors',rows)
        self.assertIn('__main __live __temp __fclamp',rows)
        self.assertFalse(any(row['function']=='erzeuge_block_gcode' for row in report['unconditional_raise_functions']))
        self.assertTrue(any(row['function']=='_iter_source_pts' for row in report['unconditional_raise_functions']))
        inherited={row['section']:row for row in report['menu_inherited_literal_false']}
        self.assertNotIn('__main __gen __bricks __cat',rows)
        self.assertNotIn('__main __gen __bricks __cat __br __B1x1',inherited)
        self.assertNotIn('__main __gen __bricks __fig',rows)
        self.assertNotIn('__main __gen __bricks __fig __scl',inherited)
        for suffix in ('__usr', '__fig __usr'):
            parent='__main __gen __bricks '+suffix
            self.assertNotIn(parent,rows)
            self.assertNotIn(parent+' __p0',inherited)
        self.assertNotIn('__main __gen __bricks __botanicals',inherited)

    def test_bricks_info_matches_partial_and_empty_job_contract_in_lcd_and_web(self):
        import json
        root=Path(__file__).resolve().parent.parent
        cfg=(root/'menus/lcd_menues.cfg').read_text()
        section=cfg.split('[menu __main __gen __bricks __info]',1)[1].split('\n[menu ',1)[0]
        self.assertIn('Fehlende Quellen werden vermerkt',section)
        self.assertIn('Ersatz ist gekennzeichnet',section)
        self.assertIn('Leerauftrag moeglich',section)
        self.assertIn('Ungueltige Geometrie stoppt',section)
        doc=json.loads((root/'web/menu_structure.json').read_text())
        def walk(node):
            yield node
            for child in node.get('children',[]):yield from walk(child)
        info=next(n for n in walk(doc['tree']) if n['id']=='__main __gen __bricks __info')
        self.assertTrue(any('Fehlende Quellen werden vermerkt' in line for line in info['gcode']))
        self.assertTrue(any('Leerauftrag moeglich' in line for line in info['gcode']))

    def test_generic_route_is_visible_separate_and_clearly_not_original(self):
        cfg=(Path(__file__).resolve().parent.parent/'menus/lcd_menues.cfg').read_text()
        def section(name):
            return cfg.split('[menu '+name+']',1)[1].split('\n[menu ',1)[0]
        parent=section('__main __gen __bricks __cat')
        self.assertNotIn('enable: {False}',parent)
        self.assertIn('Generic Katalog',parent)
        self.assertIn('BRICK_ADD CODE=B1x1',section('__main __gen __bricks __cat __br __B1x1'))
        create=section('__main __gen __bricks __create')
        self.assertNotIn('enable: {False}',create)
        self.assertIn('BRICK_CREATE CONFIRM=1',create)
        self.assertIn('keine verifizierten Originalteile',section('__main __gen __bricks __how'))
        self.assertIn('getrennt vom Original-Basket',section('__main __gen __bricks __how'))
        figures=section('__main __gen __bricks __fig')
        self.assertNotIn('enable: {False}',figures)
        self.assertIn('Generic Figuren',figures)
        self.assertIn('GEN_FIGURES CONFIRM=1',section('__main __gen __bricks __fig __go'))
        self.assertIn('not verified original',section('__main __gen __bricks __fig __how'))

    def test_generic_preset_paths_explain_scope_and_use_stable_names(self):
        import json
        root=Path(__file__).resolve().parent.parent
        cfg=(root/'menus/lcd_menues.cfg').read_text()
        exported=json.loads((root/'web/menu_structure.json').read_text())
        def walk(node):
            yield node
            for child in node.get('children',[]):yield from walk(child)
        web={n['id']:n for n in walk(exported['tree'])}
        for suffix,gen,label in [('__usr','bricks','GBricks'),('__kit __usr','brickkit','Kit'),
                                 ('__fig __usr','figures','GFigure')]:
            prefix='__main __gen __bricks '+suffix
            def sec(part):return cfg.split('[menu '+prefix+part+']',1)[1].split('\n[menu ',1)[0]
            self.assertNotIn('enable: {False}',sec(''))
            self.assertIn('settings only',sec(' __info'))
            self.assertIn('_GEN_PRESET ACTION=info GEN='+gen,sec(' __info'))
            self.assertIn('_GEN_PRESET ACTION=save GEN='+gen+' NAME='+label,sec(' __save'))
            self.assertIn(prefix,web)
            for i in range(8):
                self.assertIn('_GEN_PRESET ACTION=load GEN='+gen+' SLOT='+str(i),sec(' __p%d __ld'%i))
                self.assertIn('_GEN_PRESET ACTION=delete GEN='+gen+' SLOT='+str(i),sec(' __p%d __del'%i))

    def test_user_documents_do_not_claim_unverified_figure_fit(self):
        from pypdf import PdfReader
        root=Path(__file__).resolve().parent.parent
        manual=(root/'MANUAL.md').read_text()
        self.assertIn('Assembly,\nmovement, grip and compatibility require a physical test',manual)
        self.assertNotIn('only 100 % mates with the system',manual)
        self.assertIn('MODE=PARTS/AUDIT/NATIVE',manual)
        for name in ('MANUAL.pdf','BRICKS.pdf'):
            with self.subTest(name=name):
                text='\n'.join(page.extract_text() or '' for page in PdfReader(root/'docs'/'handbuecher'/name).pages).lower()
                for obsolete in ('only 100 % mates','klebefrei @ 100 %','they swing',
                                 'historical console-only figures'):
                    self.assertNotIn(obsolete,text)
        source=(root/'tools/make_bricks_pdf.py').read_text()
        self.assertNotIn('klebefrei @ 100 %',source)
        self.assertIn('Passung müssen bei jedem Maßstab getestet',source)

    def test_new_generic_menu_respond_text_is_safe_for_klipper_comments(self):
        cfg=(Path(__file__).resolve().parent.parent/'menus/lcd_menues.cfg').read_text()
        for suffix in ('info','how','set __brim','fig __scl','fig __mod __parts',
                       'fig __mod __one','fig __brim','fig __how'):
            block=cfg.split('[menu __main __gen __bricks __'+suffix+']',1)[1].split('\n[menu ',1)[0]
            for line in block.splitlines():
                if 'RESPOND MSG=' in line:self.assertNotIn(';',line,suffix)

    def test_parent_disabled_children_are_inventoried_without_assuming_dynamic_state(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'menus').mkdir();(root/'tools').mkdir()
            (root/'menus/lcd_menues.cfg').write_text(
                '[menu __main]\ntype: list\n'
                '[menu __main __old]\ntype: list\nenable: {False}\n'
                '[menu __main __old __child]\ntype: command\n'
                '[menu __main __old __inner]\ntype: list\nenable: {False}\n'
                '[menu __main __old __inner __grandchild]\ntype: command\n'
                '[menu __main __dynamic]\ntype: command\nenable: {printer.foo}\n')
            report=inventory(root)
            inherited={row['section']:row for row in report['menu_inherited_literal_false']}
            self.assertEqual(['__main __old'],inherited['__main __old __child']['disabled_ancestors'])
            self.assertEqual(['__main __old','__main __old __inner'],
                             inherited['__main __old __inner __grandchild']['disabled_ancestors'])
            self.assertNotIn('__main __dynamic',inherited)
            self.assertEqual(2,len(report['menu_literal_false']))

    def test_unresolved_literal_command_reports_live_row_not_hidden_descendants(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name in ('menus','macros','tools'):(root/name).mkdir()
            (root/'macros/commands.cfg').write_text('[gcode_macro REAL_COMMAND]\ngcode: M117 Ready\n')
            (root/'menus/lcd_menues.cfg').write_text(
                '[menu __main __active]\ntype: command\ngcode:\n'
                '    REAL_COMMAND ARG=1\n    M117 Ready\n    MISSING_COMMAND VALUE=1\n'
                '    # NOT_A_COMMAND\n    {% if condition %}\n    DYNAMIC_TARGET\n    {% endif %}\n'
                '[menu __main __disabled]\nenable: {0}\ngcode: HIDDEN_COMMAND\n'
                '[menu __main __disabled __child]\ngcode: HIDDEN_CHILD\n')
            report=inventory(root)
            commands=[(x['section'],x['command']) for x in report['menu_unresolved_literal_commands']]
            # Static names inside Jinja are conservatively listed too; runtime
            # branch truth and installed includes are not determined here.
            self.assertEqual([('__main __active','MISSING_COMMAND'),('__main __active','DYNAMIC_TARGET')],commands)
            self.assertTrue(all(x['line']>0 for x in report['menu_unresolved_literal_commands']))

    def test_new_disabled_siblings_do_not_inherit_legacy_labels(self):
        for section in ('__main __sdcard __browse', '__main __sdcard __f40',
                        '__main __sdcard __f0 __new', '__main __live __temp __fnew'):
            with self.subTest(section=section):self.assertEqual('REVIEW',classify(section))
        self.assertEqual('LEGACY_BROWSER_ROWS',classify('__main __sdcard __f39'))
        self.assertEqual('BRICKS_DISABLED_REVIEW',classify('__main __gen __bricks __new'))

    def test_zero_and_commented_literal_disabled_rows_are_found(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'menus').mkdir();(root/'tools').mkdir()
            (root/'menus/lcd_menues.cfg').write_text(
                '[menu __main __sdcard __browse]\nenable: {0} # new disable\n'
                '[menu __main __sdcard __browse __row]\nenable: {printer.foo}\n'
                '[menu __main __new]\nenable: {false}\n')
            result=inventory(root)
            rows={x['section']:x for x in result['menu_literal_false']}
            self.assertEqual({'__main __sdcard __browse','__main __new'},set(rows))
            self.assertEqual('REVIEW',rows['__main __sdcard __browse']['classification'])
            inherited=result['menu_inherited_literal_false']
            self.assertEqual(['__main __sdcard __browse'],inherited[0]['disabled_ancestors'])
            self.assertEqual('REVIEW',inherited[0]['classification'])

    def test_new_unclassified_false_row_requires_review(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'menus').mkdir();(root/'tools').mkdir()
            (root/'menus/lcd_menues.cfg').write_text('[menu __main __new]\ntype: command\nenable: {False}\nname: x\n')
            (root/'tools/demo.py').write_text('def inactive():\n    raise NotImplementedError\n')
            report=inventory(root)
            self.assertEqual('REVIEW',report['menu_literal_false'][0]['classification'])
            self.assertEqual('inactive',report['unconditional_raise_functions'][0]['function'])
        self.assertEqual('REVIEW',classify('__main __unknown'))

if __name__ == '__main__': unittest.main()
