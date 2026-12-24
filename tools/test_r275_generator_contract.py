"""R275 checks the actual current generator set, not a permissive count."""
from pathlib import Path
import unittest
from r275_docs_mold_pdf_check import _eval_gen_list, _generator_contract

ROOT = Path(__file__).resolve().parents[1]


class GeneratorContract(unittest.TestCase):
    def setUp(self):
        self.rows = _eval_gen_list(str(ROOT/'tools'/'make_generators_pdf.py'))
        self.menu = (ROOT/'menus'/'lcd_menues.cfg').read_text(encoding='utf8')

    def test_current_set_and_casting_molds_location(self):
        self.assertEqual(14, len(self.rows))
        self.assertEqual([], _generator_contract(self.rows, self.menu))
        mold = next(row for row in self.rows if row[0] == '__mold')
        self.assertEqual('Pre-Print &gt; Tools &gt; Casting molds', mold[2])

    def test_missing_duplicate_path_and_missing_menu_are_detected(self):
        self.assertTrue(_generator_contract(self.rows[:-1], self.menu))
        self.assertTrue(_generator_contract(self.rows[:-1]+[self.rows[0]], self.menu))
        rows = list(self.rows)
        row = list(next(row for row in rows if row[0] == '__mold'))
        rows = [r for r in rows if r[0] != '__mold']
        row[2] = 'Tools &gt; Casting molds'
        self.assertTrue(_generator_contract(rows+[row], self.menu))
        menu = self.menu.replace('[menu __main __preprint __mods __mold]', '[menu removed]', 1)
        self.assertTrue(_generator_contract(self.rows, menu))
        menu = self.menu.replace('[menu __main __preprint __mods __mold]\ntype: list\nname: Casting molds',
                                 '[menu __main __preprint __mods __mold]\ntype: list\nname: Other', 1)
        self.assertNotEqual(self.menu, menu)
        self.assertTrue(_generator_contract(self.rows, menu))


if __name__ == '__main__':
    unittest.main()
