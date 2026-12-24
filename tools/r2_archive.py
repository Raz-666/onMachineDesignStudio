#!/usr/bin/env python3
"""Inspect and recover archived pre-write G-code snapshots without clobbering.

Stop the printer and all file writers before restoring. This tool does not
reserve the printer or exclude non-cooperating writers.
"""
import argparse
import json
import sys

from r2_job_service import OriginalArchive


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, help='virtual SD / gcodes directory')
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('list', help='show paths and snapshot hashes (metadata only)')
    sub.add_parser('verify', help='verify every snapshot blob')
    restore = sub.add_parser('restore', help='recover to a NEW path within root')
    restore.add_argument('--file', required=True, help='original relative path')
    restore.add_argument('--to', required=True, help='new relative output path; never overwritten')
    restore.add_argument('--sha256', help='snapshot SHA-256; defaults to first snapshot')
    restore.add_argument('--confirm-printer-and-writers-stopped', action='store_true', required=True)
    args = parser.parse_args(argv)
    try:
        archive = OriginalArchive(args.root)
        if args.action == 'list':
            result = {'schema': 'r2-originals/1', 'entries': archive.list_entries()}
        elif args.action == 'verify':
            result = archive.verify()
        else:
            path = archive.restore(args.file, args.to, sha256=args.sha256, no_replace=True)
            result = {'ok': True, 'restored': path}
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result.get('ok', True) else 1
    except (OSError, ValueError, KeyError) as exc:
        print('Archive error: %s' % exc, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
