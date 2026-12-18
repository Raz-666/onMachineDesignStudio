import unittest
from pathlib import Path
from handover_inventory import classify,description,records

class InventoryTest(unittest.TestCase):
    def test_categories_and_safe_descriptions(self):
        self.assertEqual('developer test', classify(Path('tools/test_xyz.py')))
        self.assertEqual('preserved briefing or supplied research source',classify(Path('analyse/uebergabe-quellen/x.txt')))
        self.assertEqual('user-facing PDF',classify(Path('MANUAL.pdf')))
        self.assertIn('Read-only',description(Path(__file__).with_name('handover_inventory.py')))
    def test_tracked_files_have_blob_and_ignored_not_included(self):
        rows={r['path']:r for r in records()}
        self.assertIn('tools/r2_postproc.py',rows)
        self.assertEqual(40,len(rows['tools/r2_postproc.py']['git_blob']))
        self.assertNotIn('.cache/arena-tests',rows)

if __name__=='__main__':unittest.main()
