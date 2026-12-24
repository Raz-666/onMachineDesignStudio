#!/usr/bin/env python3
"""Exercise the update transaction entirely in temporary directories.

No printer, services, installed updater, or real user path is accessed.
"""
import fcntl
import hashlib
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch
import zipfile

import r2_update_transaction as tx
from test_release_preflight import base, VERSION, PREFIX


class UpdateTransaction(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.pkg = self.root / 'klipper-e3-r2d2'
        (self.pkg / 'macros').mkdir(parents=True)
        (self.pkg / 'macros/01_state.cfg').write_text('old-version\n')
        (self.pkg / 'update.sh').write_text('old-updater\n')
        (self.pkg / 'custom.txt').write_text('preserve me\n')
        self.archive = self.root / 'update.zip'
        with zipfile.ZipFile(self.archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, value in base().items():
                z.writestr(PREFIX + name, value)
        self.digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def install(self, **kwargs):
        return tx.install(self.archive, self.digest, VERSION, self.pkg, confirmed=True, **kwargs)

    def old_contents(self):
        self.assertEqual('old-version\n', (self.pkg / 'macros/01_state.cfg').read_text())
        self.assertEqual('old-updater\n', (self.pkg / 'update.sh').read_text())
        self.assertEqual('preserve me\n', (self.pkg / 'custom.txt').read_text())

    def test_success_preserves_old_package_and_local_files_without_service_actions(self):
        recovery = self.install()
        self.assertEqual('preserve me\n', (self.pkg / 'custom.txt').read_text())
        self.assertIn(VERSION, (self.pkg / 'macros/01_state.cfg').read_text())
        self.assertEqual('old-version\n', (recovery / 'previous-package/macros/01_state.cfg').read_text())
        self.assertEqual(self.archive.read_bytes(), (recovery / 'candidate.zip').read_bytes())
        self.assertFalse((recovery / 'new-package').exists())

    def test_standalone_bootstrap_installs_explicit_snapshot_and_refuses_wrong_hash(self):
        tools = Path(__file__).resolve().parent
        with zipfile.ZipFile(self.archive, 'a') as z:
            for name in ('r2_update_transaction.py', 'r2_release_preflight.py'):
                z.write(tools / name, PREFIX + 'tools/' + name)
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        cmd = [sys.executable, str(tools / 'r2_safe_update.py'), str(self.archive),
               '--sha256', '0' * 64, '--version', VERSION, '--package-dir', str(self.pkg),
               '--confirm-printer-and-writers-stopped']
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(0, result.returncode)
        self.old_contents()
        # Bootstrap accepts either case and must normalize it for preflight.
        cmd[4] = digest.upper()
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn(VERSION, (self.pkg / 'macros/01_state.cfg').read_text())
        self.assertEqual('preserve me\n', (self.pkg / 'custom.txt').read_text())
        self.assertEqual(1, len(list(self.root.glob('.r2-update-*/previous-package'))))

    def test_confirmation_digest_version_and_bad_archive_fail_without_install(self):
        with self.assertRaisesRegex(tx.UpdateError, 'confirmation'):
            tx.install(self.archive, self.digest, VERSION, self.pkg, confirmed=False)
        for digest, version in [('0' * 64, VERSION), (self.digest, 'R2-2026-11-30.108')]:
            with self.subTest(digest=digest, version=version), self.assertRaises(tx.UpdateError):
                tx.install(self.archive, digest, version, self.pkg, confirmed=True)
            self.old_contents()
        with zipfile.ZipFile(self.archive, 'a') as z:
            z.writestr(PREFIX + '../outside', b'bad')
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        with self.assertRaises(tx.UpdateError):
            tx.install(self.archive, digest, VERSION, self.pkg, confirmed=True)
        self.assertFalse((self.root / 'outside').exists())
        self.old_contents()

    def test_symlinks_and_git_checkout_are_refused(self):
        (self.pkg / 'foreign').symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(tx.UpdateError, 'link or special'):
            self.install()
        (self.pkg / 'foreign').unlink()
        (self.pkg / '.git').mkdir()
        with self.assertRaisesRegex(tx.UpdateError, 'Git checkout'):
            self.install()
        self.old_contents()

    def test_zip_symlink_and_lock_are_refused(self):
        link = self.root / 'link.zip'; link.symlink_to(self.archive)
        with self.assertRaises(tx.UpdateError):
            tx.install(link, self.digest, VERSION, self.pkg, True)
        with (self.root / '.r2-update.lock').open('w') as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(tx.UpdateError, 'in progress'):
                self.install()
        self.old_contents()

    def test_staging_failure_does_not_change_old_folder(self):
        with patch.object(tx, '_overlay', side_effect=OSError('disk full')):
            with self.assertRaisesRegex(tx.UpdateError, 'not swapped'):
                self.install()
        self.old_contents()
        self.assertFalse(list(self.root.glob('.r2-update-*/previous-package')))

    def test_failed_second_rename_restores_old_package(self):
        real = os.rename
        def rename(src, dst):
            if Path(src).name == 'new-package':
                raise OSError('injected swap failure')
            return real(src, dst)
        with patch.object(tx.os, 'rename', side_effect=rename):
            with self.assertRaisesRegex(tx.UpdateError, 'previous package restored'):
                self.install()
        self.old_contents()
        self.assertTrue(list(self.root.glob('.r2-update-*/new-package')))

    def test_failed_rollback_keeps_backup_for_manual_recovery(self):
        real = os.rename
        def rename(src, dst):
            if Path(src).name in ('new-package', 'previous-package'):
                raise OSError('injected rename failure')
            return real(src, dst)
        with patch.object(tx.os, 'rename', side_effect=rename):
            with self.assertRaisesRegex(tx.UpdateError, 'swap and rollback failed'):
                self.install()
        self.assertFalse(self.pkg.exists())
        backups = list(self.root.glob('.r2-update-*/previous-package'))
        self.assertEqual(1, len(backups))
        self.assertEqual('old-updater\n', (backups[0] / 'update.sh').read_text())


class CandidateInstructions(unittest.TestCase):
    """Exercise the published command block with fake tools, never services."""

    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        doc = (root / 'TESTKANDIDAT.md').read_text(encoding='utf-8')
        section = doc.split('<!-- candidate-maintenance-example:start -->', 1)[1].split(
            '<!-- candidate-maintenance-example:end -->', 1)[0]
        cls.script = section.split('```sh\n', 1)[1].split('\n```', 1)[0] + '\n'
        cls.archive = root / 'releases/testkandidaten/ci-korrektur/klipper-e3-r2d2-UPDATE-R2-2026-12-12.110.zip'

    def test_example_digest_matches_the_exact_published_candidate(self):
        digest = hashlib.sha256(self.archive.read_bytes()).hexdigest()
        self.assertIn("EXPECTED_HASH='" + digest + "'", self.script)
        self.assertEqual(0, subprocess.run(['bash', '-n'], input=self.script,
                                          text=True, capture_output=True).returncode)

    def test_every_failure_stops_before_next_step_and_never_starts_services(self):
        stages = ['sha256sum', 'sudo', 'unzip', 'python3']
        for failure in stages + [None]:
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as td:
                home = Path(td) / 'home'
                (home / 'printer_data/config').mkdir(parents=True)
                bin_dir = Path(td) / 'bin'; bin_dir.mkdir()
                log = Path(td) / 'calls.txt'
                for name in stages:
                    stub = bin_dir / name
                    stub.write_text('#!/bin/sh\n'
                                    'printf "%s %s\\n" "${0##*/}" "$*" >> "$TEST_LOG"\n'
                                    '[ "${0##*/}" != sha256sum ] || cat >/dev/null\n'
                                    '[ "${FAIL_STAGE:-}" != "${0##*/}" ] || exit 19\n'
                                    '[ "${0##*/}" != unzip ] || printf "# fake helper\\n"\n'
                                    'exit 0\n')
                    stub.chmod(0o755)
                env = dict(os.environ, HOME=str(home), TMPDIR=td,
                           PATH=str(bin_dir) + os.pathsep + os.environ.get('PATH', ''),
                           TEST_LOG=str(log), FAIL_STAGE=failure or '')
                result = subprocess.run(['bash'], input=self.script, text=True,
                                        capture_output=True, env=env)
                calls = log.read_text().splitlines()
                actual = [line.split()[0] for line in calls]
                self.assertEqual(stages if failure is None else stages[:stages.index(failure)+1], actual)
                self.assertEqual(failure is None, result.returncode == 0, result.stderr)
                self.assertFalse(any(line.startswith('sudo ') and ' start ' in line for line in calls))
                self.assertFalse(list(Path(td).glob('tmp.*/r2-safe-update.py')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
