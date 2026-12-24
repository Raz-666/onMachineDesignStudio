#!/usr/bin/env python3
"""Read-only preliminary inspection of an explicitly identified update ZIP.

This is NOT an installer, full release-manifest verification or authorization
for an update. It neither stages nor extracts the archive. An independently
obtained digest is mandatory; a digest alone does not authenticate its origin.
The current update.sh does not call this tool, and an older installed updater
will not acquire these checks just because this file exists in a new ZIP.
"""
import argparse
import hashlib
import os
import re
import stat
import sys
import zipfile
import zlib

PREFIX = 'klipper-e3-r2d2/'
MAX_ARCHIVE_BYTES = 512 * 1024 * 1024
MAX_MEMBER_BYTES = 256 * 1024 * 1024
MAX_TOTAL_BYTES = 1024 * 1024 * 1024
MAX_MEMBERS = 12000
MARKER_LIMIT = 8 * 1024 * 1024
REQUIRED = frozenset({
    'setup.sh', 'update.sh', 'macros/01_state.cfg', 'web/index.html',
    'tools/r2_postproc.py', 'tools/r2_postproc_next.py', 'tools/r2_root_links.py',
})
MARKERS = {
    'macros/01_state.cfg': rb"(?m)^\s*variable_version:\s*'([^']+)'",
    'tools/r2_postproc.py': rb"(?m)^POSTPROC_RELEASE\s*=\s*'([^']+)'",
    'web/index.html': rb'<span id="ver">([^<]+)</span>',
}
FORBIDDEN_NAMES = frozenset({'printer.cfg', 'variables.cfg', 'r2_hardware.cfg', 'moonraker.conf'})
FORBIDDEN_DIRS = frozenset({'.git', '.venv', '__pycache__', 'releases', 'r2_backups', 'uploads_ref'})


class PreflightError(ValueError):
    pass


