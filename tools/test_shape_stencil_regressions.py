#!/usr/bin/env python3
"""Generated G-code regressions: floor inventory, spiral boundaries, stencil polarity."""
import re
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
import r2_postproc as pp

class GeneratedRegression(unittest.TestCase):
    def test_shape_vase_floor_and_spiral_layers(self):
        for base in (1, 3, 5):
            with self.subTest(base=base), tempfile.TemporaryDirectory() as d:
                path, info = pp.make_shape(walls=1, base=base, height=6, out_dir=d)
                text = Path(path).read_text()
                blocks = text.split(';LAYER_CHANGE\n')[1:]
                self.assertEqual(len(blocks), info['layers'])
                self.assertEqual(text.splitlines().count('LAYER_MARK'), info['layers'])
                self.assertEqual(sum(';TYPE:Bottom surface' in b or ';TYPE:Internal solid infill' in b for b in blocks), base)
                fi = next(line for line in text.splitlines() if line.startswith('_FILE_INFO '))
                self.assertEqual('INFILL-SOLID' in fi, base > 1)
                if base > 1:
                    self.assertIn('FS_INFILL_SOLID=', fi)
                # The marker is only a boundary; it must not turn spiral moves
                # into a layer-change travel or reset the Z trajectory.
                body = blocks[base:]
                self.assertTrue(all(not re.search(r'^G0 .*Z', b, re.M) for b in body[1:-1]))
                zs = [float(z) for b in body for z in re.findall(r'^G1 .*?\bZ([\d.]+)', b, re.M)]
                self.assertTrue(zs and all(a <= b for a, b in zip(zs, zs[1:])))
                floor_z = .28 + (base - 1) * .2
                self.assertLess(zs[0] - floor_z, .02)
                self.assertLessEqual(abs(zs[-1] - 6), .11)
                cut, _ = pp.make_range(path, base + 1, base + 3, out_dir=d)
                self.assertTrue(Path(cut).is_file())

    def test_short_vase_height_and_floor_limit(self):
        with tempfile.TemporaryDirectory() as d:
            path, info = pp.make_shape(walls=1, base=3, height=2, out_dir=d)
            zs=[float(z) for z in re.findall(r'^G1 .*?\bZ([\d.]+).* E', Path(path).read_text(), re.M)]
            self.assertLessEqual(abs(max(zs)-2), .11)
            with self.assertRaisesRegex(ValueError, 'floor layers'):
                pp.make_shape(walls=1, base=12, height=2, out_dir=d)

    def test_older_vase_with_sparse_marks_ranges_without_zhop_false_layers(self):
        with tempfile.TemporaryDirectory() as d:
            path, info=pp.make_shape(walls=1,base=3,height=20,out_dir=d)
            lines=Path(path).read_text().splitlines();markers=0;old=[]
            for line in lines:
                if line == 'LAYER_MARK':
                    markers += 1
                    if markers > 4: continue
                old.append(line)
            # Travel Z must never be turned into a layer marker.
            where=old.index('LAYER_MARK')+1
            old[where:where]=['G0 Z10 F1200','G0 Z0.28 F1200']
            legacy=Path(d)/'old-vase.gcode';legacy.write_text('\n'.join(old)+'\n')
            for floor,top in ((0,0),(1,1)):
                out, data=pp.make_range(str(legacy),20,25,floor=floor,top=top,out_dir=d)
                self.assertEqual(6,data)
                self.assertTrue(Path(out).is_file())
                output=Path(out).read_text().splitlines()
                self.assertEqual(6,sum(line.split(';',1)[0].strip() == 'LAYER_MARK' for line in output))
                for i,line in enumerate(output):
                    if line.split(';',1)[0].strip() == 'LAYER_MARK':
                        self.assertTrue(any(x.startswith('G1 X') and ' E' in x for x in output[i+1:i+35]))

    def test_floor_comments_and_spiral_tail_get_combined(self):
        with tempfile.TemporaryDirectory() as d:
            path, info=pp.make_shape(walls=1,base=3,height=6,layer_h=.12,out_dir=d)
            lines=Path(path).read_text().splitlines();n=0;raw=['; layer_height = 0.12']
            for line in lines:
                if line == ';LAYER_CHANGE':
                    n += 1
                    if n>4: continue
                if line == 'LAYER_MARK' or line.startswith(('APPLY_TYPE','_FILE_INFO')) or pp.TAG in line:
                    continue
                raw.append(line)
            legacy=Path(d)/'sliced-vase.gcode';legacy.write_text('\n'.join(raw)+'\n')
            summary=pp.process(str(legacy))
            self.assertEqual('layer comments + spiral Z scan',summary['method'])
            self.assertGreaterEqual(summary['marks_added'], info['layers']-2)
            self.assertLessEqual(summary['marks_added'], info['layers']+1)

    def test_full_file_inventory_and_multi_object_order(self):
        for by_object in (False, True):
            with self.subTest(by_object=by_object), tempfile.TemporaryDirectory() as d:
                raw=['M83','G90','; layer_height = 0.2']
                for obj in (range(2) if by_object else range(1)):
                    for layer in range(1,11):
                        raw += [';LAYER_CHANGE', 'G0 Z%.1f' % (layer*.2)]
                        for unit in ([obj] if by_object else range(2)):
                            raw += ['EXCLUDE_OBJECT_START NAME=obj%d' % unit,
                                    ';TYPE:Outer wall', 'G1 X%d Y%d E.4 F2400' % (10+unit,layer),
                                    'EXCLUDE_OBJECT_END NAME=obj%d' % unit]
                        if layer == 8: raw += [';TYPE:Internal solid infill','G1 X20 Y20 E.4 F1200']
                path=Path(d)/'order.gcode';path.write_text('\n'.join(raw)+'\n')
                summary=pp.process(str(path));text=path.read_text()
                self.assertEqual(20 if by_object else 10,text.splitlines().count('LAYER_MARK'))
                self.assertEqual(by_object,summary['by_object'])
                info=pp._peek_file_info(str(path))
                self.assertIn('WALL-OUTER',info['TYPES']);self.assertIn('INFILL-SOLID',info['TYPES'])
                self.assertEqual('1' if by_object else '0',info['BY_OBJECT'])

    def test_high_drape_is_not_by_object_but_bed_return_is(self):
        for comments in (False,True):
            for return_z,expected in ((2.0,False),(.2,True)):
                with self.subTest(comments=comments,return_z=return_z),tempfile.TemporaryDirectory() as d:
                    lines=['G90','M83','; layer_height = 0.2']
                    for z in (.2,3.8,return_z):
                        if comments:lines.append(';LAYER_CHANGE')
                        lines.extend(['G0 Z%g'%z,';TYPE:Outer wall','G1 X10 Y10 E.4 F1200'])
                    path=Path(d)/'drape.gcode';path.write_text('\n'.join(lines)+'\n')
                    summary=pp.process(str(path))
                    self.assertEqual(expected,summary['by_object'])
                    self.assertEqual(str(int(expected)),pp._peek_file_info(str(path))['BY_OBJECT'])

    def test_normalizer_keeps_numbered_feature_values(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'color.gcode'
            path.write_text('_FILE_INFO TYPES=WALL-OUTER,C1,C2,C9,INFILL-SOLID\nM83\nG1 X1 Y1 Z0.2 E.1 F1000\n')
            pp._gen_normalize_speeds(str(path))
            info=pp._peek_file_info(str(path))
            # The preview merges declared and discovered features as an
            # inventory; its deterministic sort is not a priority/order contract.
            features=info['TYPES'].split(',')
            self.assertCountEqual(['WALL-OUTER','C1','C2','C9','INFILL-SOLID'],features)
            for key in ('FS_WALL_OUTER','FA_WALL_OUTER','FS_C1','FA_C1','FS_C2','FA_C2','FS_C9','FA_C9','FS_INFILL_SOLID','FA_INFILL_SOLID'):
                self.assertIn(key,info)
                self.assertEqual(60.0 if key.startswith('FS_') else 1500.0,float(info[key]),key)

    def test_rerange_counts_commented_generated_floor_and_cap_markers(self):
        with tempfile.TemporaryDirectory() as d:
            path,_=pp.make_shape(walls=1,base=3,height=8,out_dir=d)
            first,_=pp.make_range(path,5,12,floor=1,top=1,out_dir=d)
            second,n=pp.make_range(first,1,8,out_dir=d)
            self.assertEqual(8,n)
            marks=[line for line in Path(second).read_text().splitlines()
                   if line.split(';',1)[0].strip() == 'LAYER_MARK']
            self.assertEqual(8,len(marks))

    def test_range_normalizes_modal_coordinates_and_extrusion(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'modal.gcode'
            src.write_text('_FILE_INFO LAYER_HEIGHT=0.2 TOTAL_LAYERS=4 TYPES=WALL-OUTER\n'
                'G90\nM82\nG92 E0\n'
                'LAYER_MARK\nG1 X10 Y10 Z0.2 E1\n'
                'LAYER_MARK\nG91\nG1 X1 Z0.2 E0.5\nG90\n'
                'LAYER_MARK\nG92 X0 Z0 E10\nG1 X1 Z0.2 E11\n'
                'LAYER_MARK\nM83\nG2 X2 Y10 Z0.4 I0.5 J0 E0.75\n')
            normalized=Path(d)/'normalized.gcode'
            pp._range_write_modal_normalized(str(src),str(normalized))
            lines=normalized.read_text().splitlines()
            for expected in ('G1 X10 Y10 Z0.2 E1','G1 X11 Z0.4 E0.5',
                             'G1 X12 Z0.6 E1','G2 X13 Y10 Z0.8 I0.5 J0 E0.75'):
                self.assertIn(expected,lines)
            out,n=pp.make_range(str(src),2,4,out_dir=d)
            result=Path(out).read_text().splitlines()
            self.assertEqual(3,n)
            self.assertEqual(3,sum(line.split(';',1)[0].strip()=='LAYER_MARK' for line in result))
            self.assertNotIn('G91', [line.split(';',1)[0].strip() for line in result])
            self.assertTrue(any('X12 Z0.4 E1' in line for line in result))
            self.assertTrue(any('X13 Y10 Z0.6 I0.5 J0 E0.75' in line for line in result))

    def test_range_long_vase_parameter_combinations_and_sparse_markers(self):
        with tempfile.TemporaryDirectory() as d:
            path,info=pp.make_shape(shape='POLY',size_x=60,size_y=60,corners=8,
                                    height=140,walls=1,base=3,top=0,layer_h=.2,out_dir=d)
            self.assertEqual(700,info['layers'])
            source=Path(path).read_text().splitlines(); cc=mc=0; sparse=[]
            for line in source:
                if line == ';LAYER_CHANGE':
                    cc+=1
                    if cc>4: continue
                if line == 'LAYER_MARK':
                    mc+=1
                    if mc>4: continue
                sparse.append(line)
            legacy=Path(d)/'sparse-vase.gcode'; legacy.write_text('\n'.join(sparse)+'\n')
            for src,start,end,floor,top in [(path,338,407,7,6),(str(legacy),338,407,7,6),
                                             (str(legacy),23,57,0,0),(path,95,145,2,0),
                                             (path,220,240,0,3)]:
                with self.subTest(src=Path(src).name,start=start,end=end,floor=floor,top=top):
                    out,n=pp.make_range(src,start,end,floor=floor,top=top,floor_fill='grid',
                                        floor_hole=10 if floor else 0,top_hole=10 if top else 0,out_dir=d)
                    lines=Path(out).read_text().splitlines()
                    self.assertEqual(end-start+1,n)
                    self.assertEqual(n,sum(x.split(';',1)[0].strip()=='LAYER_MARK' for x in lines))
                    self.assertEqual(floor,sum('LAYER_MARK   ; R2-RANGE raft layer' in x for x in lines))
                    self.assertEqual(top,sum('LAYER_MARK   ; R2-RANGE cap layer' in x for x in lines))
                    self.assertTrue(any(x.startswith('PRINT_END') for x in lines))

    def test_range_large_floor_top_and_holes_respect_explicit_layer_counts(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(shape='POLY',size_x=60,size_y=60,corners=8,
                                height=16,walls=1,base=3,layer_h=.2,out_dir=d)
            for floor,top in ((12,11),(0,1),(0,2)):
                with self.subTest(floor=floor,top=top):
                    out,n=pp.make_range(src,10,49,floor=floor,top=top,
                                        top_hole=10,out_dir=d)
                    lines=Path(out).read_text().splitlines()
                    self.assertEqual(40,n)
                    self.assertEqual(n,sum(x.split(';',1)[0].strip()=='LAYER_MARK' for x in lines))
                    self.assertEqual(floor,sum('LAYER_MARK   ; R2-RANGE raft layer' in x for x in lines))
                    self.assertEqual(top,sum('LAYER_MARK   ; R2-RANGE cap layer' in x for x in lines))
                    self.assertTrue(any('BRIDGE' in x for x in lines))

    def test_range_can_select_one_marked_or_unmarked_layer(self):
        with tempfile.TemporaryDirectory() as d:
            src,_=pp.make_shape(walls=1,base=3,height=4,out_dir=d)
            for layer in (1,7,20):
                out,n=pp.make_range(src,layer,layer,out_dir=d)
                lines=Path(out).read_text().splitlines()
                self.assertEqual(1,n)
                self.assertEqual(1,sum(x.split(';',1)[0].strip()=='LAYER_MARK' for x in lines))
            bare=Path(d)/'single.gcode'
            bare.write_text('_FILE_INFO LAYER_HEIGHT=0.2\nG90\nM83\n;TYPE:Outer wall\n'
                'G0 X10 Y10 F6000\nG0 Z.2 F600\nG1 X20 Y10 E1\nG1 X20 Y20 E1\nG1 X10 Y20 E1\nG1 X10 Y10 E1\n')
            out,n=pp.make_range(str(bare),1,1,out_dir=d)
            text=Path(out).read_text();self.assertEqual(1,n)
            first=text.index('LAYER_MARK\n')
            self.assertIn('G0 X10 Y10 F6000\nG0 Z0.2 F600\nG1 X20 Y10 E1',text[first:])

    def test_range_unmarked_layers_preserve_approach_after_generated_floor(self):
        with tempfile.TemporaryDirectory() as d:
            for count in (3,5):
                src=Path(d)/('no-marks-%d.gcode' % count)
                src.write_text('_FILE_INFO LAYER_HEIGHT=0.2 TOTAL_LAYERS=%d TYPES=WALL-OUTER\nG90\nM83\n;TYPE:Outer wall\n' % count + ''.join(
                    'G0 X%d Y10 Z%.1f F6000\nG1 X20 Y10 E1 F1800\nG1 X20 Y20 E1\nG1 X10 Y20 E1\nG1 X%d Y10 E1\n' % (10+i,i*.2,10+i) for i in range(1,count+1)))
                for floor,top in ((0,0),(1,0),(0,1),(1,1)):
                    with self.subTest(count=count,floor=floor,top=top):
                        out,n=pp.make_range(str(src),1,count,floor=floor,top=top,out_dir=d)
                        lines=Path(out).read_text().splitlines()
                        self.assertEqual(count,n)
                        self.assertEqual(n,sum(x.split(';',1)[0].strip()=='LAYER_MARK' for x in lines))
                        if floor:
                            marker=next(i for i,x in enumerate(lines) if x.strip()=='LAYER_MARK')
                            move=next(x for x in lines[marker+1:] if x.startswith(('G0 ','G1 ')))
                            self.assertTrue(move.startswith('G0 X12 Y10 Z0.4'),move)
                        if top:
                            self.assertFalse(any(x.startswith('G0 X%d Y10 Z' % (10+count)) for x in lines))

    def test_range_m82_nonzero_g92_extrusion_rebases_consistently(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'absolute.gcode'
            path.write_text('_FILE_INFO LAYER_HEIGHT=0.2 TOTAL_LAYERS=4 TYPES=WALL-OUTER\n'
                'M82\nG90\nG92 E0\n'
                'LAYER_MARK\nG1 X1 Y1 Z0.2 E1\n'
                'LAYER_MARK\nG1 X2 Y2 Z0.4 E2\n'
                'LAYER_MARK\nG92 E10\nG1 X3 Y3 Z0.6 E11\n'
                'LAYER_MARK\nG1 X4 Y4 Z0.8 E12\n')
            out,n=pp.make_range(str(path),2,4,out_dir=d)
            self.assertEqual(3,n)
            lines=Path(out).read_text().splitlines()
            target=next(i for i,x in enumerate(lines) if x.startswith('G1 X3 Y3'))
            previous=next(x for x in reversed(lines[:target]) if x.startswith('G92 E'))
            self.assertEqual('G92 E0',previous)
            self.assertRegex(lines[target],r'\bE1(?:\s|$)')

    def test_single_stencil_polarity_keeps_one_file(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / 'motif.png'
            im = Image.new('L', (64, 64), 255)
            ImageDraw.Draw(im).rectangle((12, 10, 36, 52), fill=0)
            im.save(src)
            a = pp.make_stencil(str(src), steps=1, negative=False, size_mm=40, out_dir=d)[1]
            b = pp.make_stencil(str(src), steps=1, negative=True, size_mm=40, out_dir=d)[1]
            self.assertEqual((len(a['files']), len(b['files'])), (1, 1))
            self.assertNotEqual(a['masks'][0][1], b['masks'][0][1])
            self.assertTrue(b['negative'])
            self.assertGreaterEqual(a['layers'], 2)  # plate count != physical layers

if __name__ == '__main__':
    unittest.main(verbosity=2)
