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

if __name__ == '__main__':
    unittest.main()