def _fingerprint(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _hash_file(f):
    f.seek(0)
    h = hashlib.sha256()
    while True:
        part = f.read(1024 * 1024)
        if not part:
            return h.hexdigest()
        h.update(part)


def _name(info):
    raw = info.orig_filename
    if raw != info.filename or '\x00' in raw or '\\' in raw or any(ord(c) < 32 or ord(c) == 127 for c in raw):
        raise PreflightError('unsafe ZIP member name')
    if not raw.startswith(PREFIX) or raw == PREFIX:
        raise PreflightError('member outside package root or root-only entry')
    directory = info.is_dir()
    rel = raw[len(PREFIX):]
    if directory:
        rel = rel[:-1]
    parts = rel.split('/')
    if any(not p or p in ('.', '..') or ':' in p for p in parts):
        raise PreflightError('unsafe ZIP path component')
    if parts[-1].lower() in FORBIDDEN_NAMES or any(p.lower() in FORBIDDEN_DIRS for p in parts):
        raise PreflightError('runtime or local configuration in package')
    mode = info.external_attr >> 16
    kind = stat.S_IFMT(mode)
    if kind not in (0, stat.S_IFDIR if directory else stat.S_IFREG):
        raise PreflightError('ZIP member is not a regular file or directory')
    if mode & 0o7000:
        raise PreflightError('special permission bits in package')
    return rel, directory


def inspect_zip(path, expected_sha256, version):
    """Inspect one open file descriptor; return facts, never apply or stage it.

    The final fingerprint and rehash detect common concurrent modifications,
    but do not reserve source bytes against arbitrary writers or path swaps.
    Apply must later use its own pinned/staged snapshot and repeat validation.
    """
    if not re.fullmatch(r'[0-9a-f]{64}', expected_sha256):
        raise PreflightError('expected SHA-256 must be 64 lowercase hex digits')
    if not re.fullmatch(r'R2-\d{4}-\d{2}-\d{2}\.\d+[a-z]*', version):
        raise PreflightError('invalid expected release version')
    if not hasattr(os, 'O_NOFOLLOW'):
        raise PreflightError('O_NOFOLLOW unavailable')
    flags = os.O_RDONLY | os.O_NOFOLLOW | getattr(os, 'O_CLOEXEC', 0) | getattr(os, 'O_NONBLOCK', 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise PreflightError('cannot safely open candidate') from exc
    with os.fdopen(fd, 'rb') as f:
        before = os.fstat(f.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_ARCHIVE_BYTES:
            raise PreflightError('candidate is not a regular file or exceeds archive budget')
        if _hash_file(f) != expected_sha256:
            raise PreflightError('candidate SHA-256 mismatch')
        f.seek(0)
        try:
            with zipfile.ZipFile(f) as z:
                entries = z.infolist()
                if not entries or len(entries) > MAX_MEMBERS:
                    raise PreflightError('invalid ZIP member count')
                names, files, dirs, markers = set(), set(), set(), {}
                total = 0
                for info in entries:
                    name, directory = _name(info)
                    if name in names:
                        raise PreflightError('duplicate ZIP member')
                    names.add(name)
                    (dirs if directory else files).add(name)
                    if info.flag_bits & 1 or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                        raise PreflightError('encrypted or unsupported ZIP member')
                    if info.file_size > MAX_MEMBER_BYTES:
                        raise PreflightError('ZIP member exceeds budget')
                    total += info.file_size
                    if total > MAX_TOTAL_BYTES:
                        raise PreflightError('ZIP expanded size exceeds budget')
                for name in names:
                    parts = name.split('/')
                    if any('/'.join(parts[:i]) in files for i in range(1, len(parts))):
                        raise PreflightError('ZIP file/directory path conflict')
                if not REQUIRED <= files:
                    raise PreflightError('required product files missing')
                for info in entries:
                    name, directory = _name(info)
                    if directory:
                        if info.file_size:
                            raise PreflightError('nonempty ZIP directory')
                        continue
                    capture = name in MARKERS or name == 'tools/r2_postproc_next.py'
                    if capture and info.file_size > MARKER_LIMIT:
                        raise PreflightError('version marker file too large')
                    data = bytearray() if capture else None
                    actual = 0
                    with z.open(info) as member:
                        while True:
                            chunk = member.read(65536)
                            if not chunk:
                                break
                            actual += len(chunk)
                            if actual > info.file_size or actual > MAX_MEMBER_BYTES:
                                raise PreflightError('ZIP member expanded beyond budget')
                            if data is not None:
                                data.extend(chunk)
                    if actual != info.file_size:
                        raise PreflightError('ZIP member size mismatch')
                    if data is not None:
                        markers[name] = bytes(data)
                for name, pattern in MARKERS.items():
                    found = re.findall(pattern, markers[name])
                    if len(found) != 1 or found[0] != version.encode('ascii'):
                        raise PreflightError('release marker mismatch: ' + name)
                if (re.search(rb'(?m)^\s*\[r2_sd_file_guard\]\s*$',
                              markers['macros/01_state.cfg']) and
                        not {'tools/r2_sd_file_guard.py', 'tools/r2_install_sd_guard.py'} <= files):
                    raise PreflightError('SD guard configured but required files missing')
                if (re.search(rb'(?m)^\s*\[r2_queue_intake\]\s*$',
                              markers['macros/01_state.cfg']) and
                        not {'tools/r2_queue_intake.py', 'tools/r2_install_sd_guard.py'} <= files):
                    raise PreflightError('queue intake configured but required files missing')
                if (re.search(rb'(?m)^\s*(?:import r2_imaging\b|from r2_imaging\s+import\b)',
                              markers['tools/r2_postproc.py']) and
                        'tools/r2_imaging.py' not in files):
                    raise PreflightError('postprocessor imaging module missing')
                if (b'from r2_giftbox_geometry import' in markers['tools/r2_postproc.py'] and
                        not {'tools/r2_giftbox_geometry.py', 'tools/r2_giftbox_plan.py'} <= files):
                    raise PreflightError('giftbox geometry or planning module missing')
                legacy = markers['tools/r2_postproc_next.py']
                legacy_versions = re.findall(rb"(?m)^POSTPROC_RELEASE\s*=\s*'([^']+)'", legacy)
                shim = (b'R2_POSTPROC_COMPAT_SHIM = 1' in legacy and
                        b".with_name('r2_postproc.py')" in legacy and
                        b"exec(_compat_loader.get_code('r2_postproc'), globals())" in legacy)
                if not (legacy_versions == [version.encode('ascii')] or (not legacy_versions and shim)):
                    raise PreflightError('legacy entry point version mismatch')
        except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, OSError,
                RuntimeError, UnicodeError, OverflowError, NotImplementedError, zlib.error) as exc:
            raise PreflightError('invalid or unreadable ZIP') from exc
        if _fingerprint(os.fstat(f.fileno())) != _fingerprint(before) or _hash_file(f) != expected_sha256:
            raise PreflightError('candidate changed during inspection')
        if _fingerprint(os.fstat(f.fileno())) != _fingerprint(before):
            raise PreflightError('candidate changed during final hash')
        return {'sha256': expected_sha256, 'version': version, 'members': len(entries), 'expanded_bytes': total}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', help='explicit update ZIP; not extracted')
    parser.add_argument('--sha256', required=True, help='expected digest from an independent trusted record')
    parser.add_argument('--version', required=True, help='expected version, e.g. R2-2026-11-30.107')
    args = parser.parse_args(argv)
    try:
        result = inspect_zip(args.archive, args.sha256, args.version)
    except PreflightError as exc:
        print('REFUSED:', exc, file=sys.stderr)
        return 1
    print('Preliminary checks passed:', result)
    print('NOT installation approval: completeness, authenticity, update, rollback and machine safety remain unverified.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
