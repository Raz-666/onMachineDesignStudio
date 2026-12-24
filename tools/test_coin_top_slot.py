"""Manual 3-D COIN entry point: synthetic and real Range G-code, not a print test."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import gcode_meta
import r2_postproc as pp
from r2_coin_path import reconstruct_deposition
from r2_coin_top_slot import make_manual_top_slot


class ManualTopSlot(unittest.TestCase):
    def make_range(self, directory):
        src, _ = pp.make_shape(shape='SQUARE', size_x=40, size_y=40,
                               height=5, out_dir=directory)
        result, _ = pp.make_range(src, 1, 20, floor=3, top=3, out_dir=directory)
        return Path(result)

    @staticmethod
    def body(path):
        lines=path.read_text().splitlines(keepends=True)
        start=next(i for i,l in enumerate(lines) if l.startswith('PRINT_START')) + 1
        end=next(i for i,l in enumerate(lines) if l.startswith('PRINT_END'))
        return lines[start:end]

    def test_actual_range_cut_publishes_verified_metadata_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d)
            src.write_text(src.read_text().replace('PRINT_END',
                '; R2-RANGE note: COIN top path estimate: stale result\nPRINT_END',1))
            before=src.read_bytes(); out=Path(d)/'manual.gcode'
            n=make_manual_top_slot(src,out,(105,116,3.5),(130,120,4.2),
                                   clearance=.2,zhop='off')
            self.assertGreater(n,0)
            self.assertEqual(before,src.read_bytes())
            text=out.read_text()
            self.assertIn('manual 3D COIN:',text)
            self.assertIn('cavity, fit and roof NOT verified',text)
            self.assertNotIn('path estimate:',text)
            self.assertIn('COIN top passage estimate invalidated by a later 3D cut',text)
            self.assertTrue(text.rstrip().splitlines()[-1].startswith('PRINT_END'))
            self.assertEqual('same',gcode_meta.finalize(str(out),force_generated=True))
            kw=dict(initial_retract=0,paired_r2_retract=True,r2_zhop_disabled=True)
            old=reconstruct_deposition(self.body(src),**kw)
            new=reconstruct_deposition(self.body(out),**kw)
            for role in ('WALL-OUTER','WALL-INNER','SUPPORT','SURFACE-BOTTOM'):
                self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                                 [(s['start'],s['end'],s['e']) for s in new if s['role']==role])
            self.assertLess(sum(s['e'] for s in new),sum(s['e'] for s in old))

    def test_invalidation_warnings_survive_repeated_cuts_and_top_recheck(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d)
            src.write_text(src.read_text().replace('PRINT_END',
                '; R2-RANGE note: COIN floor path estimate: blocked\n'
                '; R2-RANGE note: COIN top path estimate: clear\nPRINT_END',1))
            first=Path(d)/'first.gcode';second=Path(d)/'second.gcode';third=Path(d)/'third.gcode'
            args=dict(clearance=.2,zhop='off')
            lower=(105,116,3.5);upper=(130,120,4.2)
            make_manual_top_slot(src,first,lower,upper,**args)
            make_manual_top_slot(first,second,lower,upper,**args)
            text=second.read_text()
            for side in ('floor','top'):
                self.assertEqual(1,text.count('COIN %s passage estimate invalidated by a later 3D cut'%side))
                self.assertNotIn('COIN %s path estimate:'%side,text)
            make_manual_top_slot(second,third,lower,upper,passage_info=((117.5,118),'X',4.,.6,.2),**args)
            text=third.read_text()
            self.assertEqual(1,text.count('COIN floor passage estimate invalidated by a later 3D cut'))
            self.assertNotIn('COIN top passage estimate invalidated by a later 3D cut',text)
            self.assertIn('sampled COIN path estimate:',text)
            self.assertEqual('same',gcode_meta.finalize(str(third),force_generated=True))

    def test_floor_marker_recomputed_and_bad_or_duplicate_marker_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d)
            base=src.read_text().replace('PRINT_END',
                '; R2-RANGE note: COIN floor path estimate: stale\nPRINT_END',1)
            marker='; R2-RANGE coin-floor-geometry-v1: {"axis":"X","cx":117.5,"cy":118}\n'
            for name,markers,expected in (('valid',marker,True),('duplicate',marker+marker,False),
                    ('invalid','; R2-RANGE coin-floor-geometry-v1: {"axis":"X","cx":NaN,"cy":118}\n',False)):
                fixture=Path(d)/(name+'-in.gcode');out=Path(d)/(name+'-out.gcode')
                fixture.write_text(base.replace('PRINT_START',markers+'PRINT_START',1))
                make_manual_top_slot(fixture,out,(105,116,3.5),(130,120,4.2),
                    clearance=.2,zhop='off',passage_info=((117.5,118),'X',4.,.6,.2))
                text=out.read_text()
                self.assertEqual(expected,'recomputed after 3D cut' in text)
                self.assertEqual(not expected,'floor passage estimate invalidated' in text)
                self.assertNotIn('COIN floor path estimate: stale',text)

    def test_existing_output_same_source_and_invalid_geometry_never_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);before=src.read_bytes();out=Path(d)/'used.gcode';out.write_bytes(b'kept')
            for dest in (src,out):
                with self.assertRaises(FileExistsError):
                    make_manual_top_slot(src,dest,(105,116,3.5),(130,120,4.2),clearance=.2,zhop='off')
            self.assertEqual(before,src.read_bytes());self.assertEqual(b'kept',out.read_bytes())
            new=Path(d)/'new.gcode'
            with self.assertRaises(ValueError):
                make_manual_top_slot(src,new,(1,2,3),(1,3,4),clearance=.2,zhop='off')
            self.assertFalse(new.exists())
            self.assertFalse(list(Path(d).glob('.r2coin3d-*')))

    def test_cli_refuses_unknown_commands_and_invalid_hop_without_publication(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d); text=src.read_text().replace('PRINT_END', 'M221 S90\nPRINT_END',1)
            bad=Path(d)/'bad.gcode';bad.write_text(text);out=Path(d)/'out.gcode'
            script=Path(__file__).with_name('r2_coin_top_slot.py')
            args=[sys.executable,str(script),str(bad),str(out),'--lower','105','116','3.5',
                  '--upper','130','120','4.2','--clearance','.2']
            result=subprocess.run(args+['--zhop-off'],capture_output=True,text=True)
            self.assertNotEqual(0,result.returncode);self.assertFalse(out.exists())
            self.assertIn('not published',result.stderr)
            result=subprocess.run(args+['--zhop','.4'],capture_output=True,text=True)
            self.assertNotEqual(0,result.returncode);self.assertFalse(out.exists())

    def test_cli_success_creates_separate_file_without_starting_print(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);before=src.read_bytes();out=Path(d)/'manual.gcode'
            script=Path(__file__).with_name('r2_coin_top_slot.py')
            result=subprocess.run([sys.executable,str(script),str(src),str(out),
                '--lower','105','116','3.5','--upper','130','120','4.2',
                '--clearance','.2','--zhop-off'],capture_output=True,text=True)
            self.assertEqual(0,result.returncode,result.stderr)
            self.assertIn('Created',result.stdout)
            self.assertTrue(out.exists());self.assertEqual(before,src.read_bytes())
            self.assertEqual('same',gcode_meta.finalize(str(out),force_generated=True))

    def test_searched_cut_actual_range_publishes_and_retains_protected_roles(self):
        from r2_coin_top_slot import make_searched_top_slot
        from r2_coin_geometry import outside_box_intervals
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);before=src.read_bytes();out=Path(d)/'searched.gcode'
            candidate,count=make_searched_top_slot(src,out,bead_width=.6,depth=.8,
                                                   clearance=.1,zhop='off')
            self.assertGreater(count,0);self.assertEqual(before,src.read_bytes())
            text=out.read_text();self.assertIn('sampled 3D COIN',text)
            self.assertIn('solid infill may be internal',text)
            self.assertIn('cavity, fit and roof NOT verified',text)
            self.assertEqual('same',gcode_meta.finalize(str(out),force_generated=True))
            opts=dict(initial_retract=0,paired_r2_retract=True,r2_zhop_disabled=True)
            old=reconstruct_deposition(self.body(src),**opts)
            new=reconstruct_deposition(self.body(out),**opts)
            for role in ('WALL-OUTER','WALL-INNER','SUPPORT','SURFACE-BOTTOM'):
                self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                                 [(s['start'],s['end'],s['e']) for s in new if s['role']==role])
            self.assertLess(sum(s['e'] for s in new),sum(s['e'] for s in old))
            old_by_z={};new_by_z={}
            for seq,by_z in ((old,old_by_z),(new,new_by_z)):
                for seg in seq:
                    if seg['role'] in ('SURFACE-TOP','INFILL-SOLID','INFILL-SPARSE','INFILL'):
                        z=round(seg['start'][2],4);by_z[z]=by_z.get(z,0)+seg['e']
            self.assertGreaterEqual(sum(old_by_z[z]>new_by_z.get(z,0)+1e-7 for z in old_by_z),2)
            # Every eligible deposition in the output stays out of the cut.
            for seg in new:
                if seg['role'] in ('SURFACE-TOP','INFILL-SOLID','INFILL-SPARSE','INFILL'):
                    pieces=outside_box_intervals(seg['start'],seg['end'],candidate['lower'],
                                                 candidate['upper'],clearance=.099999)
                    self.assertGreaterEqual(sum(b-a for a,b in pieces),.999999)

    def test_sampled_passage_estimate_uses_actual_entry_and_is_not_a_gate(self):
        from r2_coin_top_slot import make_searched_top_slot
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);before=src.read_bytes();out=Path(d)/'estimated.gcode'
            candidate,count=make_searched_top_slot(src,out,bead_width=.6,depth=.8,
                clearance=.1,zhop='off',passage_layer_height=.2)
            self.assertGreater(count,0);self.assertEqual(before,src.read_bytes())
            text=out.read_text()
            self.assertIn('sampled COIN path estimate: too_short:',text)
            self.assertIn('entry Z %.4f, axis %s' % (candidate['surface_max'],candidate['axis']),text)
            self.assertIn('NOT a physical fit or cavity proof',text)
            self.assertEqual('same',gcode_meta.finalize(str(out),force_generated=True))
            second=Path(d)/'second.gcode'
            make_manual_top_slot(out,second,(105,116,3.5),(130,120,4.2),clearance=.2,zhop='off')
            self.assertNotIn('sampled COIN path estimate:',second.read_text())
            for value in (0,-1,float('nan'),True):
                invalid=Path(d)/('invalid-%s.gcode'%value)
                with self.assertRaises(ValueError):
                    make_searched_top_slot(src,invalid,bead_width=.6,depth=.8,clearance=.1,
                                           zhop='off',passage_layer_height=value)
                self.assertFalse(invalid.exists())

    def test_passage_estimator_receives_cut_paths_and_unknown_does_not_block(self):
        from unittest.mock import patch
        from r2_coin_top_slot import make_searched_top_slot
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);out=Path(d)/'estimated.gcode';calls=[]
            def estimate(factory,center,side,**params):
                calls.append((list(factory()),center,side,params))
                raise ValueError('arc model unavailable\nextra detail')
            with patch('r2_coin_clearance.estimate_straight_passage',side_effect=estimate):
                candidate,count=make_searched_top_slot(src,out,bead_width=.6,depth=.8,
                    clearance=.1,zhop='off',passage_layer_height=.2)
            self.assertGreater(count,0);self.assertEqual(1,len(calls))
            body,center,side,params=calls[0]
            self.assertEqual('top',side);self.assertEqual(candidate['axis'],params['coin_axis'])
            self.assertEqual(candidate['surface_max'],params['entry_z'])
            self.assertTrue(params['reach_bottom'])
            self.assertEqual({'r2_zhop_disabled':True},params['hop_model'])
            self.assertIsNone(params['arc_resolution'])
            self.assertEqual((.6,.2),(params['bead_width'],params['layer_height']))
            self.assertEqual(((candidate['lower'][0]+candidate['upper'][0])/2,
                              (candidate['lower'][1]+candidate['upper'][1])/2),center)
            self.assertTrue(any(line.lstrip().startswith('G1 ') for line in body))
            self.assertIn('unknown: arc model unavailable extra detail',out.read_text())
            self.assertTrue(out.exists())
            other=Path(d)/'fixed-hop.gcode';calls.clear()
            with patch('r2_coin_clearance.estimate_straight_passage',side_effect=estimate):
                make_searched_top_slot(src,other,bead_width=.6,depth=.8,clearance=.1,
                    zhop=.4,z_max=250,arc_resolution=.7,passage_layer_height=.2)
            self.assertEqual({'r2_zhop_height':.4,'r2_z_max':250},calls[0][3]['hop_model'])
            self.assertEqual(.7,calls[0][3]['arc_resolution'])
            self.assertIn('Z-hop model 0.4, arc resolution 0.7',other.read_text())

    def test_searched_cut_source_revision_and_no_candidate_do_not_publish(self):
        from unittest.mock import patch
        import r2_coin_top_slot as coin
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);out=Path(d)/'searched.gcode'
            real=coin.suggest_top_slot
            def changed(*args,**kwargs):
                c,digest=real(*args,**kwargs)
                src.write_bytes(src.read_bytes()+b'; changed after search\\n')
                return c,digest
            with patch.object(coin,'suggest_top_slot',side_effect=changed):
                with self.assertRaisesRegex(ValueError,'source changed'):
                    coin.make_searched_top_slot(src,out,bead_width=.6,depth=.8,clearance=.1,zhop='off')
            self.assertFalse(out.exists());self.assertFalse(list(Path(d).glob('.r2coin3d-*')))
            with patch.object(coin,'suggest_top_slot',return_value=(None,'digest')):
                with self.assertRaisesRegex(ValueError,'no suitable'):
                    coin.make_searched_top_slot(src,out,bead_width=.6,depth=.8,clearance=.1,zhop='off')
            self.assertFalse(out.exists())
            candidate={'axis':'X','lower':(0,0,1),'upper':(28,5,2),
                       'surface_min':2,'surface_max':2}
            import hashlib
            digest=hashlib.sha256(src.read_bytes()).hexdigest()
            with patch.object(coin,'suggest_top_slot',return_value=(candidate,digest)), \
                 patch.object(coin,'rewrite_top_slot_block',return_value=([],0)):
                with self.assertRaisesRegex(ValueError,'did not intersect'):
                    coin.make_searched_top_slot(src,out,bead_width=.6,depth=.8,clearance=.1,zhop='off')
            self.assertFalse(out.exists())

    def test_searched_cli_requires_inputs_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);before=src.read_bytes();out=Path(d)/'auto.gcode'
            script=Path(__file__).with_name('r2_coin_top_slot.py')
            args=[sys.executable,str(script),str(src),str(out),'--auto','--bead-width','.6',
                  '--depth','.8','--clearance','.1','--zhop-off']
            result=subprocess.run(args+['--passage-layer-height','.2'],capture_output=True,text=True)
            self.assertEqual(0,result.returncode,result.stderr)
            self.assertIn('Sampled candidate',result.stdout);self.assertEqual(before,src.read_bytes())
            self.assertIn('sampled COIN path estimate:',out.read_text())
            output=out.read_bytes();self.assertIn(b'passage NOT verified',output)
            retry=subprocess.run(args,capture_output=True,text=True)
            self.assertNotEqual(0,retry.returncode);self.assertEqual(output,out.read_bytes())
            invalid=subprocess.run(args+['--lower','1','2','3'],capture_output=True,text=True)
            self.assertNotEqual(0,invalid.returncode);self.assertEqual(output,out.read_bytes())
            invalid_out=Path(d)/'invalid.gcode'
            invalid_args=args.copy();invalid_args[3]=str(invalid_out)
            result=subprocess.run(invalid_args+['--passage-layer-height','0'],capture_output=True,text=True)
            self.assertNotEqual(0,result.returncode);self.assertFalse(invalid_out.exists())

    def test_documents_identify_searched_path_and_its_limits(self):
        from pypdf import PdfReader
        root=Path(__file__).resolve().parent.parent
        text=(root/'MANUAL.md').read_text()
        self.assertIn('--auto --bead-width MM --depth MM',text)
        self.assertIn('solid infill',text.lower())
        self.assertIn('enable 3D COIN Versuch',text)
        self.assertIn('if the search fails or is cancelled',text)
        for name in ('RANGE.pdf','MANUAL.pdf'):
            with self.subTest(name=name):
                pdf='\n'.join(p.extract_text() or '' for p in PdfReader(root/'docs'/'handbuecher'/name).pages)
                self.assertIn('r2_coin_top_slot.py',pdf)
                self.assertIn('--auto',pdf)

    def test_fixed_hop_model_is_explicit_and_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);out=Path(d)/'hop.gcode'
            count=make_manual_top_slot(src,out,(105,116,3.5),(130,120,4.2),
                                       clearance=.2,zhop=.4,z_max=250)
            self.assertGreater(count,0);self.assertIn('Z-hop model 0.4',out.read_text())


if __name__=='__main__':
    unittest.main()
