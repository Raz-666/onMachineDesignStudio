"""Candidate dependency paths, not runtime execution proofs."""
from pathlib import Path
import tempfile
import unittest

import r2_resource_paths as paths


class ResourcePathsTests(unittest.TestCase):
    def test_indirect_calls_recursion_duplicates_and_dynamic_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'macros').mkdir()
            (root / 'menus').mkdir()
            (root / 'macros/a.cfg').write_text('''[delayed_gcode TIMER]
gcode:
  {% if flag %} _ENTRY
  {dynamic_command}
  _UNKNOWN
[delayed_gcode OTHER]
gcode:
  SAVE_VARIABLE VARIABLE=direct VALUE=1
[gcode_macro _ENTRY]
gcode:
  _HELPER
  _ENTRY
[gcode_macro _HELPER]
gcode:
  SAVE_VARIABLE VARIABLE=result VALUE=2
  SAVE_VARIABLE VARIABLE={dynamic} VALUE=3
[gcode_macro _HELPER]
gcode:
  SAVE_VARIABLE VARIABLE=duplicate VALUE=4
''')
            data = paths.analyze(root)
            first, second = data['timers']
            self.assertEqual('TIMER', first['timer']['name'])
            self.assertEqual(4, first['reachable_sections'])
            self.assertEqual(['result', None, 'duplicate'],
                             [w['variable'] for w in first['candidate_writes']])
            self.assertEqual(['TIMER', '_ENTRY', '_HELPER'],
                             [s['name'] for s in first['candidate_writes'][0]['via']])
            self.assertEqual([3, 11], [s['call_line'] for s in first['candidate_writes'][0]['via'][:-1]])
            self.assertEqual('_UNKNOWN', first['unresolved_underscore_commands'][0]['command'])
            self.assertGreater(first['dynamic_line_count'], 0)
            self.assertEqual(['direct'], [w['variable'] for w in second['candidate_writes']])
            self.assertEqual(data, paths.analyze(root))

    def test_changed_source_is_not_reported_under_old_hash(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'macros').mkdir()
            source = root/'macros/a.cfg'
            source.write_text('[delayed_gcode TEST]\ngcode:\n  M117 old\n')
            original = paths.inventory.inventory
            def changed(root):
                result = original(root)
                source.write_text('[delayed_gcode TEST]\ngcode:\n  M117 new\n')
                return result
            with patch.object(paths.inventory, 'inventory', side_effect=changed):
                with self.assertRaisesRegex(RuntimeError, 'source changed'):
                    paths.analyze(root)

    def test_comments_names_and_only_real_macro_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'macros').mkdir()
            (root/'macros/a.cfg').write_text('''[delayed_gcode poll]
gcode:
  # _WRITER
  _writer PARAM=1
  SAVE_VARIABLE VARIABLE=foo{suffix} VALUE=1
[menu __writer]
gcode:
  SAVE_VARIABLE VARIABLE=menu VALUE=1
[gcode_macro _WRITER]
gcode:
  SAVE_VARIABLE VARIABLE=real VALUE=1
''')
            result = paths.analyze(root)['timers'][0]
            self.assertEqual([None, 'real'], [x['variable'] for x in result['candidate_writes']])
            self.assertEqual(2, result['reachable_sections'])


if __name__ == '__main__':
    unittest.main()
