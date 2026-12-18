import unittest
from r2_coin_rewrite import rewrite_box_block
from r2_coin_path import reconstruct_deposition


class CoinRewrite(unittest.TestCase):
    def rewrite(self, text, **kwargs):
        return rewrite_box_block(text.splitlines(keepends=True), (3, -1, 0), (7, 1, 2),
                                 roles={'INFILL-SOLID'}, **kwargs)

    def test_split_and_preserve_modes_feed_and_comments(self):
        source = 'G90\nM83\nG1 X0 Y0 Z1 F600\n;TYPE:Solid infill\nG1 X10 E1 F1200 ;cut\nG1 X11 E0.1\n'
        lines, count = self.rewrite(source)
        self.assertEqual(count, 1)
        result = ''.join(lines)
        self.assertIn('F1200.000000000 ;cut', result)
        self.assertTrue(result.endswith('G1 X11 E0.1\n'))
        segments = reconstruct_deposition(lines, initial_retract=0)
        for actual, expected in zip([(s['start'][0], s['end'][0]) for s in segments],
                                    [(0., 3.), (7., 10.), (10., 11.)]):
            self.assertAlmostEqual(actual[0], expected[0], places=7)
            self.assertAlmostEqual(actual[1], expected[1], places=7)
        self.assertAlmostEqual(sum(s['e'] for s in segments), .7)
        self.assertTrue(all(s['feed'] == 1200 for s in segments))

    def test_protected_roles_not_modified(self):
        source = 'G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Outer wall\nG1 X10 E1\n'
        lines, count = self.rewrite(source)
        self.assertEqual(count, 0)
        self.assertEqual(''.join(lines), source)
        with self.assertRaises(ValueError):
            rewrite_box_block(source.splitlines(), (3,-1,0), (7,1,2), roles={'WALL-OUTER'})

    def test_reject_absolute_e_and_retract_debt(self):
        for mode, before, move in [('M82', 'G92 E0\n', 'G1 X10 E1'),
                                    ('M83', 'G1 E-0.5\n', 'G1 X10 E1')]:
            source = 'G90\n%s\nG1 X0 Y0 Z1\n;TYPE:Solid infill\n%s%s\n' % (mode,before,move)
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.rewrite(source)

    def test_invalid_clearance_rejected_even_with_empty_block(self):
        for bad in (-1e-9, float('nan'), True, 'bad'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rewrite_box_block([], (3,-1,0), (7,1,2), roles={'INFILL-SOLID'}, clearance=bad)

    def test_unknown_command_never_partially_returns(self):
        with self.assertRaises(ValueError):
            self.rewrite('G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\nG1 X10 E1\nM221 S90\n')

    def test_random_cuts_round_trip_and_keepout(self):
        import random
        rng = random.Random(5517)
        for _ in range(250):
            x0 = rng.uniform(-10, 2)
            x1 = rng.uniform(8, 20)
            e = rng.uniform(.01, 2)
            source = ('G90\nM83\nG1 X%.6f Y0 Z1 F900\n;TYPE:Solid infill\n'
                      'G1 X%.6f E%.8f\n' % (x0, x1, e))
            out, count = self.rewrite(source)
            self.assertEqual(count, 1)
            seg = reconstruct_deposition(out, initial_retract=0)
            self.assertEqual(2, len(seg))
            self.assertLessEqual(seg[0]['end'][0], 3.)
            self.assertGreaterEqual(seg[1]['start'][0], 7.)
            span = round(x1, 6) - round(x0, 6)
            expected = round(e, 8) * (span - (4. + 4e-9)) / span
            self.assertAlmostEqual(sum(s['e'] for s in seg), expected, places=8)

    def test_duplicate_words_and_ambiguous_syntax_rejected(self):
        for move in ('G1 X10 X11 E1', 'G1 X10 E1 *42'):
            with self.subTest(move=move), self.assertRaises(ValueError):
                self.rewrite('G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\n' + move + '\n')

    def test_unterminated_input_keeps_command_boundaries(self):
        source = 'G90\nM83\nG1 X0 Y0 Z1\n;TYPE:Solid infill\nG1 X10 E1'
        result, count = self.rewrite(source)
        self.assertEqual(count, 1)
        self.assertFalse(''.join(result).endswith('\n'))
        self.assertEqual(2, len(reconstruct_deposition(''.join(result).splitlines(), initial_retract=0)))

if __name__ == '__main__': unittest.main()
