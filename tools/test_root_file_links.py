#!/usr/bin/env python3
"""File selection aliases: ownership, collisions and explicit limits."""
import contextlib
import fcntl
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from r2_root_links import LOCKFILE, MANIFEST, sync_root_links


class RootLinks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / 'gcodes'
        self.root.mkdir()

    def file(self, rel, contents='G1 X1\n'):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        return path

    def aliases(self):
        return {p.name: os.readlink(p) for p in self.root.iterdir() if p.is_symlink()}

    def test_real_and_user_links_never_overwritten_including_internal_and_dangling(self):
        self.file('folder/job.gcode')
        self.file('other/user.gcode')
        self.file('folder/real.gcode')
        self.file('real.gcode', 'my original')
        (self.root / 'job.gcode').symlink_to('other/user.gcode')
        (self.root / 'folder_job.gcode').symlink_to('missing-target.gcode')
        before = self.aliases()
        sync_root_links(self.root)
        aliases = self.aliases()
        for name, target in before.items():
            self.assertEqual(target, aliases[name])
        self.assertEqual('my original', (self.root / 'real.gcode').read_text())
        self.assertIn('folder/job.gcode', aliases.values())
        self.assertIn('folder/real.gcode', aliases.values())
        self.assertEqual(aliases, self.aliases())
        sync_root_links(self.root)
        self.assertEqual(aliases, self.aliases())

    def test_three_collisions_in_same_top_folder_have_stable_distinct_aliases(self):
        paths = [self.file(f'group/{i}/same.gcode', str(i)) for i in range(3)]
        sync_root_links(self.root)
        first = self.aliases()
        self.assertEqual({p.relative_to(self.root).as_posix() for p in paths}, set(first.values()))
        self.assertEqual(3, len(first))
        # Newer file does not silently steal a previously selected root name.
        new = self.file('group/new/same.gcode', 'new')
        os.utime(new, ns=(max(p.stat().st_mtime_ns for p in paths) + 10**9,) * 2)
        sync_root_links(self.root)
        after = self.aliases()
        for name, target in first.items():
            self.assertEqual(target, after[name])
        self.assertIn(new.relative_to(self.root).as_posix(), after.values())

    def test_case_insensitive_root_collisions_get_distinct_names(self):
        self.file('folder/Part.gcode')
        self.file('other/part.gcode')
        self.file('PART.gcode', 'user root file')
        sync_root_links(self.root)
        names = [p.name.casefold() for p in self.root.iterdir()]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual('user root file', (self.root / 'PART.gcode').read_text())
        self.assertEqual({'folder/Part.gcode', 'other/part.gcode'}, set(self.aliases().values()))

    def test_managed_stale_removed_but_legacy_and_changed_links_are_not(self):
        self.file('folder/managed.gcode')
        self.file('folder/legacy.gcode')
        (self.root / 'legacy.gcode').symlink_to('folder/legacy.gcode')
        sync_root_links(self.root)
        managed = self.root / 'managed.gcode'
        self.assertEqual('folder/managed.gcode', os.readlink(managed))
        (self.root / 'folder/managed.gcode').unlink()
        (self.root / 'folder/legacy.gcode').unlink()
        self.assertEqual(1, sync_root_links(self.root)[1])
        self.assertFalse(managed.is_symlink())
        self.assertTrue((self.root / 'legacy.gcode').is_symlink())
        self.file('folder/changed.gcode')
        sync_root_links(self.root)
        alias = self.root / 'changed.gcode'
        alias.unlink()
        alias.symlink_to('outside-user-target')
        (self.root / 'folder/changed.gcode').unlink()
        sync_root_links(self.root)
        self.assertEqual('outside-user-target', os.readlink(alias))

    def test_cap_depth_and_data_files_are_explicit(self):
        for n in range(4):
            self.file(f'folder/{n}.gcode')
        self.file('a/b/c/d/deep.gcode')
        self.file('folder/model.stl.gcode')
        first, second = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(first):
            sync_root_links(self.root, cap=2, max_depth=3)
        with contextlib.redirect_stdout(second):
            sync_root_links(self.root, cap=2, max_depth=3)
        self.assertIn('LCD list may be incomplete: 2 discovered file(s)', first.getvalue())
        self.assertIn('1 deeper folder(s) not scanned', first.getvalue())
        self.assertEqual('', second.getvalue())
        self.assertEqual(2, len(self.aliases()))
        self.assertTrue(all('deep' not in x and 'stl' not in x for x in self.aliases()))

    def test_klipper_extensions_and_uppercase_sources_are_reachable(self):
        paths = [self.file('folder/one.g'), self.file('folder/two.gco'),
                 self.file('folder/THREE.GCODE'), self.file('folder/four.GCO')]
        sync_root_links(self.root)
        aliases = self.aliases()
        self.assertEqual({p.relative_to(self.root).as_posix() for p in paths}, set(aliases.values()))
        self.assertTrue(all(name.endswith(('.g', '.gco', '.gcode')) for name in aliases))

    def test_bad_or_symlink_manifest_is_fail_closed(self):
        self.file('folder/file.gcode')
        manifest = self.root / MANIFEST
        manifest.write_text('{broken')
        with self.assertRaises(ValueError):
            sync_root_links(self.root)
        self.assertEqual({}, self.aliases())
        manifest.unlink()
        target = self.file('not-a-manifest.txt', 'keep')
        manifest.symlink_to(target)
        with self.assertRaises(ValueError):
            sync_root_links(self.root)
        self.assertEqual('keep', target.read_text())

    def test_partial_walk_never_deletes_managed_files(self):
        source = self.file('folder/file.gcode')
        sync_root_links(self.root)
        source.unlink()
        def incomplete(root, onerror, followlinks):
            onerror(PermissionError('inaccessible'))
            return iter([(str(root), [], [])])
        with patch('r2_root_links.os.walk', side_effect=incomplete):
            sync_root_links(self.root)
        self.assertTrue((self.root / 'file.gcode').is_symlink())

    def test_postprocessors_and_pinned_klipper_file_list_select_correct_bytes(self):
        repo = Path(__file__).resolve().parents[1]
        for engine in ('r2_postproc.py', 'r2_postproc_next.py'):
            with self.subTest(engine=engine), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / 'one').mkdir()
                (root / 'two').mkdir()
                (root / 'one/same.gcode').write_text('G1 X1\n')
                (root / 'two/same.gcode').write_text('G1 X2\n')
                spec = importlib.util.spec_from_file_location('engine_' + engine, repo / 'tools' / engine)
                pp = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(pp)
                pp._sync_root_links(str(root))
                spec = importlib.util.spec_from_file_location('pinned_virtual_sd', repo / 'analyse/klipper-referenz/virtual_sdcard.py')
                ref = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(ref)
                sd = ref.VirtualSD.__new__(ref.VirtualSD)
                sd.sdcard_dirname = str(root)
                class Executor:
                    def submit(self, fn, *args, **kwargs):
                        return fn(*args, **kwargs)
                    def wrap_obj(self, value):
                        return value
                class Stats:
                    def set_current_file(self, name):
                        self.name = name
                class Command:
                    def respond_raw(self, message):
                        pass
                    def error(self, message):
                        return ValueError(message)
                sd.executor = Executor()
                sd.print_stats = Stats()
                aliases = {p.name: os.readlink(p) for p in root.iterdir() if p.is_symlink()}
                self.assertEqual(2, len(aliases))
                names = {name for name, size in sd.get_file_list()}
                self.assertTrue(set(aliases).issubset(names))
                for name, rel in aliases.items():
                    sd._load_file(Command(), name, check_subdirs=True)
                    try:
                        self.assertEqual((root / rel).read_text(), sd.current_file.read())
                        self.assertEqual(name, sd.print_stats.name)
                    finally:
                        sd.current_file.close()

    def test_cooperating_processes_serialize_manifest_updates(self):
        for n in range(25):
            self.file(f'folder/{n}.gcode')
        lock = self.root / LOCKFILE
        with lock.open('w') as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            code = ('import sys; from r2_root_links import sync_root_links; '
                    'sync_root_links(sys.argv[1])')
            workers = [subprocess.Popen([sys.executable, '-c', code, str(self.root)],
                       cwd=str(Path(__file__).resolve().parent)) for _ in range(2)]
            try:
                time.sleep(0.2)
                self.assertTrue(all(p.poll() is None for p in workers))
                self.assertFalse((self.root / MANIFEST).exists())
                fcntl.flock(held, fcntl.LOCK_UN)
                self.assertEqual([0, 0], [p.wait(timeout=15) for p in workers])
            finally:
                fcntl.flock(held, fcntl.LOCK_UN)
                for p in workers:
                    if p.poll() is None:
                        p.kill()
                        p.wait()
        links = json.loads((self.root / MANIFEST).read_text())['links']
        self.assertEqual(25, len(links))
        self.assertEqual(links, self.aliases())

    def test_lockfile_symlink_is_refused(self):
        target = self.file('target.txt', 'keep')
        (self.root / LOCKFILE).symlink_to(target)
        with self.assertRaises(OSError):
            sync_root_links(self.root)
        self.assertEqual('keep', target.read_text())

    def test_manifest_is_stable_on_second_pass(self):
        self.file('folder/file.gcode')
        sync_root_links(self.root)
        manifest = self.root / MANIFEST
        before = manifest.read_bytes(), manifest.stat().st_mtime_ns
        self.assertEqual((0, 0, 0), sync_root_links(self.root))
        self.assertEqual(before, (manifest.read_bytes(), manifest.stat().st_mtime_ns))
        self.assertEqual('r2-root-links/1', json.loads(before[0])['schema'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
