#!/usr/bin/env python3
"""Feature/Range modal parsing oracles against the pinned Klipper reference.

The expectations below mirror klippy/gcode.py + klippy/gcode_move.py of the
pinned Klipper commit 9ef7a5b (analyse/klipper-referenz/QUELLE.md):
- E is absolute only while BOTH G90 and M82 are active.
- G92 sets per-axis origins; a line with no X/Y/Z/E word at all zeroes all
  four reported axes.
- 'G01' is an unknown command and moves nothing; 'G1X10E5' and numbered
  'N12 G1 X10 E5' lines execute exactly like the spaced form.
- A present garbage word value rejects the move/G92 wholesale.
These are OFFLINE parsing oracles - no hardware, no print approval.
"""
import math
import sys
import unittest
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r2_postproc as pp


def state():
    return pp._FeatureExtrusionState()


class CommandParsing(unittest.TestCase):
    def test_command_and_words_match_firmware_split(self):
        cases = {
            'G1 X10 Y10 E5': ('G1', {'X': '10', 'Y': '10', 'E': '5'}),
            'G1X10Y10E5': ('G1', {'X': '10', 'Y': '10', 'E': '5'}),
            'N12 G1 X10 E5': ('G1', {'X': '10', 'E': '5'}),
            'N12G1X10E5': ('G1', {'X': '10', 'E': '5'}),
            'g92e0': ('G92', {'E': '0'}),
            'G01 X10 E5': ('G01', {'X': '10', 'E': '5'}),
            'G1 X10 E-': ('G1', {'X': '10', 'E': '-'}),
            'G2 I5 J0 E1': ('G2', {'I': '5', 'J': '0', 'E': '1'}),
            'M82': ('M82', {}),
            'G92 A5': ('G92', {'A': '5'}),
        }
        for line, (cmd, words) in cases.items():
            with self.subTest(line=line):
                got_cmd, got_words = pp._klipper_command_words(line)
                self.assertEqual(cmd, got_cmd)
                self.assertEqual(words, got_words)

    def test_stateless_xy_fallback_rejects_leading_zero_aliases(self):
        yes = ['G1 X10 E1', 'G1 Y10 E1', 'G1X10E1', 'G2 I5 J0 E1', 'G2I5J0E1',
               'N3 G1 X1 E1']
        no = ['G1 E1', 'G1 Z0.2 E1', 'G01 X10 E1', 'G2 E1', 'G10 X10 E1',
              'M204 S1500', 'G28']
        for line in yes:
            with self.subTest(line=line):
                self.assertTrue(pp._feature_has_xy_motion_command(line))
        for line in no:
            with self.subTest(line=line):
                self.assertFalse(pp._feature_has_xy_motion_command(line))


