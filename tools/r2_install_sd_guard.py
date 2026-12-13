#!/usr/bin/env python3
"""Install the R2 Klipper SD guard link without changing Klipper source files."""
import os
from pathlib import Path
import sys


def install(package, klipper):
    package = Path(package).resolve(strict=True)
    source = package / 'tools' / 'r2_sd_file_guard.py'
    if not source.is_file() or source.is_symlink():
        raise ValueError('R2 SD guard source is missing or is a symlink')
    extras = Path(klipper).resolve(strict=True) / 'klippy' / 'extras'
    if not extras.is_dir() or not (extras / 'virtual_sdcard.py').is_file():
        raise ValueError('Klipper extras/virtual_sdcard.py not found')
    dest = extras / 'r2_sd_file_guard.py'
    if os.path.lexists(dest):
        if not dest.is_symlink() or Path(os.path.realpath(dest)) != source:
            raise ValueError('refusing to replace existing Klipper extra: ' + str(dest))
    else:
        os.symlink(str(source), str(dest))
    if Path(os.path.realpath(dest)) != source:
        raise ValueError('Klipper guard link verification failed')
    return dest


def main():
    package = Path(__file__).resolve().parent.parent
    klipper = os.environ.get('R2_KLIPPER_DIR', os.path.expanduser('~/klipper'))
    try:
        dest = install(package, klipper)
    except (OSError, ValueError) as exc:
        print('[ERROR] R2 SD guard installation failed: %s' % exc, file=sys.stderr)
        return 1
    print('[ok] R2 SD guard linked: %s' % dest)
    return 0

if __name__ == '__main__':
    sys.exit(main())
