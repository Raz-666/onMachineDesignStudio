"""Bounded, on-demand display navigation for nested generated files."""
import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import r2_queue_intake as intake
from test_release43_flow_sd import Rig


class Done(BaseException): pass
class OnceQueue:
    def __init__(self): self.items=[]
    def put_nowait(self,item): self.items.append(item)
    def get(self):
        if not self.items: raise Done()
        return self.items.pop(0)
    def task_done(self): pass


class OutputBrowser(unittest.TestCase):
    def test_long_plate_labels_keep_suffix_and_original_selection(self):
        import re
        from jinja2 import Environment
        env = Environment(variable_start_string='{', variable_end_string='}')
        source = (Path(__file__).resolve().parents[1] / 'menus/lcd_menues.cfg').read_text(encoding='utf-8')
        names = ['Rect102x152-FrameP10x151.gcode', 'Rect102x152-FrameP10x152.gcode']
        ui = {'browse_rows': [['F', n] for n in names],
              'gen_files': ['Frame/' + n for n in names]}
        for kind, count in (('browse __row', 8), ('gen __s', 20)):
            labels = []
            for i in range(count):
                part = source.split('[menu __main __sdcard __%s%d]' % (kind, i), 1)[1].split('\n[', 1)[0]
                name = re.search(r'^name: (.+)$', part, re.M).group(1)
                if kind.startswith('browse'):
                    ui['browse_rows'] = [['F', names[i % 2]] for _ in range(i + 1)]
                    self.assertIn('GEN_BROWSE ACTION=open SLOT=%d' % i, part)
                else:
                    ui['gen_files'] = ['Frame/' + names[i % 2] for _ in range(i + 1)]
                    self.assertIn('SDCARD_PRINT_FILE FILENAME=', part)
                rendered = env.from_string(name).render(printer={'gcode_macro _SDM': ui})
                self.assertLessEqual(len(rendered), 16)
                self.assertIn('~', rendered)
                labels.append(rendered.split(' ', 1)[-1] if kind.startswith('gen') else rendered)
            self.assertNotEqual(labels[0], labels[1])
        # Long folder labels retain the directory indicator; short names stay legible.
        part = source.split('[menu __main __sdcard __browse __row0]', 1)[1].split('\n[', 1)[0]
        name = re.search(r'^name: (.+)$', part, re.M).group(1)
        for row, expected in ((['D', 'Frame'], '> Frame'), (['F', 'cube.gcode'], 'cube')):
            ui['browse_rows'] = [row]
            self.assertEqual(expected, env.from_string(name).render(printer={'gcode_macro _SDM': ui}))

    def test_keyset_pages_large_folder_no_gaps_or_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); folder=root/'Bricks';folder.mkdir()
            for i in range(315): (folder/('Plate%04d.gcode'%i)).write_text('G1 X1\n')
            (folder/'Dir').mkdir();(folder/'.private').mkdir()
            (folder/'fake.obj.gcode').write_text('not a print')
            (folder/'UPPER.GCODE').write_text('unsupported extension in pinned Klipper')
            (folder/'evil;name.gcode').write_text('bad')
            (folder/'link.gcode').symlink_to(folder/'Plate0000.gcode')
            seen=[];cursor='';page=0
            while True:
                rows,prev,nxt=intake.output_browser_page(d,'Bricks',cursor,'next')
                self.assertEqual(page>0,prev);seen.extend(tuple(x) for x in rows)
                if not nxt:break
                cursor=rows[-1][0]+':'+rows[-1][1];page+=1
            self.assertEqual(316,len(seen));self.assertEqual(316,len(set(seen)))
            self.assertEqual(('D','Dir'),seen[0]);self.assertEqual(('F','Plate0314.gcode'),seen[-1])
            cursor=seen[-8][0]+':'+seen[-8][1]
            rows,prev,nxt=intake.output_browser_page(d,'Bricks',cursor,'prev')
            self.assertEqual(seen[-16:-8],[tuple(x) for x in rows]);self.assertTrue(prev and nxt)

    def test_deep_plate_and_no_symlink_or_path_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);relative='Bricks/Teileplan-'+'a'*32+'/Platte-00001/Bricks/OriginalGcode-V0001'
            folder=root/relative;folder.mkdir(parents=True)
            (folder/'V0001_Bricks_C4_P1.gcode').write_text('G1 X2\n')
            rows,prev,nxt=intake.output_browser_page(d,relative)
            self.assertEqual([['F','V0001_Bricks_C4_P1.gcode']],rows)
            (root/'elsewhere').symlink_to(folder,target_is_directory=True)
            for bad in ('../etc','Bricks/../etc','/etc','elsewhere'):
                with self.subTest(bad=bad),self.assertRaises((ValueError,OSError)):intake.output_browser_page(d,bad)
            with self.assertRaises(ValueError):intake.output_browser_page(d,relative,'F:bad;name','next')

    def test_parent_replaced_by_symlink_cannot_redirect_open_directory(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
            root=Path(d); folder=root/'Bricks';folder.mkdir();(folder/'real.gcode').write_text('G1 X1')
            (Path(outside)/'secret.gcode').write_text('G1 X2')
            real_open=os.open
            def replace_before_open(path, flags, *args, **kwargs):
                if path == 'Bricks' and kwargs.get('dir_fd') is not None:
                    folder.rename(root/'renamed')
                    folder.symlink_to(outside, target_is_directory=True)
                return real_open(path, flags, *args, **kwargs)
            with patch.object(intake.os,'open',side_effect=replace_before_open):
                with self.assertRaises(OSError): intake.output_browser_page(d,'Bricks')

    def test_open_folder_stays_pinned_during_concurrent_replacement(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
            root=Path(d); folder=root/'Bricks';folder.mkdir();(folder/'real.gcode').write_text('G1 X1')
            (Path(outside)/'secret.gcode').write_text('G1 X2')
            real_scandir=os.scandir
            def replace_before_scan(fd):
                folder.rename(root/'renamed')
                folder.symlink_to(outside,target_is_directory=True)
                return real_scandir(fd)
            with patch.object(intake.os,'scandir',side_effect=replace_before_scan):
                rows,_,_=intake.output_browser_page(d,'Bricks')
            self.assertEqual([['F','real.gcode']],rows)

    def test_descriptor_closed_on_scan_and_open_error(self):
        with tempfile.TemporaryDirectory() as d:
            before=set(os.listdir('/proc/self/fd'))
            for _ in range(10):
                with self.assertRaises(OSError): intake.output_browser_page(d,'missing')
                with patch.object(intake.os,'scandir',side_effect=OSError('injected')):
                    with self.assertRaises(OSError): intake.output_browser_page(d)
            self.assertEqual(before,set(os.listdir('/proc/self/fd')))

    def test_entry_limit_is_explicit_not_a_silent_partial_page(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(4): (Path(d)/('file%d.gcode'%i)).write_text('G1 X1\n')
            with patch.object(intake,'_BROWSE_LIMIT',3):
                with self.assertRaisesRegex(ValueError,'entry limit'):intake.output_browser_page(d)

    def test_actual_macro_and_worker_open_page_then_explicit_selection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Bricks').mkdir();(root/'Bricks'/'Plate.gcode').write_text('G1 X2\n')
            rig=Rig(root);service=object.__new__(intake.QueueIntake)
            service.root=d;service.pending=OnceQueue();service.gcode=rig.g
            service.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0))
            for name in ('GEN_BROWSE','_GEN_BROWSE_APPLY','_GEN_BROWSE_ERROR'):
                rig.register(name,lambda c,n=name:rig.render(n,c),extended=True)
            rig.register('_GEN_BROWSE_PAGE',service.cmd_browse_page,extended=True)
            selected=[];rig.register('SDCARD_PRINT_FILE',lambda c:selected.append(c.get('FILENAME')),extended=True)
            def drain():
                with patch.object(intake.os,'nice'):
                    with self.assertRaises(Done):service.worker()
            ui=rig.p['gcode_macro _SDM']
            rig.cmd('GEN_BROWSE ACTION=home');self.assertTrue(ui['browse_busy']);drain()
            self.assertFalse(ui['browse_busy']);self.assertEqual([['D','Bricks']],ui['browse_rows']);self.assertEqual([],selected)
            rig.cmd('GEN_BROWSE ACTION=open SLOT=0');drain()
            self.assertEqual('Bricks',ui['browse_path']);self.assertEqual([['F','Plate.gcode']],ui['browse_rows'])
            self.assertEqual([],selected)
            rig.cmd('GEN_BROWSE ACTION=open SLOT=0');self.assertEqual(['Bricks/Plate.gcode'],selected)
            # Old async callback cannot replace a newer page.
            rev=ui['browse_rev'];rig.cmd('_GEN_BROWSE_APPLY REV=%d PATH=Bricks PREV=0 NEXT=0 ROWS=\'[]\''%(rev-1))
            self.assertEqual([['F','Plate.gcode']],ui['browse_rows'])
            rig.cmd('GEN_BROWSE ACTION=up');drain();self.assertEqual('',ui['browse_path'])

    def test_real_held_reader_is_unchanged_until_explicit_file_press(self):
        from test_held_workflow import HeldWorkflow
        with tempfile.TemporaryDirectory() as d:
            rig=HeldWorkflow().rig(d)
            # Rig owns a reader; close it explicitly because this helper is not
            # attached to the current unittest instance's cleanup list.
            service=object.__new__(intake.QueueIntake);service.root=d
            service.pending=OnceQueue();service.gcode=rig.g
            service.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0))
            for name in ('GEN_BROWSE','_GEN_BROWSE_APPLY','_GEN_BROWSE_ERROR'):
                rig.register(name,lambda c,n=name:rig.render(n,c),extended=True)
            rig.register('_GEN_BROWSE_PAGE',service.cmd_browse_page,extended=True)
            def drain():
                with patch.object(intake.os,'nice'):
                    with self.assertRaises(Done):service.worker()
            try:
                rig.cmd('GEN_BROWSE ACTION=home');drain()
                ui=rig.p['gcode_macro _SDM'];slot=ui['browse_rows'].index(['D','Scale'])
                self.assertEqual('old.gcode',Path(rig.sd.current_file.name).name)
                rig.cmd('GEN_BROWSE ACTION=open SLOT=%d'%slot);drain()
                self.assertEqual('old.gcode',Path(rig.sd.current_file.name).name)
                rig.cmd('GEN_BROWSE ACTION=open SLOT=0')
                self.assertEqual('new.gcode',Path(rig.sd.current_file.name).name)
                self.assertEqual(0,rig.sd.file_position)
                self.assertEqual('waiting',rig.p['gcode_macro _STATE']['mode'])
                self.assertEqual([],rig.moves)
            finally:
                if rig.sd.current_file:rig.sd.current_file.close()

    def test_full_intake_releases_busy_flag_without_reentering_mutex(self):
        import queue
        with tempfile.TemporaryDirectory() as d:
            rig=Rig(d);service=object.__new__(intake.QueueIntake);service.root=d
            service.pending=queue.Queue(maxsize=1);service.pending.put_nowait('occupied')
            service.gcode=rig.g
            for name in ('GEN_BROWSE','_GEN_BROWSE_ERROR'):
                rig.register(name,lambda c,n=name:rig.render(n,c),extended=True)
            rig.register('_GEN_BROWSE_PAGE',service.cmd_browse_page,extended=True)
            with patch.object(rig.g,'run_script',side_effect=AssertionError('would reacquire gcode mutex')):
                rig.g.run_script_from_command('GEN_BROWSE ACTION=home')
            self.assertFalse(rig.p['gcode_macro _SDM']['browse_busy'])

    def test_lost_folder_reports_failure_and_allows_reload(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'gone').mkdir()
            rig=Rig(root);service=object.__new__(intake.QueueIntake)
            service.root=d;service.pending=OnceQueue();service.gcode=rig.g
            service.reactor=SimpleNamespace(register_async_callback=lambda fn:fn(0))
            for name in ('GEN_BROWSE','_GEN_BROWSE_APPLY','_GEN_BROWSE_ERROR'):
                rig.register(name,lambda c,n=name:rig.render(n,c),extended=True)
            rig.register('_GEN_BROWSE_PAGE',service.cmd_browse_page,extended=True)
            ui=rig.p['gcode_macro _SDM'];ui['browse_rows']=[['D','gone']]
            rig.cmd('GEN_BROWSE ACTION=open SLOT=0');(root/'gone').rmdir()
            with patch.object(intake.os,'nice'):
                with self.assertRaises(Done):service.worker()
            self.assertFalse(ui['browse_busy'])
            rig.cmd('GEN_BROWSE ACTION=home')
            self.assertTrue(ui['browse_busy'])


if __name__=='__main__':unittest.main()
