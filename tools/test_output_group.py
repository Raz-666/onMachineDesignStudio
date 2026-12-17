"""Fault injection for multi-output publishing, including real Cake path."""
import errno
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_cake
import r2_output_group


class GroupPublication(unittest.TestCase):
    def test_failed_second_link_rolls_back_first_without_clobbering_competitor(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a, b, x, y = [d / p for p in ('a.tmp', 'b.tmp', 'a.gcode', 'b.gcode')]
            a.write_text('ours A'); b.write_text('ours B'); y.write_text('theirs')
            with self.assertRaises(FileExistsError):
                r2_output_group.publish_group([(str(a), str(x)), (str(b), str(y))])
            self.assertFalse(x.exists()); self.assertEqual('theirs', y.read_text())
            self.assertEqual('ours A', a.read_text())

    def test_coherent_collision_retries_every_plate_together(self):
        from r2_output_names import b_suffix
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a,b = d/'a.tmp',d/'b.tmp'
            a.write_text('a');b.write_text('b')
            (d/'Part-Frame2.gcode').write_text('old second plate')
            pairs=[(str(a),str(d/'Part-Frame1.gcode')),(str(b),str(d/'Part-Frame2.gcode'))]
            outputs=r2_output_group.publish_group(pairs,collision=lambda p:str(d/b_suffix(Path(p).name)),coherent=True)
            self.assertEqual(['Part-Frame1B.gcode','Part-Frame2B.gcode'],[Path(p).name for p in outputs])
            self.assertFalse((d/'Part-Frame1.gcode').exists())
            self.assertEqual('old second plate',(d/'Part-Frame2.gcode').read_text())

    def test_coherent_cancel_rolls_back_linked_plate(self):
        class Cancel(Exception): pass
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);a,b=d/'a.tmp',d/'b.tmp';a.write_text('a');b.write_text('b')
            ticks=[]
            def stop():
                ticks.append(1)
                if len(ticks)==2:raise Cancel()
            with self.assertRaises(Cancel):
                r2_output_group.publish_group([(str(a),str(d/'a.gcode')),(str(b),str(d/'b.gcode'))],
                                              collision=lambda p:p+'B',tick=stop,coherent=True)
            self.assertFalse(list(d.glob('*.gcode')))

    def test_replaced_first_output_is_not_removed_on_failure(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a, b, x, y = [d / p for p in ('a.tmp', 'b.tmp', 'a.gcode', 'b.gcode')]
            a.write_text('ours A'); b.write_text('ours B')
            real_link = os.link
            def competing(src, dst, **kwargs):
                if dst == str(y):
                    x.unlink(); x.write_text('replacement')
                    raise OSError(errno.EIO, 'failure')
                return real_link(src, dst, **kwargs)
            with patch.object(r2_output_group.os, 'link', side_effect=competing):
                with self.assertRaises(OSError):
                    r2_output_group.publish_group([(str(a), str(x)), (str(b), str(y))])
            self.assertEqual('replacement', x.read_text()); self.assertFalse(y.exists())

    def test_cake_later_finalization_cancel_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / 'part.gcode'
            src.write_text('G90\nM83\n' + ''.join(
                'G0 X90 Y90 Z%.3f\nG1 X130 Y90 E1 F1800\n' % (.2 + .2*i)
                for i in range(20)))
            actual = r2_cake._finalize_atomic
            counter = [0]
            class Cancel(Exception): pass
            def finalize(*args, **kwargs):
                counter[0] += 1
                if counter[0] == 2: raise Cancel()
                return actual(*args, **kwargs)
            with patch.object(r2_cake, '_finalize_atomic', side_effect=finalize):
                with self.assertRaises(Cancel):
                    r2_cake.cut_cake(str(src), out_dir=d, z_offset=2)
            self.assertEqual([src], list(Path(d).iterdir()))

    def test_mold_real_multi_part_link_failure_cleans_all_staging(self):
        import r2_postproc as pp
        from r270_mold_check import write_shape
        with tempfile.TemporaryDirectory() as d:
            src = write_shape(d, 'cylinder.gcode', lambda z: 12.0, n_lay=20)
            out = Path(d) / 'out'; out.mkdir()
            real_link = os.link
            counter = [0]
            def fail_second(a, b, **kwargs):
                counter[0] += 1
                if counter[0] == 2: raise OSError(errno.ENOSPC, 'simulated')
                return real_link(a, b, **kwargs)
            with patch.object(r2_output_group.os, 'link', side_effect=fail_second):
                with self.assertRaises(OSError):
                    pp.make_mold(src, layout='FLAT', part='BOTH', out_dir=str(out))
            self.assertEqual(2, counter[0])
            self.assertEqual([], list(out.iterdir()))

    def test_cake_link_failure_rolls_back_and_cleans_staging(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / 'part.gcode'
            src.write_text('G90\nM83\n' + ''.join(
                'G0 X90 Y90 Z%.3f\nG1 X130 Y90 E1 F1800\n' % (.2 + .2*i)
                for i in range(20)))
            real_link = os.link
            counter = [0]
            def fail_second(a, b, **kwargs):
                counter[0] += 1
                if counter[0] == 2: raise OSError(errno.ENOSPC, 'simulated')
                return real_link(a, b, **kwargs)
            with patch.object(r2_output_group.os, 'link', side_effect=fail_second):
                with self.assertRaises(OSError):
                    r2_cake.cut_cake(str(src), out_dir=d, z_offset=2)
            self.assertEqual([src], list(Path(d).iterdir()))


if __name__ == '__main__': unittest.main()

class GroupRollbackIdentity(unittest.TestCase):
    def test_coherent_competitor_replacement_does_not_retry_suffix(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);a=root/'a.tmp';b=root/'b.tmp'
            a.write_text('a');b.write_text('b')
            first=root/'a.gcode';second=root/'b.gcode'
            link=os.link;calls=[]
            def race(src,dst,**kwargs):
                calls.append(str(dst))
                if str(dst)==str(second):
                    first.unlink();first.write_text('other writer')
                    raise FileExistsError('concurrent second file')
                return link(src,dst,**kwargs)
            with patch.object(r2_output_group.os,'link',side_effect=race):
                with self.assertRaisesRegex(OSError,'rollback incomplete'):
                    r2_output_group.publish_group([(str(a),str(first)),(str(b),str(second))],
                                                  collision=lambda p:p+'B',coherent=True)
            self.assertEqual('other writer',first.read_text())
            self.assertEqual([str(first),str(second)],calls)
            self.assertFalse(Path(str(first)+'B').exists())

    def test_missing_private_file_with_surviving_link_reports_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);a=root/'a.tmp';b=root/'b.tmp';a.write_text('a');b.write_text('b')
            first=root/'a.gcode';second=root/'b.gcode';link=os.link
            def race(src,dst,**kwargs):
                if str(dst)==str(second):
                    a.unlink();raise OSError(errno.ENOSPC,'disk full')
                return link(src,dst,**kwargs)
            with patch.object(r2_output_group.os,'link',side_effect=race):
                with self.assertRaisesRegex(OSError,'rollback incomplete'):
                    r2_output_group.publish_group([(str(a),str(first)),(str(b),str(second))])
            self.assertEqual('a',first.read_text())
