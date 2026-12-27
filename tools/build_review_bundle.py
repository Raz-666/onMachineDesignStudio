#!/usr/bin/env python3
"""Build/validate a deterministic source review archive, never an update ZIP.

Tracked workspace files and designated new work files are archived as they
exist, including uncommitted edits. The archive is not installed, published,
or called a production release. Rebuild requires git and a clean destination.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NOTICE = ('R2 REVIEW BUILD ONLY - NOT AN UPDATE PACKAGE\n'
          'Do not install or print from this archive. The overall rebuild,\n'
          'integration, hardware testing and safety acceptance are incomplete.\n'
          'See source/analyse/REVIEW-BUILD-V2.md.\n').encode()
MANIFEST = 'MANIFEST.json'
NOTICE_NAME = 'REVIEW_ONLY_DO_NOT_INSTALL.txt'
# Include pending evidence/docs before git add, not only after the freeze.
NEW_PREFIXES = ('analyse/', 'backups/', 'tools/', 'docs/', 'docs-notes/',
                'testfixtures/', '.github/')
MAX_FILES = 10000
MAX_BYTES = 128 * 1024 * 1024


def sha(data): return hashlib.sha256(data).hexdigest()


def git_output(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def review_source_path(path):
    # Existing source scope is retained: no evidence/fixture/backup exclusions.
    # Previously root-level checksum sidecars are review evidence. Keep them
    # after archival without including the bulky ZIPs or other release assets.
    if path.startswith('releases/archiv/') and path.endswith('.zip.sha256'):
        return True
    if path.startswith(('releases/', '.git/')): return False
    # Rebrickable-Datenbestaende (grosse CSV/ZIP/STL in reference-models) sind Daten, kein Quelltext;
    # ohne diese Ausnahme ueberschreitet das Review-Archiv seine 128-MB-Grenze.
    if path.startswith('reference-models/') and PurePosixPath(path).suffix.lower() in ('.csv', '.zip', '.stl'):
        return False
    p = PurePosixPath(path)
    return not (p.parent.as_posix() == '.' and p.suffix.lower() == '.zip')


def source_paths(root):
    tracked = set(git_output(root, 'ls-files', '-z').decode('utf8').split('\0')) - {''}
    other = set(git_output(root, 'ls-files', '--others', '--exclude-standard', '-z').decode('utf8').split('\0')) - {''}
    # Never silently omit newly created source roots: a reviewer might believe
    # they received the whole worktree. Deliberately excluded archives, caches,
    # releases and environment files remain excluded; ignored files are outside
    # git's listing and are not asserted to be covered.
    unknown = sorted(p for p in other if not p.startswith(NEW_PREFIXES)
                     and not p.startswith(('.cache/', '.env.', 'releases/'))
                     and p != '.env' and review_source_path(p))
    if unknown:
        raise ValueError('Untracked paths outside review scope; stage intended source or move it into a review source directory: ' + ', '.join(unknown))
    candidates = tracked | {p for p in other if p.startswith(NEW_PREFIXES)}
    paths = []
    for path in sorted(candidates):
        if not review_source_path(path): continue
        p = PurePosixPath(path)
        if p.is_absolute() or '..' in p.parts or '\\' in path:
            raise ValueError('invalid source path')
        full = root / path
        if full.is_symlink() or not full.is_file():
            raise ValueError('source is missing or not a regular file: ' + path)
        paths.append(path)
    return paths


def entry(name, data, executable=False):
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o100755 if executable else 0o100644) << 16
    return info, data


def manifest_bytes(manifest):
    """Canonical compact JSON; same /1 schema and complete file/hash map.

    Budget estimation and publication MUST use this identical encoding.
    Whitespace is not evidence; every payload byte and metadata field stays.
    The validator deliberately continues to accept earlier indented JSON.
    """
    return (json.dumps(manifest, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')


def _budget_for_sizes(sizes, revision):
    if len(sizes) > MAX_FILES - 2: raise ValueError('too many source files')
    source_bytes = sum(sizes.values())
    sizes = {'source/' + name: size for name, size in sizes.items()}
    sizes[NOTICE_NAME] = len(NOTICE)
    manifest = {'format': 'r2-review-source/1', 'base_commit': revision,
                'status': 'review only; incomplete; do not install',
                'files': {name: {'sha256': '0' * 64, 'bytes': size}
                          for name, size in sorted(sizes.items())}}
    metadata = len(manifest_bytes(manifest))
    total = sum(sizes.values()) + metadata
    if total > MAX_BYTES: raise ValueError('source exceeds review archive size limit (including manifest)')
    return dict(source_bytes=source_bytes, manifest_bytes=metadata,
                total_bytes=total, max_bytes=MAX_BYTES, files=len(sizes) + 1,
                remaining_bytes=MAX_BYTES-total)


def check_source_budget(root, paths=None, revision=None):
    """Exact validator cap including manifest, also before new docs are staged.

    Placeholder digests have the same length as actual SHA256 values; calculate
    the exact JSON manifest size without writing an archive or reading payloads.
    """
    root = Path(root).resolve(strict=True)
    if paths is None: paths = source_paths(root)
    if revision is None: revision = git_output(root, 'rev-parse', 'HEAD').decode().strip()
    return _budget_for_sizes({name: (root / name).stat().st_size for name in paths}, revision)


def check_committed_budget(root, ref):
    """Pre-publish guard for the actual immutable release ref, not worktree."""
    revision = git_output(root, 'rev-parse', '--verify', ref + '^{commit}').decode().strip()
    sizes = {}
    for row in git_output(root, 'ls-tree', '-r', '-l', '-z', revision).decode().split('\0'):
        if not row: continue
        meta, name = row.split('\t', 1)
        if not review_source_path(name): continue
        mode, kind, _oid, size = meta.split()
        if kind != 'blob' or mode not in ('100644', '100755'):
            raise ValueError('Unsupported review source type: ' + name)
        sizes[name] = int(size)
    return _budget_for_sizes(sizes, revision)


def build(root, output):
    root = Path(root).resolve(strict=True)
    output = Path(output).absolute()
    if output.suffix.lower() != '.zip': raise ValueError('output must be a .zip')
    if output.exists() or output.is_symlink(): raise FileExistsError(str(output))
    output.parent.mkdir(parents=True, exist_ok=True)
    paths = source_paths(root)
    revision = git_output(root, 'rev-parse', 'HEAD').decode().strip()
    check_source_budget(root, paths, revision)
    content = {}
    total = 0
    if len(paths) > MAX_FILES - 2: raise ValueError('too many source files')
    for path in paths:
        full = root / path
        size = full.stat().st_size
        total += size
        if total > MAX_BYTES: raise ValueError('source exceeds review archive size limit')
        data = full.read_bytes()
        if len(data) != size: raise ValueError('source changed during build: ' + path)
        content['source/' + path] = (data, bool(full.stat().st_mode & 0o111))
    content[NOTICE_NAME] = (NOTICE, False)
    manifest = {'format': 'r2-review-source/1', 'base_commit': revision,
                'status': 'review only; incomplete; do not install',
                'files': {name: {'sha256': sha(data), 'bytes': len(data)}
                          for name, (data, _) in sorted(content.items())}}
    manifest_data = manifest_bytes(manifest)
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(prefix='.review-build-', suffix='.tmp', dir=output.parent)
        with os.fdopen(fd, 'w+b') as file:
            with zipfile.ZipFile(file, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for name, (data, executable) in sorted(content.items()):
                    info, value = entry(name, data, executable)
                    z.writestr(info, value, compresslevel=9)
                info, value = entry(MANIFEST, manifest_data)
                z.writestr(info, value, compresslevel=9)
            file.flush(); os.fsync(file.fileno())
        validate(tmp)
        os.link(tmp, output, follow_symlinks=False)  # atomic no overwrite
        return manifest
    finally:
        if tmp is not None:
            try: os.unlink(tmp)
            except FileNotFoundError: pass


def validate(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if len(names) > MAX_FILES or sum(i.file_size for i in z.infolist()) > MAX_BYTES:
            raise ValueError('archive exceeds validation limits')
        if len(names) != len(set(names)) or MANIFEST not in names:
            raise ValueError('duplicate entry or missing manifest')
        for name in names:
            p = PurePosixPath(name)
            if (p.is_absolute() or '..' in p.parts or '\\' in name
                    or name not in (MANIFEST, NOTICE_NAME) and not name.startswith('source/')):
                raise ValueError('unsafe entry name')
        doc = json.loads(z.read(MANIFEST))
        if doc.get('format') != 'r2-review-source/1' or doc.get('status') != 'review only; incomplete; do not install':
            raise ValueError('invalid manifest metadata')
        files = doc.get('files')
        if not isinstance(files, dict) or set(names) != set(files) | {MANIFEST}:
            raise ValueError('manifest entry set differs')
        if z.read(NOTICE_NAME) != NOTICE:
            raise ValueError('review notice missing or modified')
        for name, metadata in files.items():
            data = z.read(name)
            if len(data) != metadata.get('bytes') or sha(data) != metadata.get('sha256'):
                raise ValueError('manifest mismatch: ' + name)
    return doc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'verify', 'check'))
    parser.add_argument('archive', nargs='?')
    args = parser.parse_args()
    try:
        if args.command == 'check':
            print(json.dumps(check_source_budget(ROOT), sort_keys=True))
            return 0
        if not args.archive: parser.error('archive is required for build/verify')
        doc = build(ROOT, args.archive) if args.command == 'build' else validate(args.archive)
        data = Path(args.archive).read_bytes()
        print(json.dumps({'archive': args.archive, 'sha256': sha(data), 'bytes': len(data),
                          'files': len(doc['files']), 'status': doc['status']}, sort_keys=True))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        print('review build: %s' % exc, file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__': sys.exit(main())
