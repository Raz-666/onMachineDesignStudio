"""The illustrated mold handbook must select actual plate roles after renaming."""
from pathlib import Path
import tempfile
import unittest
from make_molds_pdf import _plate_with_header

class MoldPdfRoles(unittest.TestCase):
    def test_roles_do_not_depend_on_output_name_or_order(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for name, header in [('thing-Mold1.gcode','; R270 MASTER:'),
                                 ('thing-Mold2.gcode','; R270 BOTTOM HALF:'),
                                 ('thing-Mold3.gcode','; R270 TOP HALF:'),
                                 ('thing-Mold4.gcode','; R271 SECTOR PIECE _S1 of the top half:')]:
                (root/name).write_text(header+'\nG1 X1\n')
            info={'files':[p.name for p in reversed(sorted(root.iterdir()))]}
            self.assertEqual('thing-Mold2.gcode',Path(_plate_with_header(d,info,'; R270 BOTTOM HALF:')).name)
            self.assertEqual('thing-Mold3.gcode',Path(_plate_with_header(d,info,'; R270 TOP HALF:')).name)
            self.assertEqual('thing-Mold4.gcode',Path(_plate_with_header(d,info,'; R271 SECTOR PIECE _S1 of the top half:')).name)
            with self.assertRaises(ValueError): _plate_with_header(d,info,'; absent')
            (root/'thing-Mold1.gcode').write_text('; R270 TOP HALF:\n')
            with self.assertRaises(ValueError): _plate_with_header(d,info,'; R270 TOP HALF:')
            with self.assertRaises(ValueError): _plate_with_header(d,{'files':['../outside']},'x')

if __name__ == '__main__': unittest.main()
