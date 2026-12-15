import tempfile,unittest
from pathlib import Path
from r2_extra_generators import run_export

class BlocksModel(unittest.TestCase):
    def test_model_output_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'source.gcode'
            source.write_text(';TYPE:WALL-OUTER\nG21\nG90\nM83\nG92 X0 Y0 Z0 E0\nG1 X0 Y0 Z0.2 F1200\nG1 X6 Y0 E0.5\n')
            files,_=run_export('blocks',{'blocks_src':source.name,'blocks_output':'MODEL'},d,.4,(0,0,220,220))
            self.assertEqual(['.stl','.json'],[Path(p).suffix for p in files])
            self.assertTrue(all(Path(p).is_file() for p in files))
