#!/usr/bin/env python3
"""Render the watcher service for the actual package and SD directory."""
import argparse
from pathlib import Path
import re


def _systemd_arg(value):
    value = str(value)
    if not value or any(c in value for c in '\x00\r\n'):
        raise ValueError('empty path or control character in service argument')
    # systemd expands specifiers (%) and environment variables ($) even in
    # quoted ExecStart arguments. Preserve them as literal path characters.
    value = value.replace('%', '%%').replace('$', '$$')
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def render(template, user, package_dir, gcode_dir):
    if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_.-]*\$?', user):
        raise ValueError('invalid systemd user')
    package, gcodes = Path(package_dir), Path(gcode_dir)
    if not package.is_absolute() or not gcodes.is_absolute():
        raise ValueError('service paths must be absolute')
    lines = template.splitlines(keepends=True)
    if sum(line.startswith('User=') for line in lines) != 1 or sum(line.startswith('ExecStart=') for line in lines) != 1:
        raise ValueError('service template requires exactly one User and ExecStart')
    command = ('ExecStart=/usr/bin/python3 ' +
               _systemd_arg(package / 'tools' / 'r2_postproc.py') +
               ' --watch ' + _systemd_arg(gcodes) + '\n')
    return ''.join(('User=' + user + '\n') if line.startswith('User=') else
                   command if line.startswith('ExecStart=') else line for line in lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('template'); parser.add_argument('user')
    parser.add_argument('package'); parser.add_argument('gcodes')
    args = parser.parse_args()
    print(render(Path(args.template).read_text(), args.user, args.package, args.gcodes), end='')


if __name__ == '__main__':
    main()
