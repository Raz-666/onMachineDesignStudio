"""Seam masks follow loop phase and the LCD catalogue labels remain aligned."""
import ast
import re
import unittest
from pathlib import Path
import r2_texture as tex

class SeamCatalogue(unittest.TestCase):
    def test_seam_functions_have_localized_angular_band(self):
        patterns=tex._build_patterns(12,6,91,None)
        for name in ('SEAM_BARK','SEAM_RIDGE','SEAM_NIET','SEAM_SUTURE','SEAM_ZIP'):
            with self.subTest(name=name):
                fn=patterns[name]
                self.assertTrue(any(abs(fn(s,t))>1e-5 for s in (0,.005,.02,.99) for t in (.03,.11,.27)))
                for t in (0,.11,.23,.51,.99):
                    self.assertAlmostEqual(0,fn(.25,t),places=8)
                    self.assertAlmostEqual(fn(0,t),fn(1,t),places=8)

    def test_real_wall_emission_applies_seam_pattern(self):
        import tempfile
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='SQUARE',size_x=40,size_y=40,height=3,walls=1,base=3,out_dir=d)
            output,info=tex.apply_texture(src,out_dir=d,mode='BUMPS',bump_pattern='SEAM_RIDGE',bump_amp=.4,bump_scale=10)
            self.assertGreater(info['shifted'],0)
            self.assertTrue(Path(output).is_file())

    def test_lcd_descriptions_match_names_in_order(self):
        text=(Path(__file__).resolve().parents[1]/'macros/17_generator.cfg').read_text()
        def values(key):
            return ast.literal_eval(re.search(r'^variable_'+key+r':\s*(\[.*?\])',text,re.M|re.S).group(1))
        names,desc=values('tx_names'),values('tx_descs')
        self.assertEqual(len(names),len(desc))
        for name,line in zip(names,desc):
            self.assertTrue(line.startswith('Pattern '+name+':'),(name,line))
