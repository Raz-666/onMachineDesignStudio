import tempfile
import unittest
from pathlib import Path
from r2_availability_audit import classify, inventory


class AvailabilityAudit(unittest.TestCase):
    def test_real_inventory_reports_hidden_rows_and_replaced_blocks_api(self):
        report=inventory()
        rows={row['section']:row for row in report['menu_literal_false']}
        self.assertIn('__main __gen __rc __colors',rows)
        self.assertEqual('RC_COLOR_VIEW_REVIEW',rows['__main __gen __rc __colors']['classification'])
        self.assertIn('__main __live __temp __fclamp',rows)
        self.assertFalse(any(row['function']=='erzeuge_block_gcode' for row in report['unconditional_raise_functions']))
        self.assertTrue(any(row['function']=='_iter_source_pts' for row in report['unconditional_raise_functions']))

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
