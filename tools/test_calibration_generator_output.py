"""No-clobber direct calibration generator publication and name histories."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
import r2_output_names as names


def make_csv(directory):
    rows = ['freq,psd_x,psd_y,psd_z,psd_xyz,shapers:,zv(60.8),mzv(63.8),ei(56.2),2hump_ei(50.4),3hump_ei(52.6)']
    for i in range(1,120):
        f=1.6*i
        v=(1/(1+((f-63)/1.8)**2)**4+.02)/(f+.1)
        rows.append('%.1f,%.5e,%.5e,%.5e,%.5e,,0.998,0.997,0.981,0.905,0.823' % (f,v,v*.5,v*.2,v*1.7))
    (Path(directory)/'calibration_data_x_20260929_120000.csv').write_text('\n'.join(rows)+'\n')


class CalibrationGeneratorOutput(unittest.TestCase):
    def test_all_direct_generators_names_content_and_repeats(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);tower=root/'Towers';plot=root/'Plot';tower.mkdir();plot.mkdir();make_csv(root)
            cases=[('Towers','Bridge',lambda:pp.make_bridge(out_dir=str(tower),h_long=15,h_short=3)),
                   ('Towers','Resonance',lambda:pp.make_resonance(axes=['x'],mode='print',out_dir=str(tower),csv_dirs=[d])),
                   ('Towers','ResonancePlot',lambda:pp.make_resonance(axes=['x'],mode='plot',out_dir=str(tower),csv_dirs=[d])),
                   ('Plot','Plot',lambda:pp.make_plot_cal(out_dir=str(plot)))]
            for folder,marker,make in cases:
                with self.subTest(marker=marker):
                    path,info=make();path=Path(path[0] if isinstance(path,list) else path)
                    before=path.read_bytes();self.assertEqual(path.name,info['file'])
                    self.assertEqual(marker,names.split_stem(path.name)[1][0])
                    self.assertTrue(pp._is_new_gen_path(folder+'/'+path.name))
                    second,info2=make();second=Path(second[0] if isinstance(second,list) else second)
                    self.assertEqual(marker+'B',names.split_stem(second.name)[1][0])
                    self.assertEqual(before,path.read_bytes());self.assertEqual(second.name,info2['file'])
                    if marker in ('Plot','ResonancePlot'):self.assertIn(b'_PLOT_START',before)
                    else:self.assertIn(b'LAYER_MARK',before)
                    derived=names.insert_marker(path.name,'T15')
                    self.assertEqual(['T15',marker],names.split_stem(derived)[1])
            self.assertFalse(list(root.rglob('.r2generator-build-*')))

    def test_two_axis_direct_print_does_not_overlap_on_small_bed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);make_csv(root)
            x=next(root.glob('*.csv'));(root/x.name.replace('_x_','_y_')).write_bytes(x.read_bytes())
            paths,info=pp.make_resonance(axes=['x','y'],mode='print',bed=(0,0,220,220),csv_dirs=[d],out_dir=d)
            self.assertEqual(2,len(paths));self.assertEqual({'x','y'},set(info['axes']))
            for path,axis in zip(paths,('X','Y')):
                text=Path(path).read_text();self.assertIn('NAME=RESONANCE_'+axis,text)
                other='Y' if axis=='X' else 'X';self.assertNotIn('NAME=RESONANCE_'+other,text)
                from r2_preview_data import is_preview
                self.assertTrue(is_preview(path+'.png.gcode'))

    def test_errors_never_publish_and_cleanup_private_files(self):
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d); original=dest/'160mm30pct-Bridge.gcode';original.write_bytes(b'keep')
            def fail(path):
                Path(path+'.tmp').write_text('partial');raise OSError('postprocess failure')
            with patch.object(pp,'process',side_effect=fail):
                with self.assertRaisesRegex(OSError,'postprocess failure'):
                    pp.make_bridge(out_dir=d,h_long=15,h_short=3)
            with patch('r2_output_group.os.link',side_effect=OSError('publication failure')):
                with self.assertRaisesRegex(OSError,'publication failure'):pp.make_plot_cal(out_dir=d)
            self.assertEqual([original],list(dest.iterdir()));self.assertEqual(b'keep',original.read_bytes())

    def test_parallel_plot_cal_and_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Calibration-Plot.gcode').symlink_to('missing')
            with ThreadPoolExecutor(max_workers=3) as pool:
                paths=list(pool.map(lambda _:pp.make_plot_cal(out_dir=d)[0],range(3)))
            self.assertEqual({'PlotB','PlotBB','PlotBBB'}, {names.split_stem(p)[1][0] for p in paths})
            self.assertTrue((root/'Calibration-Plot.gcode').is_symlink())
            self.assertFalse(list(root.glob('.r2generator-build-*')))

if __name__=='__main__':unittest.main()
