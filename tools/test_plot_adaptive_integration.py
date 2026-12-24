"""Offline raster contour integration: real converter, no printer."""
from pathlib import Path
import math
import re
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
import r2_postproc as pp

ROOT = Path(__file__).resolve().parents[1]


class AdaptivePlotTests(unittest.TestCase):
    def test_real_converter_preserves_outer_and_hole_and_closes_loops(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            image = root / 'ring.png'
            im = Image.new('L', (64, 64), 255)
            draw = ImageDraw.Draw(im)
            draw.rectangle((8, 8, 55, 55), fill=0)
            draw.rectangle((22, 22, 41, 41), fill=255)
            im.save(image)
            variables = root / 'variables.cfg'
            variables.write_text('[variables]\nplot_algorithm = "ADAPTIVE_CONTOUR"\nplot_size = 60\nplot_extrude = 1\nplot_mode = 0\n')
            output = root / 'out.gcode'
            strokes = []
            actual = pp._emit_plot
            def capture(lines, polys, *args, **kwargs):
                strokes.extend(polys)
                return actual(lines, polys, *args, **kwargs)
            with patch.object(pp, '_emit_plot', side_effect=capture):
                pens, _ = pp.plot_convert(str(image), str(variables), str(output))
            self.assertEqual(pens, 1)
            self.assertEqual(len(strokes), 2)
            for path in strokes:
                self.assertEqual(path[0], path[-1])
                self.assertGreaterEqual(len(path), 5)
                self.assertTrue(all(5 <= x <= 239 and 5 <= y <= 233 for x, y in path))
            text = output.read_text()
            self.assertIn('adaptive contour: monochrome', text)
            self.assertIn('_PLOT_START EXTRUDE=1', text)
            self.assertIn('M83', text)
            self.assertIn(' E', text)
            # The emitter receives already transformed XY paths. Filament
            # must follow their actual length, including contour closure.
            expected = sum(math.hypot(b[0]-a[0], b[1]-a[1])
                           for path in strokes for a, b in zip(path, path[1:]))
            expected *= 0.2 * 0.65 / pp.FIL_AREA
            actual_e = sum(float(m.group(1)) for line in text.splitlines()
                           if line.startswith('G1 X') and
                           (m := re.search(r' E([0-9.]+)', line)))
            self.assertAlmostEqual(actual_e, expected, delta=0.002)

    def test_real_plot_finds_pale_ink_in_shaded_background(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);img=Image.new('L',(100,60))
            pixels=img.load()
            for y in range(60):
                for x in range(100):
                    pixels[x,y]=round(240-x*0.45)-(40 if 18<=y<42 and (17<=x<23 or 77<=x<83) else 0)
            src=root/'pale.png';img.save(src)
            cfg=root/'vars.cfg';cfg.write_text('[variables]\nplot_algorithm = "ADAPTIVE_CONTOUR"\n')
            out=root/'pale.gcode';strokes=[];real=pp._emit_plot
            def capture(lines,polys,*args,**kwargs):
                strokes.extend(polys);return real(lines,polys,*args,**kwargs)
            with patch.object(pp,'_emit_plot',side_effect=capture):
                pens,_=pp.plot_convert(str(src),var_path=str(cfg),out=str(out))
            self.assertEqual(1,pens);self.assertEqual(2,len(strokes))
            self.assertTrue(all(p[0]==p[-1] for p in strokes))
            self.assertIn('_PLOT_END',out.read_text())

    def test_default_raster_uses_existing_hatch_and_vector_is_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            image = root / 'black.png'
            im = Image.new('L', (24, 24), 255)
            ImageDraw.Draw(im).rectangle((5, 5, 18, 18), fill=0)
            im.save(image)
            default_out = root / 'default.gcode'
            pp.plot_convert(str(image), out=str(default_out))
            self.assertNotIn('adaptive contour:', default_out.read_text())
            svg = root / 'image.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><path d="M10 10 L90 10 L90 90 Z" stroke="black" fill="none"/></svg>')
            cfg = root / 'v.cfg'
            cfg.write_text('[variables]\nplot_algorithm = "ADAPTIVE_CONTOUR"\n')
            out1, out2 = root / 'a.gcode', root / 'b.gcode'
            pp.plot_convert(str(svg), out=str(out1))
            pp.plot_convert(str(svg), var_path=str(cfg), out=str(out2))
            self.assertEqual(out1.read_bytes(), out2.read_bytes())

    def test_pdf_expansion_and_source_sizes_are_bounded(self):
        import zlib
        compressed=zlib.compress(b'10 10 m 80 80 l S\n'*100)
        data=b'%PDF-1.4\n1 0 obj\n<<>>\nstream\n'+compressed+b'\nendstream\nendobj'
        with patch.object(pp,'IMAGE_MAX_FILE_BYTES',1024):
            with self.assertRaisesRegex(ValueError,'expanded'):
                pp._pdf_paths(data,40)
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);svg=root/'large.svg';txt=root/'large.txt'
                svg.write_bytes(b'X'*1025);txt.write_bytes(b'X'*1025)
                with self.assertRaisesRegex(ValueError,'exceeds'):
                    pp.plot_convert(str(svg),out=str(root/'bad.gcode'))
                with self.assertRaisesRegex(ValueError,'exceeds'):
                    pp.text_convert(str(txt),out=str(root/'bad.gcode'))
                self.assertFalse((root/'bad.gcode').exists())

    def test_untrusted_svg_color_cannot_inject_plotter_commands(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);svg=root/'sample.svg';out=root/'plot.gcode'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
                           '<path d="M10 10 L90 10 L90 90 Z" stroke="red&amp;quot;" fill="none"/>'
                           '</svg>'.replace('&amp;quot;', '&quot;'))
            pp.plot_convert(str(svg),out=str(out))
            lines=out.read_text().splitlines()
            prompts=[line for line in lines if line.startswith('RESPOND MSG=')]
            self.assertEqual(1,len(prompts))
            self.assertEqual(2,prompts[0].count('"'))
            self.assertIn('_PLOT_END',lines)

    def test_empty_white_does_not_publish_and_ui_preset_wiring(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            image = root / 'white.png'
            Image.new('L', (24, 24), 255).save(image)
            cfg = root / 'v.cfg'
            cfg.write_text('[variables]\nplot_algorithm = "ADAPTIVE_CONTOUR"\n')
            out = root / 'out.gcode'
            with self.assertRaisesRegex(ValueError, 'nothing to plot'):
                pp.plot_convert(str(image), var_path=str(cfg), out=str(out))
            self.assertFalse(out.exists())
        lcd = (ROOT / 'menus/lcd_menues.cfg').read_text()
        self.assertIn('SAVE_VARIABLE VARIABLE=plot_algorithm', lcd)
        self.assertIn("'plot': ['plot_algorithm'", (ROOT / 'macros/17_generator.cfg').read_text())


if __name__ == '__main__':
    unittest.main()
