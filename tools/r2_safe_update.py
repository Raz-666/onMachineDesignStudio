#!/usr/bin/env python3
"""Bootstrap the staged R2 update from an explicitly verified release ZIP.

This single stdlib-only script may be downloaded independently for older
installations. Stop Klipper and every package writer first. It does not restart
services or verify publisher identity: obtain the expected hash independently.
"""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile

MAX_ZIP = 512 * 1024 * 1024
MAX_HELPER = 1024 * 1024
PREFIX = 'klipper-e3-r2d2/tools/'
HELPERS = ('r2_update_transaction.py', 'r2_release_preflight.py')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--version', required=True)
    parser.add_argument('--package-dir', required=True)
    parser.add_argument('--confirm-printer-and-writers-stopped', action='store_true')
    args = parser.parse_args(argv)
    if not args.confirm_printer_and_writers_stopped:
        parser.error('stop printer and all writers and confirm the maintenance window')
    if not re.fullmatch(r'[a-fA-F0-9]{64}', args.sha256):
        parser.error('SHA-256 must be 64 hexadecimal characters')
    try:
        with tempfile.TemporaryDirectory(prefix='r2-update-bootstrap-') as temp:
            root = Path(temp)
            snapshot = root / 'release.zip'
            flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_NONBLOCK', 0)
            fd = os.open(args.archive, flags)
            with os.fdopen(fd, 'rb') as src, snapshot.open('xb') as dst:
                st = os.fstat(src.fileno())
                if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_ZIP:
                    raise ValueError('archive is not a regular file or exceeds the size limit')
                digest = hashlib.sha256()
                count = 0
                while True:
                    block = src.read(1024 * 1024)
                    if not block:
                        break
                    count += len(block)
                    if count > MAX_ZIP:
                        raise ValueError('archive exceeds the size limit')
                    digest.update(block)
                    dst.write(block)
            if digest.hexdigest() != args.sha256.lower():
                raise ValueError('SHA-256 mismatch; nothing installed')
            with zipfile.ZipFile(snapshot) as archive:
                for name in HELPERS:
                    matches = [info for info in archive.infolist() if info.filename == PREFIX + name]
                    if len(matches) != 1 or matches[0].is_dir() or matches[0].file_size > MAX_HELPER:
                        raise ValueError('missing, duplicate or oversized update helper: ' + name)
                    (root / name).write_bytes(archive.read(matches[0]))
            cmd = [sys.executable, str(root / HELPERS[0]), str(snapshot),
                   '--sha256', args.sha256.lower(), '--version', args.version,
                   '--package-dir', args.package_dir,
                   '--confirm-printer-and-writers-stopped']
            return subprocess.call(cmd)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print('REFUSED/FAILED: ' + str(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
