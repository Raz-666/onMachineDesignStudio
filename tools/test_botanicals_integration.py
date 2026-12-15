"""End-to-end offline integration checks for the distinct native STL option."""
import ast
import json
from pathlib import Path
import re
import shlex
import tempfile
import types
import unittest
from jinja2 import Environment
from r2_extra_generators import run_export

ROOT = Path(__file__).resolve().parents[1]


class BotanicalIntegrationTests(unittest.TestCase):
    def test_native_export_is_separate_and_does_not_claim_gcode(self):
        with tempfile.TemporaryDirectory() as d:
            values = {'botanical_plant': 'rose', 'botanical_posture': 'geneigt',
                      'botanical_quantity': 2, 'bricks_layer_h': .16}
            paths, message = run_export('botanicals_native', values, d, .6,
                                        (0, -3, 220, 217))
            self.assertIn('Eigenentwurf', message)
            self.assertTrue(all(Path(p).is_file() for p in paths))
            self.assertTrue(Path(paths[0]).with_name('assembly.svg').is_file())
            kit = json.loads(Path(paths[0]).read_text())
            self.assertFalse(kit['print_ready'])
            self.assertEqual(kit['plant'], 'rose')
            self.assertEqual(kit['posture'], 'geneigt')
            self.assertTrue(any(p.endswith('plate-01.stl') for p in paths))
            self.assertFalse(any(p.endswith('.gcode') for p in paths))
            self.assertTrue(all(Path(d).resolve() in Path(p).resolve().parents
                                for p in paths))
            paths2, _ = run_export('botanicals_native', values, d, .6,
                                   (0, -3, 220, 217))
            self.assertNotEqual(Path(paths[0]).parent, Path(paths2[0]).parent)

    def test_queue_validation_and_cancel_cleanup(self):
        from r2_job_service import validate_job_output
        with tempfile.TemporaryDirectory() as d:
            paths, _ = run_export('botanicals_native', {'botanical_plant': 'rose'}, d, .6, (0, 0, 220, 220))
            for path in paths:
                result = validate_job_output(path, root_dir=d)
                self.assertTrue(result['ok'], result)
            existing = Path(paths[0]).parent
            calls = [0]
            def cancel():
                calls[0] += 1
                if calls[0] == 11:
                    raise RuntimeError('cancel requested')
            with self.assertRaisesRegex(RuntimeError, 'cancel requested'):
                run_export('botanicals_native', {'botanical_plant': 'rose', 'botanical_quantity': 12},
                           d, .6, (0, 0, 220, 220), tick=cancel)
            self.assertTrue(existing.exists())
            self.assertEqual(list(existing.parent.iterdir()), [existing])

    def test_lcd_macro_mode_is_frozen_before_submission(self):
        source = (ROOT / 'macros/19_bricks.cfg').read_text()
        block = re.search(r'(?ms)^\[gcode_macro GEN_BOTANICALS\]\n(.*?)(?=^\[|\Z)', source).group(1)
        body = block.split('gcode:\n', 1)[1]
        body = '\n'.join(line[4:] if line.startswith('    ') else line
                         for line in body.splitlines())
        env = Environment(variable_start_string='{', variable_end_string='}')
        saved = types.SimpleNamespace(variables={})
        class P(dict):
            __getattr__ = dict.__getitem__
        for mode in ('AUDIT', 'NATIVE'):
            printer = P({'save_variables': saved,
                         'gcode_macro _STATE': {'gen_arm': 'botanicalnative' if mode == 'NATIVE' else 'botanicals'}})
            result = env.from_string(body).render(printer=printer,
                                                 params={'MODE': mode, 'CONFIRM': '1'})
            lines = [line.strip() for line in result.splitlines() if line.strip() and not line.lstrip().startswith('#')]
            mode_line = next(line for line in lines if 'VARIABLE=botanical_export_mode' in line)
            nonce_line = next(line for line in lines if '_GEN_QUEUE_INTAKE KIND=botanicals' in line)
            self.assertLess(lines.index(mode_line), lines.index(nonce_line))
            token = next(x for x in shlex.split(mode_line) if x.startswith('VALUE='))
            self.assertEqual(ast.literal_eval(token.split('=', 1)[1]), mode)
        lcd = (ROOT / 'menus/lcd_menues.cfg').read_text()
        parent = re.search(r'(?ms)^\[menu __main __gen __bricks __botanicals\]\n(.*?)(?=^\[|\Z)', lcd).group(1)
        self.assertNotIn('enable: {False}', parent)
        self.assertIn("'gcode_macro GEN_BOTANICALS' in printer", parent)
        self.assertIn('GEN_BOTANICALS MODE=NATIVE CONFIRM=1', lcd)
        self.assertIn('GEN_BOTANICALS CONFIRM=1', lcd)


if __name__ == '__main__':
    unittest.main()
