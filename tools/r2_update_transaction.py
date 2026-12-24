#!/usr/bin/env python3
"""Stage and swap one explicitly identified R2 ZIP; does not restart services.

Run only in a maintenance window with the printer and all writers stopped.
Requires an independently obtained SHA-256 and an explicit confirmation.
The prior package is retained in the printed recovery directory. Renaming two
folders is NOT an atomic exchange: a crash or failed rollback can require
manual recovery. The lock coordinates only other instances of this tool.
"""
import argparse
import fcntl
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

from r2_release_preflight import inspect_zip, PreflightError, PREFIX, MAX_ARCHIVE_BYTES


class UpdateError(RuntimeError):
    pass


def _check_tree(root):
    """Reject links and special files; never follow links while staging."""
    if root.is_symlink() or not root.is_dir():
        raise UpdateError('package must be a real directory')
    def fail_scan(exc):
        raise UpdateError('cannot inspect installed package tree') from exc
    for base, dirs, files in os.walk(root, followlinks=False, onerror=fail_scan):
        for name in dirs + files:
            path = Path(base) / name
            mode = path.lstat().st_mode
            if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise UpdateError('package contains a link or special file: ' + str(path))
    if (root / '.git').exists():
        raise UpdateError('a Git checkout is not an update target')
    if not (root / 'update.sh').is_file() or not (root / 'macros' / '01_state.cfg').is_file():
        raise UpdateError('existing R2 package markers missing')


def _copy_snapshot(source, target):
    flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0) | getattr(os, 'O_NONBLOCK', 0)
    fd = os.open(source, flags)
    with os.fdopen(fd, 'rb') as f, target.open('xb') as out:
        st = os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_ARCHIVE_BYTES:
            raise UpdateError('ZIP is not a regular file or exceeds the archive budget')
        copied = 0
        while True:
            block = f.read(1024 * 1024)
            if not block:
                break
            copied += len(block)
            if copied > MAX_ARCHIVE_BYTES:
                raise UpdateError('ZIP exceeds the archive budget')
            out.write(block)
        out.flush()
        os.fsync(out.fileno())


def _overlay(snapshot, staged):
    # The snapshot was completely inspected before this call. All existing
    # staged paths came from a tree without links; do not replace directories.
    with zipfile.ZipFile(snapshot) as archive:
        for info in archive.infolist():
            rel = info.filename[len(PREFIX):].rstrip('/')
            path = staged.joinpath(*rel.split('/'))
            if info.is_dir():
                path.mkdir(parents=True, exist_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and not path.is_file():
                raise UpdateError('ZIP file conflicts with installed directory: ' + rel)
            flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
            fd = os.open(path, flags, 0o600)
            with os.fdopen(fd, 'wb') as out, archive.open(info) as src:
                shutil.copyfileobj(src, out, 1024 * 1024)
            mode = (info.external_attr >> 16) & 0o777
            os.chmod(path, mode or 0o644)


def install(archive, digest, version, package_dir, confirmed=False):
    """Apply in maintenance mode. Returns backup location; never starts services.

    Snapshot inspection and copy are cooperative, not protection against other
    processes with the same account or live printer commands during the swap.
    """
    if not confirmed:
        raise UpdateError('explicit confirmation that printer and writers are stopped is required')
    package = Path(package_dir).absolute()
    if package.name != 'klipper-e3-r2d2' or package.is_symlink():
        raise UpdateError('target must be the real klipper-e3-r2d2 directory')
    parent = package.parent.resolve(strict=True)
    if parent != package.parent:
        raise UpdateError('target parent must not contain symbolic links')
    lock_path = parent / '.r2-update.lock'
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0)
    lock_fd = os.open(lock_path, flags, 0o600)
    with os.fdopen(lock_fd, 'r+') as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise UpdateError('update lock is not a regular file')
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise UpdateError('another cooperative update is in progress') from exc
        _check_tree(package)
        recovery = Path(tempfile.mkdtemp(prefix='.r2-update-', dir=parent))
        snapshot = recovery / 'candidate.zip'
        staged = recovery / 'new-package'
        backup = recovery / 'previous-package'
        try:
            _copy_snapshot(archive, snapshot)
            inspect_zip(snapshot, digest, version)
            shutil.copytree(package, staged, symlinks=True)
            _check_tree(staged)
            _overlay(snapshot, staged)
            _check_tree(staged)
        except Exception as exc:
            shutil.rmtree(recovery, ignore_errors=True)
            raise UpdateError('staging failed; installed package was not swapped: ' + str(exc)) from exc
        # Old folder remains intact inside recovery. Never overwrite an existing
        # backup. A sudden crash between the two renames needs manual recovery.
        os.rename(package, backup)
        try:
            os.rename(staged, package)
        except OSError as exc:
            try:
                os.rename(backup, package)
            except OSError as rollback:
                raise UpdateError('swap and rollback failed; recover previous-package from ' + str(recovery)) from rollback
            raise UpdateError('swap failed; previous package restored; staging kept at ' + str(recovery)) from exc
        return recovery


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', help='one explicit update ZIP')
    parser.add_argument('--sha256', required=True, help='independently obtained expected digest')
    parser.add_argument('--version', required=True, help='expected version, e.g. R2-2026-11-30.107b')
    parser.add_argument('--package-dir', required=True, help='existing klipper-e3-r2d2 directory')
    parser.add_argument('--confirm-printer-and-writers-stopped', action='store_true',
                        help='operator confirms maintenance window; not a machine-state detector')
    args = parser.parse_args(argv)
    try:
        recovery = install(args.archive, args.sha256, args.version, args.package_dir,
                           args.confirm_printer_and_writers_stopped)
    except (UpdateError, PreflightError, OSError) as exc:
        parser.exit(1, 'REFUSED/FAILED: ' + str(exc) + '\n')
    print('Package swapped. Previous package and validated ZIP retained at: ' + str(recovery))
    guard = Path(args.package_dir) / 'tools' / 'r2_install_sd_guard.py'
    if guard.is_file():
        result = subprocess.call([sys.executable, str(guard)])
        if result:
            print('SD guard installation failed; DO NOT restart Klipper. Previous package: '
                  + str(recovery / 'previous-package'), file=sys.stderr)
            return result
    print('No service restart was performed. Check configuration and machine state before restarting.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
