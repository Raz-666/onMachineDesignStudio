#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a release ZIP for the klipper-e3-r2d2 package.

Usage:
    python3 tools/build_release_zip.py <version>

Example:
    python3 tools/build_release_zip.py 2026-11-26.20

The script:
  1. Bumps variable_version in macros/01_state.cfg and POSTPROC_RELEASE
     in tools/r2_postproc.py to R2-<version>.
  2. Runs the pre-build gates (config_validator, syntax checks).
  3. Builds the ZIP with the klipper-e3-r2d2/ top-level prefix.
  4. Validates the ZIP with r199_zip_check.py.

The ZIP is written to the repo root as:
    klipper-e3-r2d2-UPDATE-R2-<version>.zip

ZIPs are never overwritten - each gets its own version number.
"""
import os
import re
import sys
import zipfile
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PREFIX = 'klipper-e3-r2d2/'

EXCLUDE_DIRS = {'.git', '__pycache__', 'r2_backups', 'backups',
                'testprotokolle', '.mypy_cache', '.ruff_cache',
                '.pytest_cache', 'node_modules', 'dist', 'build'}
EXCLUDE_FILES = {'*.zip', '*.log'}


def bump_version(version):
    """Update variable_version in 01_state.cfg and POSTPROC_RELEASE in r2_postproc.py."""
    new_ver = 'R2-%s' % version
    errors = []

    # macros/01_state.cfg
    p = os.path.join(REPO, 'macros', '01_state.cfg')
    s = open(p, encoding='utf-8').read()
    m = re.search(r"variable_version:\s*'([^']+)'", s)
    if m:
        old = m.group(1)
        s = s.replace("variable_version: '%s'" % old,
                      "variable_version: '%s'" % new_ver)
        open(p, 'w').write(s)
        print('[bump] macros/01_state.cfg: %s -> %s' % (old, new_ver))
    else:
        errors.append('variable_version not found in macros/01_state.cfg')

    # tools/r2_postproc.py
    p = os.path.join(REPO, 'tools', 'r2_postproc.py')
    s = open(p, encoding='utf-8').read()
    m = re.search(r"POSTPROC_RELEASE\s*=\s*'([^']+)'", s)
    if m:
        old = m.group(1)
        # keep any trailing annotation: 'R2-...129a (R170a)' -> 'R2-... (R170a)'
        annotation = ''
        dm = re.search(r"POSTPROC_RELEASE\s*=\s*'([^']*)'\s*(#.*)", s)
        if dm and dm.group(2):
            annotation = ' ' + dm.group(2).strip()
        s = re.sub(r"POSTPROC_RELEASE\s*=\s*'[^']*'",
                   "POSTPROC_RELEASE = '%s'%s" % (new_ver, annotation), s)
        open(p, 'w').write(s)
        print('[bump] tools/r2_postproc.py: %s -> %s' % (old, new_ver))
    else:
        errors.append('POSTPROC_RELEASE not found in tools/r2_postproc.py')

    # tools/r2_postproc_next.py (if exists)
    p = os.path.join(REPO, 'tools', 'r2_postproc_next.py')
    if os.path.isfile(p):
        s = open(p, encoding='utf-8').read()
        m = re.search(r"POSTPROC_RELEASE\s*=\s*'([^']+)'", s)
        if m:
            old = m.group(1)
            s = re.sub(r"POSTPROC_RELEASE\s*=\s*'[^']*'",
                       "POSTPROC_RELEASE = '%s'" % new_ver, s)
            open(p, 'w').write(s)
            print('[bump] tools/r2_postproc_next.py: %s -> %s' % (old, new_ver))

    if errors:
        for e in errors:
            print('[ERROR] %s' % e)
        return False
    return True


def run_gates():
    """Run pre-build validation gates."""
    print('\n=== Gates ===')
    ok = True

    # config_validator
    r = subprocess.run([sys.executable, os.path.join(HERE, 'config_validator.py')],
                       capture_output=True, text=True, cwd=REPO)
    if r.returncode == 0:
        print('[gate] config_validator: PASSED')
    else:
        print('[gate] config_validator: FAILED')
        print(r.stdout[-500:] if r.stdout else '')
        print(r.stderr[-500:] if r.stderr else '')
        ok = False

    # syntax check all Python tools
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

    # bash -n on shell scripts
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
    """Build the release ZIP."""
    zip_name = 'klipper-e3-r2d2-UPDATE-R2-%s.zip' % version
    zip_path = os.path.join(REPO, zip_name)

    if os.path.exists(zip_path):
        print('[ERROR] ZIP already exists: %s' % zip_path)
        print('        ZIPs are never overwritten - use a new version number.')
        return None

    print('\n=== Building ZIP ===')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(REPO):
            # Skip excluded dirs
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
            for f in sorted(files):
                full = os.path.join(root, f)
                # Skip the ZIP being built (recursion guard)
                if os.path.abspath(full) == os.path.abspath(zip_path):
                    continue
                # Skip excluded files
                if any(f.endswith(ext) for ext in EXCLUDE_FILES):
                    continue
                if f.endswith('.r2bak') or f.endswith('.r2tmp'):
                    continue
                rel = os.path.relpath(full, REPO)
                # Ensure klipper-e3-r2d2/ prefix
                arcname = os.path.join(PREFIX, rel)
                zf.write(full, arcname)

    size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print('[zip] %s (%.1f MB)' % (zip_name, size_mb))
    return zip_path


def validate_zip(zip_path):
    """Validate the built ZIP with r199_zip_check.py."""
    print('\n=== Validating ZIP ===')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'r199_zip_check.py'),
                        '--zip', zip_path],
                       capture_output=True, text=True, cwd=REPO)
    print(r.stdout[-1000:] if r.stdout else '')
    if r.returncode == 0:
        print('[validate] r199_zip_check: PASSED')
        return True
    else:
        print('[validate] r199_zip_check: FAILED')
        if r.stderr:
            print(r.stderr[-500:])
        return False


def main():
    if len(sys.argv) < 2:
        print('Usage: python3 tools/build_release_zip.py <version>')
        print('Example: python3 tools/build_release_zip.py 2026-11-26.20')
        sys.exit(1)

    version = sys.argv[1]
    if not re.match(r'^\d{4}-\d{2}-\d{2}\.\d+[a-z]*$', version):
        print('[ERROR] Invalid version format: %s' % version)
        print('        Expected: YYYY-MM-DD.NNN[a-z]')
        sys.exit(1)

    print('Release version: R2-%s' % version)

    # 1. Bump version
    if not bump_version(version):
        sys.exit(1)

    # 2. Gates
    if not run_gates():
        print('\n[ERROR] Gates failed - aborting.')
        sys.exit(1)

    # 3. Build ZIP
    zip_path = build_zip(version)
    if not zip_path:
        sys.exit(1)

    # 4. Validate
    if not validate_zip(zip_path):
        print('\n[ERROR] ZIP validation failed.')
        sys.exit(1)

    print('\n=== Release R2-%s built successfully ===' % version)
    print('ZIP: %s' % zip_path)


if __name__ == '__main__':
    main()
