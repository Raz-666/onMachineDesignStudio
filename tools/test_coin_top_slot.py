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
            self.assertTrue(text.rstrip().splitlines()[-1].startswith('PRINT_END'))
            self.assertEqual('same',gcode_meta.finalize(str(out),force_generated=True))
            kw=dict(initial_retract=0,paired_r2_retract=True,r2_zhop_disabled=True)
            old=reconstruct_deposition(self.body(src),**kw)
            new=reconstruct_deposition(self.body(out),**kw)
            for role in ('WALL-OUTER','WALL-INNER','SUPPORT','SURFACE-BOTTOM'):
                self.assertEqual([(s['start'],s['end'],s['e']) for s in old if s['role']==role],
                                 [(s['start'],s['end'],s['e']) for s in new if s['role']==role])
            self.assertLess(sum(s['e'] for s in new),sum(s['e'] for s in old))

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

    def test_fixed_hop_model_is_explicit_and_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            src=self.make_range(d);out=Path(d)/'hop.gcode'
            count=make_manual_top_slot(src,out,(105,116,3.5),(130,120,4.2),
                                       clearance=.2,zhop=.4,z_max=250)
            self.assertGreater(count,0);self.assertIn('Z-hop model 0.4',out.read_text())


if __name__=='__main__':
    unittest.main()
