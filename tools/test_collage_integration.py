"""Offline integration tests for the round stacked collage generator."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from collections import deque
from PIL import Image, ImageDraw
import r2_postproc as pp


def connected(mask):
    points = {(r, c) for r, row in enumerate(mask) for c, on in enumerate(row) if on}
    if not points:
        return False
    seen = {next(iter(points))}; q = deque(seen)
    while q:
        r,c = q.popleft()
        for p in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
            if p in points and p not in seen:
                seen.add(p); q.append(p)
    return points == seen


class CollageTests(unittest.TestCase):
    def image(self, directory, shape=(100, 60)):
        path = Path(directory) / 'sample.png'
        img = Image.new('L', shape, 255)
        d = ImageDraw.Draw(img)
        d.rectangle((5,5,shape[0]//3,shape[1]-5), fill=90)
        d.ellipse((shape[0]//2, 8, shape[0]-5, shape[1]-8), fill=0)
        img.save(path)
        return str(path)

    def test_real_layers_and_collision(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.image(d); output=Path(d)/'Collage'; output.mkdir()
            kw=dict(mode='COLLAGE',size_mm=50,steps=3,out_dir=str(output),bed=(0,0,170,140))
            path,info=pp.make_stencil(src,**kw)
            self.assertEqual(len(info['files']),3)
            self.assertEqual(info['mode'],'COLLAGE')
            self.assertTrue(all(connected(mask) for _,mask in info['masks']))
            self.assertEqual(len(info['registration_cells']),4)
            self.assertLessEqual(info['width'], 128)
            self.assertGreater(info['window'][2],info['window'][3])
            # Every registration center must remain a void in every layer.
            for _, mask in info['masks']:
                for x, y in info['registration_cells']:
                    self.assertFalse(mask[int(y)][int(x)])
            self.assertTrue(Path(path).is_file())
            for name in info['files']:
                self.assertTrue(pp._is_collage_path('Collage/'+name))
                txt=(output/name).read_text()
                self.assertIn('PRINT_START',txt); self.assertIn('PRINT_END',txt)
                self.assertIn('R2-COLLAGE',txt)
                # All explicitly commanded planar moves, including the brim,
                # must stay inside the usable bed after the 6 mm margin.
                import re
                for line in txt.splitlines():
                    if line.startswith(('G0 ', 'G1 ')):
                        for axis, maximum in (('X',164),('Y',134)):
                            m=re.search(r'(?:^| )'+axis+r'(-?\d+(?:\.\d+)?)',line)
                            if m:
                                self.assertGreaterEqual(float(m[1]),6)
                                self.assertLessEqual(float(m[1]),maximum)
            self.assertFalse(pp._is_collage_path('Other/'+info['files'][0]))
            old={n:(output/n).read_bytes() for n in info['files']}
            _,again=pp.make_stencil(src,**kw)
            self.assertTrue(all(a != b for a,b in zip(info['files'],again['files'])))
            self.assertTrue(all((output/n).read_bytes()==data for n,data in old.items()))
            self.assertTrue(all(pp._is_collage_path('Collage/'+n) for n in again['files']))

    def test_portrait_fits_and_cancel_removes_staging(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.image(d, (60,100)); output=Path(d)/'Collage'; output.mkdir()
            _, info = pp.make_stencil(src,mode='COLLAGE',size_mm=40,steps=2,out_dir=str(output))
            self.assertLess(info['window'][2],info['window'][3])
            before={p.name for p in output.iterdir()}
            with patch.object(pp, '_collage_connect', side_effect=pp._JobCancelled('STOP')):
                with self.assertRaises(pp._JobCancelled):
                    pp.make_stencil(src,mode='COLLAGE',size_mm=40,out_dir=str(output))
            self.assertEqual(before,{p.name for p in output.iterdir()})

    def test_actual_watcher_callback_returns_subfolder_files(self):
        import ast
        from copy import deepcopy
        source = Path(pp.__file__).read_text()
        watch = next(n for n in ast.parse(source).body
                     if isinstance(n,ast.FunctionDef) and n.name=='watch')
        node = next(n for n in ast.walk(watch)
                    if isinstance(n,ast.FunctionDef) and n.name=='_stl_job267')
        with tempfile.TemporaryDirectory() as d:
            src=self.image(d); output=Path(d)/'Collage'; output.mkdir()
            messages=[]
            env=dict(vars(pp), directory=d, _st_p267=src, _st_src267='sample.png', rv={},
                     _st_par267=dict(mode='COLLAGE',size_mm=40,steps=2,out_dir=str(output)),
                     _moonraker_gcode=lambda text:messages.append(text),
                     _job_report=lambda text:messages.append(text) or True,
                     _sel_line=lambda rv,rel:'\nSELECT '+rel,
                     _sel_note=lambda rv,text:text)
            module=ast.fix_missing_locations(ast.Module(body=[deepcopy(node)], type_ignores=[]))
            exec(compile(module,'<real stencil callback>','exec'),env)
            files=env['_stl_job267']()
            self.assertEqual(2,len(files))
            self.assertTrue(all(Path(f).is_file() and Path(f).parent==output for f in files))
            self.assertIn('SELECT Collage/',messages[0])
            self.assertTrue(files)
            self.assertIn('Collage',pp.GEN_FOLDER_NAMES)

    def test_unconnected_layer_not_published(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.image(d); output=Path(d)/'Collage'; output.mkdir()
            with patch.object(pp, '_collage_connect',return_value=(80,False)):
                with self.assertRaisesRegex(ValueError,'connect all islands'):
                    pp.make_stencil(src,mode='COLLAGE',size_mm=40,out_dir=str(output))
            self.assertEqual(list(output.iterdir()),[])

    def test_publication_failure_rolls_back_owned_files(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.image(d); output=Path(d)/'Collage'; output.mkdir()
            real_link=os.link; count=[0]
            def link(a,b,*args,**kwargs):
                if str(Path(b).parent)==str(output):
                    count[0]+=1
                    if count[0]==2: raise OSError('simulated failure')
                return real_link(a,b,*args,**kwargs)
            with patch('os.link',side_effect=link):
                with self.assertRaisesRegex(OSError,'simulated'):
                    pp.make_stencil(src,mode='COLLAGE',size_mm=40,out_dir=str(output))
            self.assertEqual(list(output.iterdir()),[])

if __name__ == '__main__': unittest.main()
