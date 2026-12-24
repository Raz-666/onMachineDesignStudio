#!/usr/bin/env python3
"""Cross-process archive lock regressions on temporary local directories.

Only cooperating OriginalArchive users participate. No assertion here covers
uncooperative writers, network filesystem semantics, power loss, or a printer.
"""
from contextlib import contextmanager
import hashlib
import multiprocessing as mp
import os
from pathlib import Path
import queue
import tempfile
import unittest

from r2_job_service import OriginalArchive


def preserve_worker(root, name, gate, results):
    try:
        if not gate.wait(15):
            raise TimeoutError('start gate')
        result = OriginalArchive(root).preserve(name)
        results.put(('ok', name, result['sha256']))
    except BaseException as exc:
        results.put(('error', name, type(exc).__name__, str(exc)))


def waiting_worker(root, entered, result, unsafe=False):
    # Signal after opening the lock file but immediately before blocking flock.
    # The real lock and real archive operations still run in this process.
    import fcntl
    original = fcntl.flock
    def notified(fd, operation):
        if operation == fcntl.LOCK_EX:
            entered.set()
        return original(fd, operation)
    fcntl.flock = notified
    try:
        if unsafe:
            # Mutation oracle: model the former open-and-flock-only contract.
            # It has no post-wait identity check and will accept a stale lock.
            class UnsafeArchive(OriginalArchive):
                @contextmanager
                def _archive_lock(self):
                    with self._lock:
                        self.archive_dir.mkdir(mode=0o700, exist_ok=True)
                        fd = os.open(self.archive_dir / '.lock', os.O_RDWR | os.O_CREAT, 0o600)
                        try:
                            fcntl.flock(fd, fcntl.LOCK_EX)
                            try: yield
                            finally: fcntl.flock(fd, fcntl.LOCK_UN)
                        finally: os.close(fd)
            archive = UnsafeArchive(root)
        else:
            archive = OriginalArchive(root)
        archive.preserve('part.gcode')
        result.put(('ok',))
    except BaseException as exc:
        result.put(('error', type(exc).__name__, str(exc)))


class ArchiveConcurrency(unittest.TestCase):
    def setUp(self):
        self.ctx = mp.get_context('spawn')
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def join(self, process):
        process.join(20)
        if process.is_alive():
            process.terminate(); process.join(5)
            self.fail('archive worker failed to finish within test timeout')
        self.assertEqual(0, process.exitcode)

    def test_concurrent_processes_keep_all_manifest_entries(self):
        gate = self.ctx.Event(); results = self.ctx.Queue()
        processes = []
        expected = {}
        for index in range(8):
            name = 'part-%d.gcode' % index
            data = ('G1 X%d E0.5\n' % index).encode()
            (self.root / name).write_bytes(data)
            expected[name] = hashlib.sha256(data).hexdigest()
            processes.append(self.ctx.Process(target=preserve_worker,
                                            args=(str(self.root), name, gate, results)))
        try:
            for child in processes: child.start()
            gate.set()
            for child in processes: self.join(child)
            records = [results.get(timeout=5) for _ in processes]
            self.assertEqual({('ok', name, digest) for name, digest in expected.items()}, set(records))
            archive = OriginalArchive(self.root)
            self.assertEqual(expected, {name: row['sha256'] for name, row in archive.list_entries().items()})
            self.assertEqual({'ok': True, 'checked': 8, 'errors': []}, archive.verify())
        finally:
            gate.set()
            for child in processes:
                if child.is_alive(): child.terminate(); child.join(5)
            results.close()

    def test_replaced_lock_is_detected_after_wait(self):
        self._replacement_case('lock')

    def test_replaced_archive_directory_is_detected_after_wait(self):
        self._replacement_case('directory')

    def _replacement_case(self, kind):
        src = self.root / 'part.gcode'; src.write_bytes(b'G1 X1\n')
        archive = OriginalArchive(self.root)
        entered = self.ctx.Event(); result = self.ctx.Queue()
        child = self.ctx.Process(target=waiting_worker, args=(str(self.root), entered, result))
        try:
            with archive._archive_lock():
                child.start()
                self.assertTrue(entered.wait(10), 'worker did not attempt to acquire lock')
                if kind == 'lock':
                    os.rename(archive.archive_dir / '.lock', archive.archive_dir / '.old-lock')
                    (archive.archive_dir / '.lock').touch(mode=0o600)
                else:
                    os.rename(archive.archive_dir, self.root / '.old-archive')
                    archive.archive_dir.mkdir(mode=0o700)
                    (archive.archive_dir / '.lock').touch(mode=0o600)
            self.join(child)
            response = result.get(timeout=5)
            self.assertEqual(('error', 'ValueError'), response[:2], response)
            self.assertIn('changed while waiting', response[2])
            self.assertEqual(b'G1 X1\n', src.read_bytes())
            self.assertFalse(archive.manifest_path.exists())
        finally:
            if child.is_alive(): child.terminate(); child.join(5)
            result.close()

    def test_mutation_without_post_wait_check_accepts_replaced_lock(self):
        src = self.root / 'part.gcode'; src.write_bytes(b'G1 X1\n')
        archive = OriginalArchive(self.root)
        entered = self.ctx.Event(); result = self.ctx.Queue()
        child = self.ctx.Process(target=waiting_worker,
                                 args=(str(self.root), entered, result, True))
        try:
            with archive._archive_lock():
                child.start()
                self.assertTrue(entered.wait(10))
                os.rename(archive.archive_dir / '.lock', archive.archive_dir / '.old-lock')
                (archive.archive_dir / '.lock').touch(mode=0o600)
            self.join(child)
            self.assertEqual(('ok',), result.get(timeout=5))
            self.assertTrue(archive.manifest_path.exists())
            self.assertEqual(b'G1 X1\n', src.read_bytes())
        finally:
            if child.is_alive(): child.terminate(); child.join(5)
            result.close()

    def test_rejects_symlink_and_hardlinked_lock(self):
        for kind in ('symlink', 'hardlink'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d:
                root = Path(d); src = root / 'part.gcode'; src.write_bytes(b'original')
                archive = OriginalArchive(root); archive.archive_dir.mkdir()
                unrelated = root / 'unrelated'; unrelated.write_bytes(b'other')
                if kind == 'symlink': (archive.archive_dir / '.lock').symlink_to(unrelated)
                else: os.link(unrelated, archive.archive_dir / '.lock')
                with self.assertRaises((OSError, ValueError)): archive.preserve(src)
                self.assertEqual(b'original', src.read_bytes())
                self.assertEqual(b'other', unrelated.read_bytes())
                self.assertFalse(archive.manifest_path.exists())

if __name__ == '__main__':
    unittest.main(verbosity=2)
