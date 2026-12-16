#!/usr/bin/env python3
"""Offline tests of shutdown evidence and the actual generated-list watcher block."""
import ast
from copy import deepcopy
import io
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import r2_postproc as pp

tree = ast.parse(Path(pp.__file__).read_text())
watch = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
tries = [n for n in ast.walk(watch) if isinstance(n, ast.Try) and any(
    isinstance(x, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_gfe146' for t in x.targets)
    for x in ast.walk(n))]
block = min(tries, key=lambda n: n.end_lineno - n.lineno)
code = compile(ast.fix_missing_locations(ast.Module(body=[deepcopy(block)], type_ignores=[])), '<actual watcher list>', 'exec')

class Skip(Exception): pass

class GeneratedList(unittest.TestCase):
    def test_short_names_are_discoverable_and_restricted_by_folder(self):
        valid=['Scale/part-S100B.gcode','Stencil/photo-Stencil1B.gcode',
               'Collage/photo-Collage2.gcode','Toolchain/part-Chain2B-T45.gcode',
               'Blocks/part-BlkX3Y3Z3.gcode','Range/part-R2to8.gcode',
               'Litho/photo-LithoB.gcode','Litho/photo-Stamp.gcode',
               'Litho/photo-Handle.gcode','ColorPic/photo-ColorPicB.gcode']
        for rel in valid:self.assertTrue(pp._is_new_gen_path(rel),rel)
        for rel in ('Other/part-S100.gcode','Scale/part.gcode','Scale/sub/part-S100.gcode',
                    'Scale/part-S100.obj.gcode','Stencil/part-Stencil5.gcode'):
            self.assertFalse(pp._is_new_gen_path(rel),rel)
        from r2_output_names import b_suffix,insert_marker
        self.assertEqual('photo-Stencil1B.gcode',b_suffix('photo-Stencil1.gcode'))
        self.assertEqual('part-ChainB-T45.gcode',b_suffix('part-Chain-T45.gcode'))
        self.assertEqual('photo-ColorPicB.gcode',b_suffix('photo-ColorPic.gcode'))
        self.assertEqual('photo-T45-StampB',insert_marker('photo-StampB','T45'))
        self.assertEqual(64,len(pp._image_output_stem('a'*240)))
        self.assertNotIn('..',pp._image_output_stem('aa..bb'))
        self.assertEqual('photo-S100-Stencil1',insert_marker('photo-Stencil1','S100'))

    def test_restart_retry_unknown_idle_and_paths(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root/'Frames').mkdir()
            (root/'Frames'/'V01_Frame.gcode').write_text('; frame')
            (root/'Frames'/'V02_bad;M112.gcode').write_text('; danger')
            (root/'Frames'/'V03_link.gcode').symlink_to('missing')
            (root/'Stencil').mkdir()
            (root/'Stencil'/'photo-Stencil1.gcode').write_text('; stencil')
            (root/'Scale').symlink_to(root/'Stencil',target_is_directory=True)
            clock = [100.]; remote = [[]]; calls = []; idle = [True]; fail = [False]; query = [True]
            def status(**kw):
                if not query[0]: raise OSError('offline')
                return {'gcode_macro _SDM': {'gen_files': remote[0]}}
            def send(script, **kw):
                calls.append(script)
                if fail[0]: return False
                line = next(x for x in script.splitlines() if 'VARIABLE=gen_files' in x)
                remote[0] = ast.literal_eval(line.split('VALUE="', 1)[1][:-1])
                return True
            env = dict(os=os, time=SimpleNamespace(time=lambda:clock[0], monotonic=lambda:clock[0]),
                       directory=d, GEN_FOLDER_NAMES=['Frames','Scale','Stencil','Toolchain','Blocks'], _is_gen_name=pp._is_gen_name,
                       _is_new_gen_path=pp._is_new_gen_path, _strict_plate_output_dirs=pp._strict_plate_output_dirs,
                       _gen_file_safe_path=pp._gen_file_safe_path, _SkipPush215=Skip,
                       _printer_idle_strict=lambda:idle[0], SD_BROWSER_ON=False,
                       _gen_file_mirror_mismatch=pp._gen_file_mirror_mismatch,
                       _moonraker_gcode=send, gen_files_pushed=[''],gen_files_last_check=[0.],
                       sd_tree_pushed=[None],sd_view_pushed=[None],sd_cur_pushed=[None],
                       sd_gen_n=[0], mirror_fail246c=[0,0])
            with mock.patch.object(pp, '_moonraker_status', side_effect=status):
                exec(code, env)
                self.assertEqual(set(remote[0]), {'Frames/V01_Frame.gcode','Stencil/photo-Stencil1.gcode'})
                self.assertEqual(len(calls), 1)
                # Klipper restarts but the watcher remains alive; busy blocks I/O.
                remote[0] = []; idle[0] = False; clock[0] = 140.; exec(code, env)
                self.assertEqual(len(calls), 1)
                idle[0] = True; query[0] = False; exec(code, env)
                self.assertEqual(len(calls), 1)  # unknown is not empty
                query[0] = True; clock[0] = 171.; fail[0] = True; exec(code, env)
                self.assertEqual(len(calls), 2); self.assertIsNone(env['gen_files_pushed'][0])
                fail[0] = False; clock[0] = 176.; exec(code, env)
                self.assertEqual(set(remote[0]), {'Frames/V01_Frame.gcode','Stencil/photo-Stencil1.gcode'}); self.assertEqual(len(calls), 3)
                clock[0] = 210.; exec(code, env); self.assertEqual(len(calls), 3)

class CrashSnapshot(unittest.TestCase):
    def test_raw_and_comment_only_copy_collision_and_retention(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); source=base/'printer_data/logs/klippy.log';source.parent.mkdir(parents=True)
            evidence=b'M112\nG28\rG1 X9\x00\xff\n'+b'x'*10000+b'\n'
            source.write_bytes(evidence); root=base/'gcodes'; root.mkdir(); arch=root/'crash_archive'; arch.mkdir()
            # Must not replace pre-existing path, including the companion.
            (arch/'mcu-20261213-111111.log.gcode').write_text('foreign')
            real_expand=os.path.expanduser
            with mock.patch.object(pp.os.path, 'expanduser', side_effect=lambda p: str(base)+p[1:] if p.startswith('~/') else real_expand(p)), \
                 mock.patch.object(pp.time, 'strftime', return_value='mcu-20261213-111111'), \
                 mock.patch('sys.stdout', new_callable=io.StringIO):
                for _ in range(9): pp._recovery_archive(str(root))
            raw=list(arch.glob('*.log')); views=[x for x in arch.glob('*.gcode') if x.name != 'mcu-20261213-111111.log.gcode']
            self.assertEqual((len(raw),len(views)),(7,7))
            self.assertEqual((arch/'mcu-20261213-111111.log.gcode').read_text(),'foreign')
            for f in raw:self.assertEqual(f.read_bytes(), evidence)
            for f in views:
                lines=f.read_bytes().splitlines()
                self.assertTrue(all(x.startswith(b'; ') for x in lines))
                self.assertNotIn(b'\r',f.read_bytes());self.assertNotIn(b'\x00',f.read_bytes())

    def test_failed_download_copy_retains_raw_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d); source = base/'printer_data/logs/klippy.log'
            source.parent.mkdir(parents=True); source.write_text('evidence\n')
            root=base/'gcodes'; root.mkdir(); real_expand=os.path.expanduser
            real_link=os.link
            def link(src, dst):
                if dst.endswith('.gcode'): raise OSError('simulated failure')
                return real_link(src, dst)
            with mock.patch.object(pp.os.path, 'expanduser', side_effect=lambda p: str(base)+p[1:] if p.startswith('~/') else real_expand(p)), \
                 mock.patch.object(pp.os, 'link', side_effect=link), \
                 mock.patch('sys.stdout', new_callable=io.StringIO) as output:
                pp._recovery_archive(str(root))
            arch=root/'crash_archive'
            self.assertIn('download copy failed', output.getvalue())
            self.assertEqual([p.read_text() for p in arch.glob('*.log')], ['evidence\n'])
            self.assertEqual(list(arch.glob('*.gcode')), [])
            self.assertEqual(list(arch.glob('.r2-crash-*')), [])

if __name__ == '__main__': unittest.main(verbosity=2)
