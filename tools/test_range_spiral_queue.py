#!/usr/bin/env python3
"""Small geometric regression for the real Range index and excerpt writer."""
import math
from pathlib import Path
import tempfile
import unittest
import r2_postproc as pp

class SpiralRange(unittest.TestCase):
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
