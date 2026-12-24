"""Static inventory contracts; no printer or resource measurement involved."""
import hashlib
from pathlib import Path
import tempfile
import unittest

import r2_resource_inventory as audit


class ResourceInventoryTests(unittest.TestCase):
    def test_sections_comments_dynamic_values_and_source_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'macros').mkdir()
            (root / 'menus').mkdir()
            content = ('# SAVE_VARIABLE VARIABLE=comment\n'
                       '[delayed_gcode _POLL]\n'
                       'initial_duration: 2.0 # seconds\n'
                       'gcode:\n'
                       '  SAVE_VARIABLE VARIABLE=answer VALUE=42\n'
                       '  UPDATE_DELAYED_GCODE ID=_POLL DURATION={period}\n'
                       '[gcode_macro DYNAMIC]\n'
                       'gcode:\n'
                       '  SAVE_VARIABLE VARIABLE={name} VALUE=0\n'
                       '  UPDATE_DELAYED_GCODE ID={target} DURATION=1\n'
                       '  SAVE_VARIABLE VARIABLE=prefix{suffix} VALUE=0\n')
            (root / 'macros' / 'a.cfg').write_text(content)
            data = audit.inventory(root)
            self.assertEqual(hashlib.sha256(content.encode()).hexdigest(),
                             data['sources'][0]['sha256'])
            self.assertEqual('2.0', data['delayed_gcode'][0]['initial_duration'])
            self.assertEqual(['answer', None, None], [x['variable'] for x in data['save_variable_sites']])
            self.assertEqual(['_POLL', None], [x['id'] for x in data['update_delayed_gcode_sites']])
            self.assertEqual([5, 9, 11], [x['line'] for x in data['save_variable_sites']])
            self.assertEqual('gcode_macro DYNAMIC', data['save_variable_sites'][1]['section'])
            self.assertEqual(data, audit.inventory(root))

    def test_no_initial_duration_is_not_invented(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'macros'
            path.mkdir()
            (path / 'test.cfg').write_text('[delayed_gcode TEST]\ngcode:\n  M117 ok\n')
            self.assertIsNone(audit.inventory(tmp)['delayed_gcode'][0]['initial_duration'])


if __name__ == '__main__':
    unittest.main()
