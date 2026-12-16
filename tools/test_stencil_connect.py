"""Protected holes, four-neighbour bridges, many islands and queue recovery."""
import copy
import random
import tempfile
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import r2_stencil_connect as bridge
import r2_postproc as pp


def connected(mask):
    cells={(r,c) for r,row in enumerate(mask) for c,v in enumerate(row) if v}
    if not cells:return True
    q=deque([next(iter(cells))]);seen=set(q)
    while q:
        r,c=q.popleft()
        for v in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if v in cells and v not in seen:seen.add(v);q.append(v)
    return seen==cells


class BridgeTests(unittest.TestCase):
    def test_many_islands_and_holes_are_connected_without_the_old_80_limit(self):
        rows=cols=100
        mask=[[r==0 or c==0 or r==rows-1 or c==cols-1 for c in range(cols)] for r in range(rows)]
        for r in range(4,96,6):
            for c in range(4,96,6):mask[r][c]=True
        allowed=[[True]*cols for _ in range(rows)]
        for r in range(2,7):
            for c in range(43,58):allowed[r][c]=False;mask[r][c]=False
        original=copy.deepcopy(mask);copies=[copy.deepcopy(mask),copy.deepcopy(mask)]
        answers=[bridge.connect(m,allowed,(0,0),3) for m in copies]
        self.assertGreater(answers[0][0],80);self.assertTrue(answers[0][1]);self.assertEqual(answers[0],answers[1]);self.assertEqual(*copies)
        self.assertTrue(connected(copies[0]))
        self.assertTrue(all(not copies[0][r][c] for r in range(rows) for c in range(cols) if not allowed[r][c]))
        self.assertTrue(all(copies[0][r][c] for r in range(rows) for c in range(cols) if original[r][c]))

    def test_diagonal_contact_is_not_accepted_as_a_connection(self):
        mask=[[True,False,False],[False,True,False],[False,False,True]]
        count,ok=bridge.connect(mask,[[True]*3 for _ in range(3)],(0,0),1)
        self.assertTrue(ok);self.assertEqual(2,count);self.assertTrue(connected(mask))

    def test_impossible_and_cancellation_are_not_success(self):
        mask=[[True,False,True],[False,False,False],[False,False,False]]
        allowed=[[True,False,True],[True,False,True],[True,False,True]]
        self.assertEqual((0,False),bridge.connect(mask,allowed,(0,0),3))
        matrix=[[True]*90 for _ in range(90)]
        with self.assertRaisesRegex(RuntimeError,'cancel'):
            bridge.connect(matrix,[[True]*90 for _ in matrix],(0,0),3,tick=lambda: (_ for _ in ()).throw(RuntimeError('cancel')))
        with self.assertRaisesRegex(ValueError,'protected'):
            bridge.connect([[True,True]],[[True,False]],(0,0),1)

    def test_randomized_mask_oracle_and_holes(self):
        randomizer=random.Random(251)
        for _ in range(50):
            n=25;allowed=[[randomizer.random()>.09 for c in range(n)] for r in range(n)]
            for c in range(n):allowed[0][c]=allowed[-1][c]=True
            for r in range(n):allowed[r][0]=allowed[r][-1]=True
            mask=[[allowed[r][c] and (r in (0,n-1) or c in (0,n-1) or randomizer.random()<.11) for c in range(n)] for r in range(n)]
            _,ok=bridge.connect(mask,allowed,(0,0),3)
            if ok:self.assertTrue(connected(mask))
            self.assertTrue(all(not mask[r][c] for r in range(n) for c in range(n) if not allowed[r][c]))

    def test_spray_failure_does_not_publish_misleading_unconnected_plate(self):
        with tempfile.TemporaryDirectory() as d:
            img=Path(d)/'img.png';Image.new('L',(24,24),127).save(img)
            with patch.object(pp,'_stencil_bridges267',return_value=(0,False)):
                with self.assertRaisesRegex(ValueError,'could not connect'):
                    pp.make_stencil(str(img),steps=1,size_mm=40,out_dir=d)
            self.assertEqual([],list(Path(d).glob('*.gcode')))

    def test_real_spray_layers_protect_every_hole_cell(self):
        from PIL import ImageDraw
        with tempfile.TemporaryDirectory() as d:
            img=Image.new('L',(80,80),230);draw=ImageDraw.Draw(img)
            for r in range(4,76,8):
                for c in range(4,76,8):draw.ellipse((c,r,c+4,r+4),fill=20)
            path=Path(d)/'spots.png';img.save(path)
            _,info=pp.make_stencil(str(path),steps=2,size_mm=45,out_dir=d)
            radius=(info['hole_d']/2)/(.4*1.08)
            for _,mask in info['masks']:
                self.assertTrue(connected(mask))
                for r,row in enumerate(mask):
                    for c,v in enumerate(row):
                        if any((c-x)**2+(r-y)**2 <= radius**2 for x,y in info['registration_cells']):
                            self.assertFalse(v)
