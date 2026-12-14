#!/usr/bin/env python3
"""Geometry-only tests for contour material-side inference."""
import tempfile
from pathlib import Path
import unittest
import r2_texture as texture
from r2_texture_contours import contour_sides

class ContourNormals(unittest.TestCase):
    def classify(self, loops):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'wall.gcode'
            lines=['G90','M83','G0 Z0.2',';TYPE:External perimeter']
            for loop in loops:
                lines.append('G0 X%s Y%s' % loop[0])
                lines.extend('G1 X%s Y%s E0.1' % point for point in loop[1:])
            path.write_text('\n'.join(lines)+'\n')
            return contour_sides(str(path), texture._parse_move, texture._parse_arc,
                                 texture._arc_points, texture._is_outer_wall,
                                 texture._is_inner_wall, texture._TYPE, texture._APPLY152)
    def test_reversed_winding_and_hole_have_opposite_signs(self):
        ccw=[(0,0),(10,0),(10,10),(0,10),(0,0)]
        cw=list(reversed(ccw))
        hole=[(2,2),(8,2),(8,8),(2,8),(2,2)]
        outer,n=self.classify([ccw]);self.assertEqual((1.0,0),(outer[0][2],n))
        reverse,n=self.classify([cw]);self.assertEqual((-1.0,0),(reverse[0][2],n))
        nested,n=self.classify([ccw,hole]);self.assertEqual(([1.0,-1.0],0),([x[2] for x in nested],n))
    def test_unpaired_open_path_reports_ambiguity(self):
        sides,n=self.classify([[(0,0),(10,0),(10,10)]])
        self.assertEqual([],sides);self.assertEqual(1,n)

if __name__=='__main__':unittest.main(verbosity=2)
