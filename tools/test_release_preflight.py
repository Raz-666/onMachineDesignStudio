#!/usr/bin/env python3
"""Offline ZIP preflight tests: synthetic temp files only; no updater/device."""
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings
import zipfile

import r2_release_preflight as pf

VERSION = 'R2-2026-11-30.107'
PREFIX = pf.PREFIX


def base():
    return {
        'setup.sh': b'#!/bin/sh\n', 'update.sh': b'#!/bin/sh\n',
        'macros/01_state.cfg': b"variable_version: 'R2-2026-11-30.107'\n",
        'tools/r2_postproc.py': b"POSTPROC_RELEASE = 'R2-2026-11-30.107'\n",
        'tools/r2_postproc_next.py': (b'R2_POSTPROC_COMPAT_SHIM = 1\n'
            b"p.with_name('r2_postproc.py')\nexec(_compat_loader.get_code('r2_postproc'), globals())\n"),
        'tools/r2_root_links.py': b'# links\n',
        'web/index.html': b'<span id="ver">R2-2026-11-30.107</span>',
    }


class ReleasePreflight(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.archive = self.root / 'candidate.zip'

    def make(self, files=None, extra=()):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(self.archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
                for name, content in (base() if files is None else files).items():
                    z.writestr(PREFIX + name, content)
                for name, content in extra:
                    z.writestr(name, content)
        return hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_valid_inspection_is_read_only_and_cli_explicitly_disclaims_approval(self):
        digest = self.make()
        original = self.archive.read_bytes()
        before = sorted(p.name for p in self.root.iterdir())
        result = pf.inspect_zip(self.archive, digest, VERSION)
        self.assertEqual(digest, result['sha256'])
        self.assertEqual(7, result['members'])
        proc = subprocess.run([sys.executable, str(Path(pf.__file__)), str(self.archive),
                               '--sha256', digest, '--version', VERSION],
                              text=True, capture_output=True, check=True)
        self.assertIn('NOT installation approval', proc.stdout)
        self.assertEqual(before, sorted(p.name for p in self.root.iterdir()))
        self.assertEqual(original, self.archive.read_bytes())

    def test_hash_version_missing_and_marker_mismatch_refused(self):
        digest = self.make()
        with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, '0' * 64, VERSION)
        with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest.upper(), VERSION)
        with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest, 'R2-2026-11-30.108')
        files = base(); del files['tools/r2_root_links.py']; digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'required'): pf.inspect_zip(self.archive, digest, VERSION)
        files = base(); files['web/index.html'] += files['web/index.html']; digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'marker'): pf.inspect_zip(self.archive, digest, VERSION)

    def test_guard_configuration_requires_both_files(self):
        files = base()
        files['macros/01_state.cfg'] += b'[r2_sd_file_guard]\n'
        digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'guard'): pf.inspect_zip(self.archive, digest, VERSION)
        files['tools/r2_sd_file_guard.py'] = b'# guard\n'
        digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'guard'): pf.inspect_zip(self.archive, digest, VERSION)
        files['tools/r2_install_sd_guard.py'] = b'# installer\n'
        digest = self.make(files)
        self.assertEqual(pf.inspect_zip(self.archive, digest, VERSION)['sha256'], digest)

    def test_queue_intake_configuration_requires_both_files(self):
        files = base()
        files['macros/01_state.cfg'] += b'[r2_queue_intake]\n'
        digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'queue intake'):
            pf.inspect_zip(self.archive, digest, VERSION)
        files['tools/r2_queue_intake.py'] = b'# queue\n'
        digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'queue intake'):
            pf.inspect_zip(self.archive, digest, VERSION)
        files['tools/r2_install_sd_guard.py'] = b'# installer\n'
        digest = self.make(files)
        pf.inspect_zip(self.archive, digest, VERSION)

    def test_imaging_import_requires_packaged_module(self):
        files = base()
        files['tools/r2_postproc.py'] += b'def render():\n    import r2_imaging as image\n'
        digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'imaging'):
            pf.inspect_zip(self.archive, digest, VERSION)
        files['tools/r2_imaging.py'] = b'# image engine\n'
        digest = self.make(files)
        self.assertEqual(pf.inspect_zip(self.archive, digest, VERSION)['sha256'], digest)

    def test_paths_duplicates_and_file_directory_conflicts_refused(self):
        for name in (PREFIX + '../outside', PREFIX + '/empty', PREFIX + './x',
                     PREFIX + 'dir/../../x', PREFIX + 'C:/file', PREFIX + 'a\\b',
                     PREFIX + 'line\nname', 'outside', '/absolute', PREFIX + 'variables.cfg',
                     PREFIX + 'releases/secret', PREFIX + 'setup.sh'):
            with self.subTest(name=name):
                digest = self.make(extra=[(name, b'x')])
                with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest, VERSION)
        digest = self.make(extra=[(PREFIX + 'file', b'x'), (PREFIX + 'file/child', b'y')])
        with self.assertRaisesRegex(pf.PreflightError, 'conflict'): pf.inspect_zip(self.archive, digest, VERSION)

    def test_member_symlink_and_unsafe_bits_refused(self):
        for mode in (stat.S_IFLNK | 0o777, stat.S_IFIFO | 0o600, stat.S_IFREG | 0o4755):
            with self.subTest(mode=oct(mode)):
                info = zipfile.ZipInfo(PREFIX + 'bad')
                info.create_system = 3
                info.external_attr = mode << 16
                digest = self.make(extra=[(info, b'target')])
                with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest, VERSION)

    def test_symlink_candidate_and_nonregular_file_refused(self):
        digest = self.make()
        link = self.root / 'link.zip'; link.symlink_to(self.archive)
        with self.assertRaises(pf.PreflightError): pf.inspect_zip(link, digest, VERSION)
        fifo = self.root / 'pipe'; os.mkfifo(fifo)
        with self.assertRaises(pf.PreflightError): pf.inspect_zip(fifo, digest, VERSION)

    def test_zip_corruption_detected_even_when_expected_hash_matches_corrupt_bytes(self):
        self.make()
        data = bytearray(self.archive.read_bytes())
        with zipfile.ZipFile(self.archive) as z:
            info = z.getinfo(PREFIX + 'setup.sh')
            start = info.header_offset + 30 + len(info.filename.encode()) + len(info.extra)
        data[start] ^= 0x20
        self.archive.write_bytes(data)
        digest = hashlib.sha256(data).hexdigest()
        with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest, VERSION)

    def test_resource_limits_and_changed_archive_fail_closed(self):
        digest = self.make()
        with patch.object(pf, 'MAX_MEMBERS', 6):
            with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest, VERSION)
        with patch.object(pf, 'MAX_TOTAL_BYTES', 10):
            with self.assertRaises(pf.PreflightError): pf.inspect_zip(self.archive, digest, VERSION)
        original_hash = pf._hash_file
        calls = []
        def changed(f):
            calls.append(1)
            if len(calls) == 2:
                return '0' * 64
            return original_hash(f)
        with patch.object(pf, '_hash_file', side_effect=changed):
            with self.assertRaisesRegex(pf.PreflightError, 'changed'): pf.inspect_zip(self.archive, digest, VERSION)

    def test_legacy_version_marker_or_shim_are_required(self):
        files = base(); files['tools/r2_postproc_next.py'] = b'pass\n'
        digest = self.make(files)
        with self.assertRaisesRegex(pf.PreflightError, 'legacy'): pf.inspect_zip(self.archive, digest, VERSION)
        files['tools/r2_postproc_next.py'] = ("POSTPROC_RELEASE = '%s'\n" % VERSION).encode()
        digest = self.make(files)
        self.assertEqual(VERSION, pf.inspect_zip(self.archive, digest, VERSION)['version'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
