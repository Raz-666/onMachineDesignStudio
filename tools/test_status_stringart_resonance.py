"""Status output, photo source revision and resonance CSV consistency."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
import tempfile
import unittest
from PIL import Image
import r2_postproc as pp
import r2_output_names as names
from test_calibration_generator_output import make_csv

class CombinedOutputTests(unittest.TestCase):
    def test_status_plot_collision_history_and_parallel(self):
        with tempfile.TemporaryDirectory() as d, patch.object(pp,'_moonraker_status',return_value={}):
            root=Path(d);target=root/'R2-StatusPlot.gcode';target.symlink_to('missing')
            with ThreadPoolExecutor(max_workers=2) as pool:
                paths=list(pool.map(lambda _:pp.make_status_plot(out=str(target))[0],range(2)))
            self.assertEqual({'R2-StatusPlotB.gcode','R2-StatusPlotBB.gcode'},{Path(x).name for x in paths})
            self.assertTrue(target.is_symlink())
            self.assertTrue(pp._is_new_gen_path('Plot/'+Path(paths[0]).name))
            self.assertEqual(['T15',names.split_stem(paths[0])[1][0]],names.split_stem(names.insert_marker(Path(paths[0]).name,'T15'))[1])
            self.assertFalse(list(root.glob('.r2status-build-*')))

    def test_status_preview_collision_moves_the_whole_pair(self):
        from r2_preview_data import is_preview
        with tempfile.TemporaryDirectory() as d, patch.object(pp,'_moonraker_status',return_value={}):
            root=Path(d); target=root/'R2-StatusPlot.gcode'
            occupied=root/'R2-StatusPlot.gcode.png.gcode'; occupied.write_bytes(b'user data')
            path=Path(pp.make_status_plot(out=str(target))[0])
            self.assertEqual('R2-StatusPlotB.gcode',path.name)
            self.assertTrue(is_preview(str(path)+'.png.gcode'))
            self.assertEqual(b'user data',occupied.read_bytes())
            self.assertFalse(target.exists())

    def test_resonance_print_and_plot_have_real_preview(self):
        from r2_preview_data import is_preview
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); make_csv(root)
            for mode in ('print','plot'):
                paths,_=pp.make_resonance(axes=['x'],mode=mode,csv_dirs=[d],out_dir=d)
                self.assertTrue(is_preview(paths[0]+'.png.gcode'))

    def test_status_failure_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as d, patch.object(pp,'_moonraker_status',return_value={}):
            root=Path(d);target=root/'R2-StatusPlot.gcode';target.write_bytes(b'original')
            def fail(path,*args,**kwargs):
                Path(path).write_text('partial');raise OSError('plot failed')
            with patch.object(pp,'_plot_write',side_effect=fail):
                with self.assertRaisesRegex(OSError,'plot failed'):pp.make_status_plot(out=str(target))
            self.assertEqual(b'original',target.read_bytes());self.assertEqual([target],list(root.iterdir()))

    def test_stringart_rejects_image_change_before_publish(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);src=root/'photo.png';Image.new('RGB',(16,16),(100,110,120)).save(src)
            normalize=pp._gen_normalize_speeds
            def mutate(path):
                normalize(path)
                with src.open('ab') as f:f.write(b'changed')
            with patch.object(pp,'_gen_normalize_speeds',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'image changed during'):
                    pp.make_string_art(src=str(src),pattern='PHOTO',diameter=60,anchors=24,lines=50,grid=24,n_cand=10,out_dir=d)
            self.assertEqual([src],list(root.iterdir()))

    def test_stringart_spiral_ignores_irrelevant_source(self):
        with tempfile.TemporaryDirectory() as d:
            path,info=pp.make_string_art(src='missing.png',pattern='SPIRAL',diameter=60,anchors=24,lines=50,out_dir=d)
            self.assertTrue(Path(path).is_file());self.assertEqual(Path(path).name,info['file'])

    def test_resonance_detects_change_during_parse(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);make_csv(root);csv=next(root.glob('*.csv'));parse=pp._parse_resonance_csv
            def mutate(path):
                result=parse(path)
                with csv.open('a') as f:f.write('# changed\n')
                return result
            with patch.object(pp,'_parse_resonance_csv',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'CSV changed while reading'):
                    pp.make_resonance(axes=['x'],csv_dirs=[d],out_dir=d)
            self.assertEqual([csv],list(root.iterdir()))

if __name__=='__main__':unittest.main()
