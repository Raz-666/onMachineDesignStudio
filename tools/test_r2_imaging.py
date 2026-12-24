"""Regression coverage for recovered tone-speckle filtering."""
import unittest
import r2_imaging as imaging


class ToneCleanupTests(unittest.TestCase):
    def test_speckles_are_removed_without_raising_tones(self):
        source = [[0] * 8 for _ in range(8)]
        for row in range(1, 5):
            for col in range(1, 5):
                source[row][col] = 1
        source[2][2] = 2
        source[6][6] = 1
        result = imaging.clean_tone_speckles(source, 3, 2)
        self.assertEqual(result[6][6], 0)
        self.assertEqual(result[2][2], 1)
        self.assertEqual(source[6][6], 1)
        self.assertTrue(all(result[r][c] <= source[r][c]
                            for r in range(8) for c in range(8)))

    def test_empty_grid_and_bad_shape(self):
        self.assertEqual(imaging.clean_tone_speckles([], 3, 2), [])
        with self.assertRaises(ValueError):
            imaging.clean_tone_speckles([[0], [0, 1]], 2, 2)

class AdaptiveInkTests(unittest.TestCase):
    def test_light_marks_on_uneven_background_and_flat_fields(self):
        source=[[0.08 + 0.002*c for c in range(100)] for _ in range(60)]
        for r in range(18, 42):
            for c in list(range(17, 23)) + list(range(77, 83)):
                source[r][c] += 0.16
        old,_=imaging.quantize(source,2,'ADAPTIVE')
        self.assertEqual((0,0),(old[30][20],old[30][80]))
        mask=imaging.adaptive_ink_mask(source)
        self.assertTrue(mask[30][20]);self.assertTrue(mask[30][80])
        self.assertFalse(mask[30][5]);self.assertFalse(mask[30][50]);self.assertFalse(mask[30][95])
        for v,expected in ((0.0,False),(0.25,False),(1.0,True)):
            result=imaging.adaptive_ink_mask([[v]*40 for _ in range(40)])
            self.assertEqual({expected},{cell for row in result for cell in row})

    def test_solid_dark_ring_and_white_hole_are_retained(self):
        source=[[0.0]*100 for _ in range(100)]
        for r in range(10,90):
            for c in range(10,90):source[r][c]=1.0
        for r in range(40,60):
            for c in range(40,60):source[r][c]=0.0
        mask=imaging.adaptive_ink_mask(source)
        self.assertTrue(mask[20][20]);self.assertTrue(mask[35][50])
        self.assertFalse(mask[50][50]);self.assertFalse(mask[5][5])

    def test_invalid_grid_is_not_silently_accepted(self):
        for bad in ([[0.0],[0.0,1.0]], [[float('nan')]], [[1.1]], [[]]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                imaging.adaptive_ink_mask(bad)
        self.assertEqual([],imaging.adaptive_ink_mask([]))


class AdaptiveToneTests(unittest.TestCase):
    def test_flat_fields_preserve_absolute_tone_and_polarity(self):
        for value, expected in ((0.0, 0), (0.5, 1), (1.0, 2)):
            with self.subTest(value=value):
                levels, report = imaging.quantize([[value] * 12 for _ in range(12)], 3, 'ADAPTIVE')
                self.assertEqual(set(v for row in levels for v in row), {expected})
                self.assertEqual(report['method'], 'ADAPTIVE')

    def test_wide_flat_bands_remain_distinct(self):
        source = [[0.05] * 12 + [0.5] * 12 + [0.95] * 12 for _ in range(15)]
        levels, _ = imaging.quantize(source, 3, 'ADAPTIVE')
        self.assertEqual([levels[7][c] for c in (5, 17, 29)], [0, 1, 2])
        self.assertEqual(set(v for row in levels for v in row), {0, 1, 2})

    def test_adaptive_reduces_uneven_background_difference(self):
        source = [[0.2] * 21 + [0.8] * 21 for _ in range(20)]
        source[10][10], source[10][31] = 0.35, 0.65
        linear, _ = imaging.quantize(source, 5, 'LINEAR')
        adaptive, _ = imaging.quantize(source, 5, 'ADAPTIVE')
        self.assertEqual((linear[10][10], linear[10][31]), (1, 3))
        self.assertEqual((adaptive[10][10], adaptive[10][31]), (2, 2))

    def test_stencil_adaptive_retains_three_broad_bands(self):
        from pathlib import Path
        import tempfile
        from PIL import Image
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'bands.png'
            im = Image.new('L', (60, 30))
            im.putdata([value for _ in range(30) for value in ([20] * 20 + [128] * 20 + [235] * 20)])
            im.save(p)
            _, info = pp.make_stencil(str(p), steps=3, size_mm=40, algorithm='ADAPTIVE', out_dir=d)
            self.assertEqual(len(info['files']), 3, info)
            self.assertTrue(all((Path(d) / f).is_file() for f in info['files']))

    def test_colorpic_adaptive_reaches_generator_with_distinct_tones(self):
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from PIL import Image
        import r2_postproc as pp
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'bands.png'
            im = Image.new('L', (60, 30))
            im.putdata([value for _ in range(30) for value in ([20] * 20 + [128] * 20 + [235] * 20)])
            im.save(p)
            observed = []
            real = imaging.quantize
            def capture(*args, **kwargs):
                result = real(*args, **kwargs)
                observed.extend(v for row in result[0] for v in row)
                return result
            with patch.object(imaging, 'quantize', side_effect=capture):
                path, info = pp.make_colorpic(str(p), width_mm=35, bands=3,
                                              algorithm='ADAPTIVE', swap=False,
                                              ironing=False, out_dir=d)
            self.assertEqual(set(observed), {0, 1, 2})
            self.assertTrue(Path(path).is_file())
            self.assertEqual(info['bands'], 3)
            self.assertIn('tone algorithm: ADAPTIVE', info['notes'])



if __name__ == '__main__':
    unittest.main()