class ModalSemantics(unittest.TestCase):
    def test_e_absolute_only_under_g90_and_m82(self):
        s = state()
        self.assertEqual(4.0, s.feed('G1 X0 E4'))          # G90+M82 default
        self.assertEqual(2.0, s.feed('G1 E6'))             # abs 6-4
        s.feed('G91')                                      # G91 forces E rel.
        self.assertEqual(3.0, s.feed('G1 X5 E3'))
        s.feed('G90')
        self.assertEqual(-2.0, s.feed('G1 X6 E7'))         # abs 7-9 = retract
        s.feed('M83')
        self.assertEqual(5.0, s.feed('G1 X7 E5'))          # M83 relative
        s.feed('M82')
        self.assertEqual(-3.0, s.feed('G1 X9 E9'))         # abs 9-12
        s.feed('G91')
        s.feed('M82')                                      # G91 still relative
        self.assertEqual(1.0, s.feed('G1 X10 E1'))

    def test_g92_family_matches_firmware_origins(self):
        s = state()
        s.feed('G1 X0 E4')
        self.assertIsNone(s.feed('G92 E50'))               # E origin only
        self.assertEqual(10.0, s.feed('G1 E60'))
        self.assertIsNone(s.feed('G92 X5 Y3'))             # E untouched
        self.assertEqual(5.0, s.feed('G1 X8 E65'))
        self.assertIsNone(s.feed('G92 A5'))                # no XYZE word = all 0
        self.assertEqual(0.0, s.e)
        self.assertEqual(0.0, s.x)
        self.assertEqual(2.0, s.feed('G1 X1 Y1 E2'))
        self.assertIsNone(s.feed('G92 X5 E-'))             # garbage rejects all
        self.assertEqual(2.0, s.e)                         # even E unchanged
        self.assertEqual(1.0, s.x)                         # X reset did not apply
        self.assertIsNone(s.feed('G92E7'))                 # compact form resets E
        self.assertEqual(7.0, s.e)
        self.assertIsNone(s.feed('G92'))                   # bare zeroes all axes
        self.assertEqual((0.0, 0.0, 0.0), (s.e, s.x, s.y))

    def test_compact_numbered_and_rejected_lines(self):
        s = state()
        self.assertEqual(5.0, s.feed('G1X10Y10E5'))
        self.assertEqual(5.0, s.feed('N12 G1 X11 Y10 E10'))
        self.assertIsNone(s.feed('G01 X20 Y10 E99'))       # unknown command
        self.assertEqual(10.0, s.e)                        # nothing moved
        self.assertIsNone(s.feed('G1 X20 Y10 E-'))         # rejected wholesale
        self.assertEqual(10.0, s.e)
        self.assertEqual(1.0, s.feed('G2I5J0E11'))         # arc delta
        self.assertIsNone(s.feed('G1 E'))                  # empty value rejects
        self.assertEqual(11.0, s.e)

    def test_arc_geometry_full_circle_and_sweep(self):
        s = state()
        s.feed('G1 X10 Y0')
        s.feed('M83')
        s.feed('G2 I-10 J0 E1')                            # full circle r=10
        self.assertAlmostEqual(2 * math.pi * 10, s.last_length, places=6)
        self.assertTrue(s.xy_moved)
        s.feed('G1 X10 Y0')
        s.feed('G3 X0 Y10 I-10 J0 E1')                     # quarter arc
        self.assertAlmostEqual(math.pi / 2 * 10, s.last_length, places=6)
        s.feed('G2 X10 Y0 I0 J-10 E1')                     # quarter arc back
        self.assertAlmostEqual(math.pi / 2 * 10, s.last_length, places=6)
        s.feed('G2 X-10 Y0 I-10 J0 E1')                    # half circle
        self.assertAlmostEqual(math.pi * 10, s.last_length, places=6)

    def test_xy_motion_needs_proven_displacement_once_known(self):
        s = state()
        s.feed('G1 X10 Y10 E1')                            # position unknown
        self.assertTrue(s.xy_moved)                        # word fallback
        self.assertEqual((10.0, 10.0), (s.x, s.y))
        s.feed('G1 X10 Y10 E1')                            # zero displacement
        self.assertFalse(s.xy_moved)                       # not feature ink
        s.feed('G2 I5 J0 E1')                              # full circle
        self.assertTrue(s.xy_moved)
        s.feed('G1 E1')                                    # filament only
        self.assertFalse(s.xy_moved)
        s.feed('G1 X11 Y10 E1')
        self.assertTrue(s.xy_moved)


class NormalizationTrigger(unittest.TestCase):
    def _needs(self, lines):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, 'src.gcode')
            src.write_text('\n'.join(lines) + '\n')
            return pp._range_needs_modal_normalization(str(src))

    def test_clean_spaced_files_stay_on_the_direct_path(self):
        self.assertFalse(self._needs(
            ['G90', 'M82', 'G92 E0', 'G1 X10 Y10 E5', 'G1 X20 Y10 E8']))
        self.assertFalse(self._needs(
            ['G90', 'M83', 'G1 X10 Y10 E5', 'G92 E0', 'G1 X20 Y10 E3']))

    def test_noncanonical_forms_are_normalized(self):
        cases = [
            ['G90', 'M82', 'G1X10Y10E5'],                  # compact words
            ['G90', 'M82', 'G92E0'],                       # compact G92
            ['G90', 'M82', 'G1 X 10 Y 10 E 5'],            # word-internal space
            ['G90', 'M82', 'G1 X10e5 Y10'],                # digit-letter junction
            ['G90', 'M82', 'G1\tX10\tY10\tE5'],            # tabs
            ['N12G1 X10 Y10 E5', 'G90'],                   # numbered compact
        ]
        for lines in cases:
            with self.subTest(lines=lines):
                self.assertTrue(self._needs(lines))

    def test_modal_rules_still_trigger(self):
        self.assertTrue(self._needs(['G91', 'G1 X10 Y10 E5']))
        self.assertTrue(self._needs(['M82', 'M83', 'G1 X1 E1']))
        self.assertTrue(self._needs(['G92 X5', 'G1 X6 E1']))
        self.assertTrue(self._needs(['G92 A5']))


