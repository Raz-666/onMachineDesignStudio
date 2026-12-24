#!/usr/bin/env python3
"""Small geometric regression for the real Range index and excerpt writer."""
import math
from pathlib import Path
import tempfile
import unittest
import r2_postproc as pp

class SpiralRange(unittest.TestCase):
    def test_processor_detects_short_spiral_after_sparse_comments_and_footer_height(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'short_spiral.gcode'
            lines=['G90','M83',';LAYER_CHANGE','G1 X10 Y10 Z0.2']
            for i in range(1,31):
                angle=2*math.pi*i/10
                lines.append('G1 X%.4f Y%.4f Z%.4f E0.01' %
                             (10+5*math.cos(angle),10+5*math.sin(angle),.2+i*.2/10))
            lines.append('; layer_height = 0.2')
            source.write_text('\n'.join(lines)+'\n')
            summary=pp.process(str(source))
            data=source.read_text()
            self.assertEqual(3,summary['layers'])
            self.assertIn('TOTAL_LAYERS=3',data)
            self.assertEqual(3,sum(line.strip()=='LAYER_MARK' for line in data.splitlines()))
            self.assertEqual(3,pp._range_preview_count(str(source)))

    def test_comment_boundary_is_not_doubled_and_missing_tail_is_added(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'planar.gcode'
            source.write_text('\n'.join(['; layer_height = 0.2','G90','M83',
                ';LAYER_CHANGE','G1 Z0.2','G1 X10 Y10 E1',
                ';LAYER_CHANGE','G1 Z0.4','G1 X20 Y10 E1',
                'G1 Z0.6','G1 X20 Y20 E1'])+'\n')
            result=pp.process(str(source));text=source.read_text()
            self.assertEqual(3,result['layers'])
            self.assertEqual(3,sum(line.strip()=='LAYER_MARK' for line in text.splitlines()))
            self.assertEqual(3,pp._range_preview_count(str(source)))

    def test_real_marker_after_z_travel_does_not_erase_prior_unmarked_layer(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'sparse.gcode'
            source.write_text('; layer_height = 0.2\nG90\nM83\nLAYER_MARK\n'
                              'G1 X1 Y1 Z0.2 E1\nG1 Z0.4\nG1 X2 E1\n'
                              'G1 Z0.6\nLAYER_MARK\nG1 X3 E1\n')
            self.assertEqual(3,pp._range_preview_count(str(source)))

    def test_continuous_spiral_index_and_subrange_share_boundaries(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'spiral.gcode'
            lines=['; layer_height = 0.2','G90','M83','G1 X0 Y0 Z0.2']
            for i in range(1, 161):
                angle=2*math.pi*i/40
                lines.append('G1 X%.4f Y%.4f Z%.4f E0.01' %
                             (10+5*math.cos(angle),10+5*math.sin(angle),.2+i*.2/40))
            original='\n'.join(lines)+'\n'; source.write_text(original)
            self.assertEqual(4,pp._range_preview_count(str(source)))
            output, count=pp.make_range(str(source),2,3,out_dir=d)
            data=Path(output).read_text()
            self.assertEqual(2,count)
            self.assertIn('layers 2..3 of 4',data)
            self.assertEqual(2,sum(line.strip()=='LAYER_MARK' for line in data.splitlines()))
            self.assertIn('Z0.2',data)
            self.assertEqual(original,source.read_text())
            with self.assertRaises(ValueError): pp.make_range(str(source),2,5,out_dir=d)

if __name__=='__main__': unittest.main(verbosity=2)
