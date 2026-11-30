#!/usr/bin/env python3
"""Read-only diagnosis. KIAUH command: values are shell argv, NOT Python."""
import argparse
from pathlib import Path
import re
import sys
from fix_gcode_shell_command import find_module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config_dir', nargs='?', default=str(Path.home() / 'printer_data/config'))
    parser.add_argument('--module', help='Explicit installed Klipper module path')
    args = parser.parse_args()
    path = args.module or find_module()
    bad = False
    if not path:
        print('[BAD] Extension not found at usual paths; specify --module PATH.')
        bad = True
    else:
        try:
            src = Path(path).read_bytes()
            compile(src, path, 'exec')
            print('[OK] Module compiles:', path)
        except (SyntaxError, OSError, ValueError) as exc:
            print('[BAD] Module:', path, exc)
            if 'src' in locals() and b'<!doctype html' in src.lower():
                print('CAUSE: saved HTML page, not Python. Replace with verified raw source.')
            bad = True
    config = Path(args.config_dir)
    if not config.is_dir():
        print('[BAD] Config directory not found:', config)
        return 1
    count = 0
    for cfg in sorted(config.rglob('*.cfg')):
        for n, line in enumerate(cfg.read_text(errors='replace').splitlines(), 1):
            if re.match(r'^\s*\[gcode_shell_command\s+[^]]+\]', line):
                print('[section]', cfg, n, line.strip())
                count += 1
    print('Sections found:', count, '(includes/backups not resolved; commands are not Python)')
    print('RESULT:', 'module error: repair required; no files changed' if bad else
          'module syntax OK; runtime/audio output not tested; no files changed')
    return int(bad)


if __name__ == '__main__':
    sys.exit(main())