class NormalizerOutput(unittest.TestCase):
    def test_canonical_rewrite_preserves_physical_moves(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, 'src.gcode')
            src.write_text('\n'.join([
                'G90', 'M82', 'G92 E0',
                'G1X10Y10E5',
                'G1 X 20 Y 10 E 8',
                'G1\tX30\tY10\tE12',
                'G92E50',
                'G1X30Y20E52',
                'G1 X30 Y20 E-',
            ]) + '\n')
            out = Path(d, 'out.gcode')
            pp._range_write_modal_normalized(str(src), str(out))
            lines = out.read_text().splitlines()
            self.assertEqual(['G90', 'M83'], lines[:2])
            self.assertIn('G1 X10 Y10 E5', lines)
            self.assertIn('G1 X20 Y10 E3', lines)          # absolute delta 8-5
            self.assertIn('G1 X30 Y10 E4', lines)          # delta 12-8
            self.assertIn('; Range coordinate origin: G92E50', lines)
            self.assertIn('G1 X30 Y20 E2', lines)          # delta 52-50
            self.assertIn('G1 X30 Y20 E-', lines)          # rejected line verbatim
            for line in lines:
                if line.startswith('G1 '):
                    self.assertNotIn('\t', line)

    def test_g92_words_rebase_xyz_origin(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, 'src.gcode')
            src.write_text('G90\nG92 X5 Y3\nG1 X15 Y13 E2\n')
            out = Path(d, 'out.gcode')
            pp._range_write_modal_normalized(str(src), str(out))
            # X15/Y13 with origins at 5/3 sit at physical 10/10; the output
            # frame has no G92 and prints the physical coordinates.
            self.assertIn('G1 X10 Y10 E2', out.read_text().splitlines())


class RangeEndToEnd(unittest.TestCase):
    def _source(self, lines):
        return ['; R2-POSTPROC v5', '_FILE_INFO MATERIAL=PLA TOTAL_LAYERS=2',
                'PRINT_START', 'G90', 'M82', 'G92 E0',
                'G1 X0 Y0 Z0.2 F6000', 'LAYER_MARK',
                ';TYPE:Outer wall', 'APPLY_TYPE TYPE=WALL-OUTER'] + lines

    def test_compact_source_keeps_extrusion_deltas(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d, 'compact.gcode')
            src.write_text('\n'.join(self._source([
                'G1X10Y0E1 F1800',
                'G1 X10 Y10 E2 F1800',
                'LAYER_MARK',
                'G92E50',
                'G1X10Y0E51 F1800',
                'PRINT_END'])) + '\n')
            out, _ = pp.make_range(str(src), 1, 2, out_dir=d)
            text = Path(out).read_text()
            header = next(l for l in text.splitlines() if l.startswith('_FILE_INFO'))
            self.assertIn('WALL-OUTER', header)
            e_words = [l for l in text.splitlines()
                       if l.startswith('G1 X') and ' E' in l]
            self.assertIn('G1 X10 Y0 E1 F1800', e_words)
            self.assertIn('G1 X10 Y10 E1 F1800', e_words)   # delta 2-1
            self.assertIn('G1 X10 Y0 E1 F1800', e_words)    # delta 51-50

    def test_zero_displacement_prime_is_not_feature_ink(self):
        with tempfile.TemporaryDirectory() as d:
            prime_only = Path(d, 'prime.gcode')
            prime_only.write_text('\n'.join(self._source([
                'G1 X10 Y10 F1800',
                'G1 X10 Y10 E1 F1800',                     # zero XY displacement
                'PRINT_END'])) + '\n')
            with self.assertRaises(ValueError):
                pp.make_range(str(prime_only), 1, 1, out_dir=d)
            mixed = Path(d, 'mixed.gcode')
            mixed.write_text('\n'.join(self._source([
                'G1 X10 Y10 F1800',
                'G1 X10 Y10 E1 F1800',
                'G1 X20 Y10 E2 F1800',                     # real path
                'PRINT_END'])) + '\n')
            out, _ = pp.make_range(str(mixed), 1, 1, out_dir=d)
            header = next(l for l in Path(out).read_text().splitlines()
                          if l.startswith('_FILE_INFO'))
            self.assertIn('WALL-OUTER', header)


class HeaderReconcile(unittest.TestCase):
    def test_arc_length_weighting_beats_chord_weighting(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, 'gen.gcode')
            # quarter arc r=10 (arc 15.71 vs chord 14.14) at 30 mm/s plus a
            # 15 mm line at 60 mm/s: true arc weighting keeps 30 as the
            # dominant WALL-OUTER speed, chord weighting would pick 60.
            path.write_text('\n'.join([
                '_FILE_INFO TYPES=WALL-OUTER',
                'G90', 'M82', 'G92 E0',
                'G1 X10 Y0 F6000',
                'M204 S1500',
                'APPLY_TYPE TYPE=WALL-OUTER',
                'G3 X0 Y10 I-10 J0 E2 F1800',
                'G1 X0 Y25 E3.5 F3600',
            ]) + '\n')
            pp._reconcile_generated_feature_header(str(path))
            header = path.read_text().splitlines()[0]
            self.assertIn('FS_WALL_OUTER=30', header)
            self.assertNotIn('FS_WALL_OUTER=60', header)
            self.assertIn('FA_WALL_OUTER=1500', header)


if __name__ == '__main__':
    unittest.main()
