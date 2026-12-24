"""Offline image-stamp tests against the canonical flat litho generator."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
import r2_postproc as pp

ROOT = Path(__file__).resolve().parents[1]


class AdaptiveStampTests(unittest.TestCase):
    def make_image(self, root):
        path = Path(root) / 'stamp.png'
        img = Image.new('L', (60, 60), 255)
        draw = ImageDraw.Draw(img)
        draw.rectangle((5, 8, 35, 51), fill=0)
        draw.rectangle((13, 20, 24, 37), fill=255)
        img.save(path)
        return path

    def test_real_stamp_binary_relief_contours_hole_and_mirror(self):
        with tempfile.TemporaryDirectory() as d:
            src = self.make_image(d)
            snapshots = []
            original = pp._cell_contours
            def capture(mask, *args):
                loops = original(mask, *args)
                snapshots.append((mask, loops))
                return loops
            with patch.object(pp, '_cell_contours', side_effect=capture):
                out, info = pp.make_lithophane(str(src), orient='FLAT', stamp=1,
                    stamp_algorithm='ADAPTIVE', height_mm=30, levels=3,
                    mirror_x=1, frame=False, out_dir=d)
            self.assertTrue(Path(out).is_file())
            self.assertEqual(info['kind'], 'stamp-flat')
            self.assertEqual(info['stamp_algorithm'], 'ADAPTIVE')
            self.assertEqual(info['contour'], 3)
            self.assertEqual(info['mirror_x'], 1)
            self.assertEqual(len(snapshots), 2)
            self.assertEqual(snapshots[0][0], snapshots[1][0])
            self.assertEqual(len(snapshots[0][1]), 2)  # outer + hole
            self.assertTrue(any('binary relief' in note for note in info['notes']))
            self.assertFalse(any('step recut' in note for note in info['notes']))
            text = Path(out).read_text()
            self.assertIn('PRINT_START', text)
            self.assertIn('PRINT_END', text)
            self.assertIn('G1 X', text)
            self.assertIn('contours per step (outer+holes)', text)
            # Disabling mirror reverses the same binary mask exactly.
            snapshots.clear()
            with patch.object(pp, '_cell_contours', side_effect=capture):
                _, other = pp.make_lithophane(str(src), orient='FLAT', stamp=1,
                    stamp_algorithm='ADAPTIVE', height_mm=30, levels=3,
                    mirror_x=0, frame=False, out_dir=d)
            unmirrored = snapshots[0][0]
            snapshots.clear()
            with patch.object(pp, '_cell_contours', side_effect=capture):
                pp.make_lithophane(str(src), orient='FLAT', stamp=1,
                    stamp_algorithm='ADAPTIVE', height_mm=30, levels=3,
                    mirror_x=1, frame=False, out_dir=d)
            self.assertEqual(snapshots[0][0], [list(reversed(row)) for row in unmirrored])
            self.assertTrue(any('UNMIRRORED' in n for n in other['notes']))

    def test_real_stamp_recovers_pale_marks_on_shaded_paper(self):
        import r2_imaging
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);img=Image.new('L',(100,60));pixels=img.load()
            for y in range(60):
                for x in range(100):
                    pixels[x,y]=round(240-x*0.45)-(40 if 18<=y<42 and (17<=x<23 or 77<=x<83) else 0)
            src=root/'pale.png';img.save(src);results=[];real=r2_imaging.adaptive_ink_mask
            def capture(grid):
                result=real(grid);results.append(result);return result
            with patch.object(r2_imaging,'adaptive_ink_mask',side_effect=capture):
                output,info=pp.make_lithophane(str(src),orient='FLAT',stamp=1,
                    stamp_algorithm='ADAPTIVE',height_mm=30,frame=False,out_dir=d)
            self.assertTrue(Path(output).is_file());self.assertEqual(1,len(results))
            mask=results[0];rows=len(mask);cols=len(mask[0]);mid=rows//2
            self.assertTrue(mask[mid][round(cols*0.2)])
            self.assertTrue(mask[mid][round(cols*0.8)])
            self.assertFalse(mask[mid][round(cols*0.5)])
            self.assertFalse(any('entire image becomes raised' in n for n in info['notes']))

    def test_nonstamp_litho_does_not_change_when_stamp_setting_selected(self):
        with tempfile.TemporaryDirectory() as d:
            src = self.make_image(d)
            a, b = Path(d)/'a', Path(d)/'b'
            a.mkdir(); b.mkdir()
            kwargs = dict(orient='FLAT', stamp=0, height_mm=30, levels=3, frame=False)
            one, _ = pp.make_lithophane(str(src), out_dir=str(a), **kwargs)
            two, _ = pp.make_lithophane(str(src), out_dir=str(b), stamp_algorithm='ADAPTIVE', **kwargs)
            self.assertEqual(Path(one).read_bytes(), Path(two).read_bytes())

    def test_empty_motif_warns_without_refusing_output(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'white.png'
            Image.new('L', (32, 32), 255).save(path)
            out, info = pp.make_lithophane(str(path), orient='FLAT', stamp=1,
                stamp_algorithm='ADAPTIVE', height_mm=30, out_dir=d)
            self.assertTrue(Path(out).is_file())
            self.assertTrue(any('no raised motif' in n for n in info['notes']))

    def test_explicit_contour_modes_are_not_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            path = self.make_image(d)
            for mode in (1, 2, 3):
                _, info = pp.make_lithophane(str(path), orient='FLAT', stamp=1,
                    stamp_algorithm='ADAPTIVE', height_mm=30, contour=mode, out_dir=d)
                self.assertEqual(info['contour'], mode)

    def test_watcher_menu_and_preset_wiring(self):
        src = (ROOT / 'tools/r2_postproc.py').read_text()
        self.assertIn("stamp_algorithm=str(rv.get('stamp_algorithm', 'LINEAR')", src)
        self.assertIn('SAVE_VARIABLE VARIABLE=stamp_algorithm', (ROOT / 'menus/lcd_menues.cfg').read_text())
        self.assertIn("'litho': ['litho_mapping', 'stamp_algorithm'", (ROOT / 'macros/17_generator.cfg').read_text())


if __name__ == '__main__':
    unittest.main()
