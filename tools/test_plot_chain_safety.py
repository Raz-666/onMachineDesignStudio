"""Pen-chain mode and coordinate validation against the emitted start values."""
import tempfile, unittest
from pathlib import Path
from r2_plot_chain import freeze_plot
import r2_postproc as pp

class PlotSafety(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.src=self.root/'in.gcode';self.out=self.root/'out.gcode'
    def run_case(self,body,params=None):
        self.src.write_text(body);freeze_plot(self.src,self.out,params or {},(0,0,220,220))
        return self.out.read_text()
    def test_compact_lowercase_and_bed(self):
        result=self.run_case('_PLOT_START EXTRUDE=0 ; keep\ng90\ng1x10y20f900\n_PLOT_END\n',{'x':1})
        self.assertIn('X=1',result);self.assertIn('; keep',result)
        for cmd in ('G1X220Y2','g01x220y2','G0 X220.0 Y1'):
            with self.subTest(cmd=cmd),self.assertRaisesRegex(ValueError,'bed'):
                self.run_case('_PLOT_START EXTRUDE=0\n'+cmd+'\n',{'x':.01})
    def test_extrusion_relative_unknown_or_bad_numbers_rejected(self):
        for cmd in ('g1x2e0.1','G1 E1','G91X1','g92 x1','G2X3Y2','G20','G28',
                    'SET_GCODE_OFFSET X=3','G1 XNaN','G1 X2 X3','G1 X2Q8'):
            with self.subTest(cmd=cmd),self.assertRaises(ValueError):
                self.run_case('_PLOT_START EXTRUDE=0\n'+cmd+'\n')
    def test_start_params_exact_and_unique(self):
        for start in ('_PLOT_START EXTRUDE=0 EXTRUDE=1','_PLOT_START EXTRUDE=01',
                      '_PLOT_START EXTRUDE=0 X=0 X=1','_PLOT_START EXTRUDE=1'):
            with self.subTest(start=start),self.assertRaises(ValueError):self.run_case(start+'\n')
        with self.assertRaises(ValueError):self.run_case('G1 X1\n_PLOT_START EXTRUDE=0\n')
    def test_real_svg_and_text_plot(self):
        svg=self.root/'sample.svg';svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><path d="M5 5 L30 30" stroke="black"/></svg>')
        pp.plot_convert(str(svg),out=str(self.src))
        freeze_plot(self.src,self.out,{'x':1,'y':1},(0,0,250,250))
        self.assertIn('_PLOT_END',self.out.read_text())
        from r2_path_preview import plot_pen_height,pen_segments
        z=plot_pen_height(self.out);self.assertIsNotNone(z)
        self.assertTrue(pen_segments(self.out,z)[0])
        txt=self.root/'input.txt';txt.write_text('Hello')
        pp.text_convert(str(txt),out=str(self.src))
        freeze_plot(self.src,self.out,{},(0,0,250,250));self.assertIn('_PLOT_END',self.out.read_text())
