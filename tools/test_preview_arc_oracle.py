"""Compare preview chord points to a pinned Klipper gcode_arcs planner."""
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest
from r2_path_preview import _PreviewShadow, _arc_points, gcode_segments

REF=Path(__file__).resolve().parents[1]/'analyse/klipper-referenz/gcode_arcs.py'
spec=importlib.util.spec_from_file_location('pinned_arcs',REF)
klipper=importlib.util.module_from_spec(spec);spec.loader.exec_module(klipper)

class Sink:
    def __init__(self):self.moves=[]
    def cmd_G1(self,cmd):self.moves.append(cmd)
class FakeGcode:
    def create_gcode_command(self,command,line,params):return params
class FakeCommand:
    def __init__(self,params):self.params=params
    def get_float(self,key,default=None):return self.params.get(key,default)

class PreviewArcOracle(unittest.TestCase):
    def test_planes_and_directions_match_pinned_klipper_chords(self):
        cases=[('G17','G3',(10,0,2),(0,10,4),(-10,0),(0,1,2)),
               ('G17','G2',(10,0,2),(0,-10,4),(-10,0),(0,1,2)),
               ('G18','G3',(10,2,0),(0,4,10),(-10,0),(0,2,1)),
               ('G18','G2',(10,2,0),(0,4,-10),(-10,0),(0,2,1)),
               ('G19','G3',(2,10,0),(4,0,10),(-10,0),(1,2,0)),
               ('G19','G2',(2,10,0),(4,0,-10),(-10,0),(1,2,0)),
               ('G17','G3',(10,0,2),(0,11,4),(-10,0),(0,1,2)),
               ('G18','G3',(10,2,0),(10,5,0),(-10,0),(0,2,1))]
        for plane,cmd,start,end,offset,indices in cases:
            with self.subTest(plane=plane,cmd=cmd,end=end):
                shadow=_PreviewShadow(assume_klipper_defaults=True,enable_arcs=True)
                shadow.process('G90',1);shadow.process('M83',2);shadow.process(plane,3)
                shadow.process('G1 X%s Y%s Z%s'%start,4)
                names={'G17':'IJ','G18':'IK','G19':'JK'}[plane]
                line='%s X%s Y%s Z%s %s%s %s%s E2'%((cmd,)+end+(names[0],offset[0],names[1],offset[1]))
                rec=shadow.process(line,5);self.assertEqual('arc',rec['kind'],rec)
                actual=list(_arc_points(rec,resolution_mm=.75))
                ref=object.__new__(klipper.ArcSupport);ref.mm_per_arc_segment=.75
                ref.gcode=FakeGcode();ref.gcode_move=Sink()
                ref.planArc(list(start)+[0],list(end),offset,cmd=='G2',FakeCommand({'E':2}),False,*indices)
                expected=[start]+[tuple(row[a] for a in 'XYZ') for row in ref.gcode_move.moves]
                self.assertEqual(len(expected),len(actual))
                for p,q in zip(expected,actual):
                    for a,b in zip(p,q):self.assertAlmostEqual(a,b,places=7)

    def test_pen_arcs_only_draw_at_draw_height(self):
        from r2_path_preview import pen_segments
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'p.gcode'
            f.write_text('G90\nG1 X10 Y0 Z0\nG3 X0 Y10 I-10 J0\nG1 Z3\nG2 X10 Y0 I0 J-10\n')
            seg,w=pen_segments(f,0,arc_resolution=1.)
            self.assertEqual(15,len(seg))
            self.assertTrue(all(a[2]==0 and b[2]==0 for a,b in seg))
            self.assertEqual((0,10,0),seg[-1][1])

    def test_absent_resolution_is_visibly_approximate(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'a.gcode';f.write_text('G90\nM83\nG1 X10 Y0 Z0\nG3 X0 Y10 I-10 E1\n')
            seg,w=gcode_segments(f)
            self.assertTrue(seg);self.assertTrue(any('Bogenauflösung unbekannt' in x for x in w))
            seg,w=gcode_segments(f,arc_resolution=2.)
            self.assertTrue(seg);self.assertEqual([],w)

if __name__=='__main__':unittest.main()
