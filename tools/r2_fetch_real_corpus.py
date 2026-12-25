#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""A38-11: fetch the public G-code measurement corpus listed in
docs-notes/KORPUS-A38-11.json into a directory OUTSIDE the repo.

Files are NOT committed (third-party repositories, licences not checked).
Each download is verified against the recorded sha256.

Usage: python3 tools/r2_fetch_real_corpus.py --dest /tmp/corpus
Needs an authenticated `gh` (GitHub API, raw media type).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(os.path.dirname(HERE), 'docs-notes', 'KORPUS-A38-11.json')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dest', required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.dest, exist_ok=True)
    with open(MANIFEST, encoding='utf-8') as fh:
        entries = json.load(fh)['files']
    bad = 0
    for e in entries:
        out = os.path.join(a.dest, e['file'])
        r = subprocess.run(['gh', 'api', '-H', 'Accept: application/vnd.github.raw',
                            e['api']], capture_output=True, timeout=300)
        if r.returncode != 0 or not r.stdout:
            print('FETCH FAIL', e['repo'], e['path'], r.stderr[:120])
            bad += 1
            continue
        digest = hashlib.sha256(r.stdout).hexdigest()
        if digest != e['sha256']:
            print('SHA MISMATCH', e['file'])
            bad += 1
            continue
        with open(out, 'wb') as fh:
            fh.write(r.stdout)
        print('ok', e['file'])
    print('done, %d problem(s)' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
