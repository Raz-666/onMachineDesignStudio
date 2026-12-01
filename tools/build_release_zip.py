#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a release ZIP for the klipper-e3-r2d2 package.

Usage:
    python3 tools/build_release_zip.py <version>

Example:
    python3 tools/build_release_zip.py 2026-11-26.21

The script:
  1. Bumps variable_version in macros/01_state.cfg and POSTPROC_RELEASE
     in tools/r2_postproc.py to R2-<version>.
  2. Runs the pre-build gates (config_validator, syntax checks).
  3. Builds the ZIP with the klipper-e3-r2d2/ top-level prefix.
  4. Validates the ZIP with r199_zip_check.py.

ZIPs are never overwritten - each gets its own version number.
"""
import fnmatch
import os
import re
import sys
import zipfile
import subprocess
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PREFIX = 'klipper-e3-r2d2/'

EXCLUDE_DIRS = {'.git', 'analyse', 'manual_work', '__pycache__', 'r2_backups', 'backups',
                'testprotokolle', '.mypy_cache', '.ruff_cache',
                '.pytest_cache', '.audio_cache', '.venv', 'uploads_ref', 'releases',
                'node_modules', 'dist', 'build'}
EXCLUDE_FILES = ['*.zip', '*.log']


def bump_version(version):
    new_ver = 'R2-%s' % version
    errors = []
    p = os.path.join(REPO, 'macros', '01_state.cfg')
    s = Path(p).read_text(encoding='utf-8')
    m = re.search(r"variable_version:\s*'([^']+)'", s)
    if m:
        old = m.group(1)
        s = s.replace("variable_version: '%s'" % old,
                      "variable_version: '%s'" % new_ver)
        Path(p).write_text(s, encoding='utf-8')
        print('[bump] macros/01_state.cfg: %s -> %s' % (old, new_ver))
    else:
        errors.append('variable_version not found in macros/01_state.cfg')

    for pp in ('tools/r2_postproc.py', 'tools/r2_postproc_next.py'):
        p = os.path.join(REPO, pp)
        if not os.path.isfile(p):
            continue
        s = Path(p).read_text(encoding='utf-8')
        m = re.search(r"POSTPROC_RELEASE\s*=\s*'([^']+)'", s)
        if m:
            old = m.group(1)
            s = re.sub(r"POSTPROC_RELEASE\s*=\s*'[^']*'",
                       "POSTPROC_RELEASE = '%s'" % new_ver, s)
            Path(p).write_text(s, encoding='utf-8')
            print('[bump] %s: %s -> %s' % (pp, old, new_ver))
        else:
            errors.append('POSTPROC_RELEASE not found in %s' % pp)

    # The UI shows the release but exposes the engine ABI/build separately.
    p = os.path.join(REPO, 'web', 'index.html')
    s = Path(p).read_text(encoding='utf-8')
    pp = Path(REPO, 'tools', 'r2_postproc.py').read_text(encoding='utf-8')
    build = re.search(r"POSTPROC_BUILD\s*=\s*'([^']+)'", pp).group(1)
    s, display_count = re.subn(r'(<span id="ver">)[^<]*(</span>)',
                              lambda m: m[1] + new_ver + m[2], s)
    s, api_count = re.subn(r"(evalEnable:evalEnable,ver:')[^']*('})",
                          lambda m: m[1] + build + m[2], s)
    if display_count != 1 or api_count != 1:
        errors.append('web version markers missing or ambiguous')
    else:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(s)
        print('[bump] web/index.html: release %s, engine %s' % (new_ver, build))

    # 26.36: human-readable primary version headers must not stay on .31
    # while macro/web/PDF stamps advance. Only the primary header is changed;
    # historical release references and examples remain untouched.
    for rel, pattern in (
        ('MANUAL.md', r'(\*\*Version:\*\*[^\n]*?`)R2-[0-9-]+\.[0-9]+[a-z]*'),
        ('docs/TOOLS_INVENTORY.md', r'(\*Stand: )R2-[0-9-]+\.[0-9]+[a-z]*'),
    ):
        p = os.path.join(REPO, rel)
        if not os.path.isfile(p):
            errors.append('primary document missing: ' + rel)
            continue
        with open(p, encoding='utf-8') as f:
            text = f.read()
        text, count = re.subn(pattern, lambda m: m[1] + new_ver, text, count=1)
        if count != 1:
            errors.append('primary version header missing: ' + rel)
        else:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
            print('[bump] %s: %s' % (rel, new_ver))

    if errors:
        for e in errors:
            print('[ERROR] %s' % e)
        return False
    return True


def run_gates():
    print('\n=== Gates ===')
    ok = True
    r = subprocess.run([sys.executable, os.path.join(HERE, 'config_validator.py')],
                       capture_output=True, text=True, cwd=REPO)
    if r.returncode == 0:
        print('[gate] config_validator: PASSED')
    else:
        print('[gate] config_validator: FAILED')
        print((r.stdout or '')[-500:])
        print((r.stderr or '')[-500:])
        ok = False
    for dirpath, dirs, files in os.walk(os.path.join(REPO, 'tools')):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for fn in sorted(files):
            if fn.endswith('.py'):
                p = os.path.join(dirpath, fn)
                try:
                    compile(open(p, encoding='utf-8').read(), p, 'exec')
                except SyntaxError as e:
                    print('[gate] SYNTAX FAIL: %s: %s' % (p, e))
                    ok = False
    for fn in ('setup.sh', 'update.sh'):
        p = os.path.join(REPO, fn)
        r = subprocess.run(['bash', '-n', p], capture_output=True, text=True)
        if r.returncode != 0:
            print('[gate] bash -n %s: FAILED: %s' % (fn, r.stderr))
            ok = False
        else:
            print('[gate] bash -n %s: OK' % fn)
    return ok


def build_zip(version):
    zip_name = 'klipper-e3-r2d2-UPDATE-R2-%s.zip' % version
    zip_path = os.path.join(REPO, zip_name)
    if os.path.exists(zip_path):
        print('[ERROR] ZIP already exists: %s' % zip_path)
        print('        ZIPs are never overwritten - use a new version number.')
        return None
    print('\n=== Building ZIP ===')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        # Ship only tracked/staged product files. Test generators leave ignored
        # G-code, watcher locks and caches in the workspace; never package them.
        tracked = subprocess.check_output(
            ['git', 'ls-files', '-z', '--cached'], cwd=REPO).decode('utf-8').split('\0')
        for rel in sorted(set(tracked)):
            if not rel or any(part in EXCLUDE_DIRS for part in rel.split('/')[:-1]):
                continue
            f = os.path.basename(rel)
            if any(fnmatch.fnmatch(f, pat) for pat in EXCLUDE_FILES):
                continue
            if f.endswith(('.r2bak', '.r2tmp')):
                continue
            full = os.path.join(REPO, rel)
            if os.path.isfile(full):
                zf.write(full, PREFIX + rel)
    size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print('[zip] %s (%.1f MB)' % (zip_name, size_mb))
    return zip_path


def validate_zip(zip_path):
    print('\n=== Validating ZIP ===')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'r199_zip_check.py'),
                        '--zip', zip_path],
                       capture_output=True, text=True, cwd=REPO)
    print((r.stdout or '')[-1000:])
    if r.returncode == 0:
        print('[validate] r199_zip_check: PASSED')
        return True
    print('[validate] r199_zip_check: FAILED')
    if r.stderr:
        print(r.stderr[-500:])
    return False


def main():
    if len(sys.argv) < 2:
        print('Usage: python3 tools/build_release_zip.py <version>')
        print('Example: python3 tools/build_release_zip.py 2026-11-26.21')
        sys.exit(1)
    version = sys.argv[1]
    if not re.match(r'^\d{4}-\d{2}-\d{2}\.\d+[a-z]*$', version):
        print('[ERROR] Invalid version format: %s' % version)
        sys.exit(1)
    print('Release version: R2-%s' % version)
    if not bump_version(version):
        sys.exit(1)
    if not run_gates():
        print('\n[ERROR] Gates failed - aborting.')
        sys.exit(1)
    zip_path = build_zip(version)
    if not zip_path:
        sys.exit(1)
    if not validate_zip(zip_path):
        print('\n[ERROR] ZIP validation failed.')
        sys.exit(1)
    print('\n=== Release R2-%s built successfully ===' % version)
    print('ZIP: %s' % zip_path)


if __name__ == '__main__':
    main()
