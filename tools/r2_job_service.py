#!/usr/bin/env python3
"""Non-destructive original-file archive, output validator, and job lifecycle service.

Implements the offline-verifiable File/Job Service layer from the target
architecture without altering live Klipper/Moonraker wire contracts:
  - OriginalArchive: preserves untouched source G-code files with SHA-256
    verification and atomic fsync writes before in-place mutations; enforces
    strict containment inside root_dir and refuses protected image files.
  - validate_job_output: verifies generated G-code and binary STL outputs
    (existence, size, binary STL layout + float finiteness, G-code NUL/NaN/Inf
    absence, EXCLUDE_OBJECT start/end balance, root containment).
  - JobRegistry: thread-safe structured job state machine
    (queued -> running -> validating -> succeeded | failed | cancelled | stuck)
    with duplicate-key suppression and bounded JSON-serializable history.
"""
from collections import OrderedDict
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
import threading
import time

PROTECTED_IMAGE_EXTENSIONS = frozenset({
    '.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp', '.tif', '.tiff',
    '.pgm', '.ppm', '.pbm', '.pnm', '.svg', '.ico', '.heic', '.heif', '.avif',
})

JOB_STATES = frozenset({
    'queued', 'running', 'validating',
    'succeeded', 'failed', 'cancelled', 'stuck', 'interrupted', 'retrying',
})
TERMINAL_JOB_STATES = frozenset({'succeeded', 'failed', 'cancelled',
                                 'interrupted', 'retrying'})
_ALLOWED_TRANSITIONS = {
    'queued': frozenset({'running', 'cancelled', 'failed', 'interrupted'}),
    'running': frozenset({'validating', 'succeeded', 'failed',
                          'cancelled', 'stuck', 'interrupted', 'retrying'}),
    'validating': frozenset({'succeeded', 'failed', 'cancelled',
                             'interrupted'}),
    'stuck': frozenset({'failed', 'cancelled', 'interrupted', 'retrying'}),
    'succeeded': frozenset(),
    'failed': frozenset(),
    'cancelled': frozenset(),
    'interrupted': frozenset(),
    'retrying': frozenset(),
}

_NONFINITE_TOKEN_RE = re.compile(
    r'(?:^|[\s=+-]|\b[A-Z][+-]?)(?:nan|inf|infinity)(?:\b|$)', re.I)
_EO_START_RE = re.compile(r'^\s*EXCLUDE_OBJECT_START\s+NAME=(\S+)')
_EO_END_RE = re.compile(r'^\s*EXCLUDE_OBJECT_END(?:\s+NAME=(\S+))?')
_EO_DEF_RE = re.compile(r'^\s*EXCLUDE_OBJECT_DEFINE\s+NAME=(\S+)')


def sha256_file(path):
    h = hashlib.sha256()
    size = 0
    with open(path, 'rb') as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


def is_protected_image(path):
    name = os.path.basename(str(path)).lower()
    _, ext = os.path.splitext(name)
    return ext in PROTECTED_IMAGE_EXTENSIONS


def _sync_directory(path):
    """Persist a completed rename on filesystems supporting directory fsync."""
    fd = os.open(str(path), os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write_bytes(dst_path, data):
    dst = Path(dst_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.r2atomic_', suffix='.tmp',
                               dir=str(dst.parent))
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, str(dst))
        _sync_directory(dst.parent)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_copy_file(src_path, dst_path, expected=None, *, no_replace=False):
    """Stream-copy and verify before atomic publish; optionally refuse clobber."""
    dst = Path(dst_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    size = 0
    fd, tmp = tempfile.mkstemp(prefix='.r2orig_', suffix='.tmp',
                               dir=str(dst.parent))
    try:
        with os.fdopen(fd, 'wb') as out, open(src_path, 'rb') as inp:
            while True:
                chunk = inp.read(65536)
                if not chunk:
                    break
                h.update(chunk)
                size += len(chunk)
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        if expected is not None and (h.hexdigest(), size) != expected:
            raise IOError("source bytes changed before publication")
        if no_replace:
            # Same-filesystem hard-link publishes atomically only if dst is absent.
            os.link(tmp, str(dst), follow_symlinks=False)
            os.unlink(tmp)
        else:
            os.replace(tmp, str(dst))
        _sync_directory(dst.parent)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return h.hexdigest(), size


def _resolve_inside(root_dir, target_path):
    root = Path(root_dir).resolve(strict=True)
    p = Path(target_path)
    if not p.is_absolute():
        p = root / p
    # Reject symlinks directly on the target before resolving
    if p.is_symlink():
        raise ValueError(f'symlink target refused: {target_path}')
    resolved = p.resolve(strict=False)
    try:
        rel = resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(
            f'path escapes root {root}: {target_path}') from exc
    if not rel.parts:
        raise ValueError('empty relative path')
    return root, resolved, rel.as_posix()


class OriginalArchive:
    """Non-destructive sidecar archive storing verified untouched source files."""

    SCHEMA = 'r2-originals/1'

    def __init__(self, root_dir, archive_dirname='.r2_originals'):
        if not archive_dirname.startswith('.') or '/' in archive_dirname \
                or '\\' in archive_dirname or archive_dirname in ('.', '..'):
            raise ValueError(
                'archive_dirname must be a single hidden directory name')
        self.root = Path(root_dir).resolve(strict=True)
        self.archive_dirname = archive_dirname
        self.archive_dir = self.root / archive_dirname
        self.blobs_dir = self.archive_dir / 'blobs'
        self.manifest_path = self.archive_dir / 'manifest.json'
        self._lock = threading.Lock()

    @contextmanager
    def _archive_lock(self):
        """Serialize archive operations across threads, instances and processes.

        The lock is cooperative: writers which do not use this service are not
        fenced. Open relative to a non-followed directory and refuse symlinks
        or special lock files. Never remove the lock while the archive exists.
        """
        with self._lock:
            if self.archive_dir.is_symlink():
                raise ValueError('unsafe archive directory')
            self.archive_dir.mkdir(mode=0o700, exist_ok=True)
            flags = os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0) | getattr(os, 'O_NOFOLLOW', 0)
            dfd = os.open(self.archive_dir, flags)
            try:
                fd = os.open('.lock', os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0),
                             0o600, dir_fd=dfd)
                try:
                    info = os.fstat(fd)
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                        raise ValueError('unsafe archive lock')
                    fcntl.flock(fd, fcntl.LOCK_EX)
                    try:
                        # Another process may have replaced the path while we
                        # waited. A flock on the old inode would otherwise
                        # falsely appear to protect the current archive.
                        locked = os.fstat(fd)
                        current = os.stat('.lock', dir_fd=dfd, follow_symlinks=False)
                        opened_dir = os.fstat(dfd)
                        current_dir = os.stat(self.archive_dir, follow_symlinks=False)
                        if (not stat.S_ISREG(current.st_mode) or locked.st_nlink != 1
                                or (locked.st_dev, locked.st_ino) != (current.st_dev, current.st_ino)
                                or not stat.S_ISDIR(current_dir.st_mode)
                                or (opened_dir.st_dev, opened_dir.st_ino) != (current_dir.st_dev, current_dir.st_ino)):
                            raise ValueError('archive lock or directory changed while waiting')
                        yield
                    finally:
                        fcntl.flock(fd, fcntl.LOCK_UN)
                finally:
                    os.close(fd)
            finally:
                os.close(dfd)

    def _load_manifest_unlocked(self):
        for p in (self.archive_dir, self.blobs_dir):
            if p.is_symlink() or (p.exists() and not p.is_dir()):
                raise ValueError('unsafe archive directory')
        if self.manifest_path.is_symlink():
            raise ValueError('unsafe archive manifest')
        if not self.manifest_path.exists():
            return {'schema': self.SCHEMA, 'entries': {}}
        if not self.manifest_path.is_file():
            raise ValueError('unsafe archive manifest')
        data = json.loads(self.manifest_path.read_text(encoding='utf-8'))
        if not isinstance(data, dict) or data.get('schema') != self.SCHEMA \
                or not isinstance(data.get('entries'), dict):
            raise ValueError('invalid original archive manifest')
        for rel, entry in data['entries'].items():
            if not isinstance(rel, str) or not rel or rel.startswith('/') or any(x in ('', '.', '..') for x in rel.split('/')):
                raise ValueError('invalid archive relative path')
            if not isinstance(entry, dict) or entry.get('rel_path') != rel:
                raise ValueError('invalid archive entry')
            digest, size = entry.get('sha256'), entry.get('bytes')
            if not isinstance(digest, str) or re.fullmatch(r'[0-9a-f]{64}', digest) is None:
                raise ValueError('invalid archive digest')
            if type(size) is not int or size < 0 or entry.get('blob') != digest + '.orig':
                raise ValueError('invalid archive blob reference')
            revisions = entry.get('revisions', [])
            if not isinstance(revisions, list):
                raise ValueError('invalid archive revisions')
            seen = {digest}
            for revision in revisions:
                if not isinstance(revision, dict) or revision.get('rel_path') != rel:
                    raise ValueError('invalid archive revision')
                rhash, rsize = revision.get('sha256'), revision.get('bytes')
                if (not isinstance(rhash, str) or re.fullmatch(r'[0-9a-f]{64}', rhash) is None
                        or rhash in seen or type(rsize) is not int or rsize < 0
                        or revision.get('blob') != rhash + '.orig'):
                    raise ValueError('invalid archive revision reference')
                seen.add(rhash)
        return data

    def _save_manifest_unlocked(self, data):
        raw = (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True)
               + '\n').encode('utf-8')
        atomic_write_bytes(self.manifest_path, raw)

    def preserve(self, target_path, overwrite_entry=False, record_revision=False):
        """Preserve a source before in-place modification.

        The first entry remains the default restore. When record_revision is
        requested, later distinct pre-write bytes are also retained by hash;
        these are snapshots and may already have been processed by someone.
        """
        if overwrite_entry and record_revision:
            raise ValueError('cannot overwrite first entry and record revision together')
        _, resolved, rel = _resolve_inside(self.root, target_path)
        if rel.split('/', 1)[0] == self.archive_dirname:
            raise ValueError('refusing to archive internal archive files')
        if is_protected_image(resolved):
            raise ValueError(
                f'protected image file must never enter G-code mutation flow: {rel}')
        if not resolved.is_file():
            raise FileNotFoundError(f'source file not found: {rel}')

        with self._archive_lock():
            manifest = self._load_manifest_unlocked()
            existing = manifest['entries'].get(rel)
            if existing and not overwrite_entry:
                blob = self.blobs_dir / existing['blob']
                if blob.is_symlink() or not blob.is_file():
                    raise FileNotFoundError(f'archived original missing or unsafe for {rel}')
                got_sha, got_sz = sha256_file(blob)
                if got_sha != existing['sha256'] or got_sz != existing['bytes']:
                    raise ValueError(f'archived original hash mismatch for {rel}')
                if not record_revision:
                    return dict(existing, already_preserved=True)
                digest, size = sha256_file(resolved)
                for previous in [existing] + existing.get('revisions', []):
                    if previous['sha256'] == digest:
                        old_blob = self.blobs_dir / previous['blob']
                        if old_blob.is_symlink() or not old_blob.is_file():
                            raise FileNotFoundError(f'archived revision missing or unsafe for {rel}')
                        if sha256_file(old_blob) != (digest, size):
                            raise ValueError(f'archived revision hash mismatch for {rel}')
                        return dict(previous, already_preserved=True, first_sha256=existing['sha256'])

            if not existing or overwrite_entry:
                digest, size = sha256_file(resolved)
            blob_name = f'{digest}.orig'
            blob_path = self.blobs_dir / blob_name
            if blob_path.is_symlink():
                raise ValueError(f'unsafe archived blob for {rel}')
            if blob_path.exists():
                if not blob_path.is_file() or sha256_file(blob_path) != (digest, size):
                    raise ValueError(f'archived blob hash mismatch for {rel}')
            else:
                copied_sha, copied_sz = atomic_copy_file(resolved, blob_path, expected=(digest, size))
                if copied_sha != digest or copied_sz != size:
                    raise IOError('source changed while archiving original')
            entry = {
                'rel_path': rel,
                'sha256': digest,
                'bytes': size,
                'blob': blob_name,
                'preserved_at': round(time.time(), 3),
            }
            if existing and record_revision:
                existing.setdefault('revisions', []).append(entry)
            else:
                manifest['entries'][rel] = entry
            self._save_manifest_unlocked(manifest)
            return dict(entry, already_preserved=False,
                        first_sha256=existing['sha256'] if existing and record_revision else digest)

    def restore(self, rel_path, dst_path=None, *, sha256=None, no_replace=False):
        """Restore the first source by default, or a specific archived SHA-256."""
        _, orig_resolved, rel = _resolve_inside(self.root, rel_path)
        if dst_path is None:
            target = orig_resolved
        else:
            _, target, _ = _resolve_inside(self.root, dst_path)
        for path in (orig_resolved, target):
            try:
                path.relative_to(self.archive_dir)
            except ValueError:
                pass
            else:
                raise ValueError('refusing to restore within original archive')
        if is_protected_image(target):
            raise ValueError(f'refusing to overwrite protected image: {target}')
        with self._archive_lock():
            manifest = self._load_manifest_unlocked()
            entry = manifest['entries'].get(rel)
            if not entry:
                raise KeyError(f'no preserved original for {rel}')
            if sha256 is not None:
                if not isinstance(sha256, str) or re.fullmatch(r'[0-9a-f]{64}', sha256) is None:
                    raise ValueError('invalid requested archive digest')
                entry = next((item for item in [entry] + entry.get('revisions', [])
                              if item['sha256'] == sha256), None)
                if entry is None:
                    raise KeyError(f'no preserved revision for {rel}')
            blob = self.blobs_dir / entry['blob']
            if blob.is_symlink() or not blob.is_file():
                raise FileNotFoundError(f'archived blob missing or unsafe for {rel}')
            got_sha, got_sz = sha256_file(blob)
            if got_sha != entry['sha256'] or got_sz != entry['bytes']:
                raise ValueError(f'archived blob hash mismatch for {rel}')
            options = {'expected': (entry['sha256'], entry['bytes'])}
            if no_replace:
                options['no_replace'] = True
            out_sha, out_sz = atomic_copy_file(blob, target, **options)
            if out_sha != entry['sha256'] or out_sz != entry['bytes']:
                raise IOError(f'restored file verification failed for {rel}')
            return str(target)

    def list_entries(self):
        """Return validated archive metadata; this does not verify blob contents."""
        with self._archive_lock():
            manifest = self._load_manifest_unlocked()
            return json.loads(json.dumps(manifest['entries']))

    def verify(self):
        """Verify all archived blobs against manifest hashes."""
        with self._archive_lock():
            manifest = self._load_manifest_unlocked()
            checked = 0
            errors = []
            for rel, entry in sorted(manifest['entries'].items()):
                checked += 1
                for item in [entry] + entry.get('revisions', []):
                    blob = self.blobs_dir / item['blob']
                    if blob.is_symlink() or not blob.is_file():
                        errors.append(f'{rel}: missing blob {item["blob"]}')
                        continue
                    got_sha, got_sz = sha256_file(blob)
                    if got_sha != item['sha256'] or got_sz != item['bytes']:
                        errors.append(f'{rel}: sha256/size mismatch {item["sha256"]}')
            return {'ok': not errors, 'checked': checked, 'errors': errors}


def _validate_binary_stl(path, size):
    errors = []
    if size < 84:
        return ['binary STL shorter than 84-byte header']
    with open(path, 'rb') as fh:
        hdr = fh.read(84)
        n_tri = struct.unpack('<I', hdr[80:84])[0]
        expected = 84 + 50 * n_tri
        if n_tri == 0:
            errors.append('binary STL contains 0 triangles')
        if size != expected:
            errors.append(
                f'binary STL size {size} != expected {expected} ({n_tri} tris)')
            return errors
        for idx in range(n_tri):
            rec = fh.read(50)
            if len(rec) != 50:
                errors.append(f'truncated facet at index {idx}')
                break
            vals = struct.unpack('<12f', rec[:48])
            if not all(math.isfinite(v) for v in vals):
                errors.append(f'non-finite float in facet {idx}')
                break
            ax, ay, az, bx, by, bz, cx, cy, cz = vals[3:12]
            ux, uy, uz = bx - ax, by - ay, bz - az
            vx, vy, vz = cx - ax, cy - ay, cz - az
            area2 = math.sqrt(
                (uy * vz - uz * vy) ** 2
                + (uz * vx - ux * vz) ** 2
                + (ux * vy - uy * vx) ** 2)
            if area2 < 1e-12:
                errors.append(f'degenerate zero-area facet at index {idx}')
                break
    return errors


def _validate_text_gcode(path):
    errors = []
    cmd_lines = 0
    eo_defs = set()
    eo_open = None
    eo_starts = 0
    eo_ends = 0
    with open(path, 'rb') as fh:
        for lno, raw in enumerate(fh, 1):
            if b'\x00' in raw:
                errors.append(f'line {lno}: NUL byte in G-code')
                break
            line = raw.decode('utf-8', errors='replace').rstrip('\r\n')
            ls = line.strip()
            if not ls or ls.startswith(';'):
                continue
            code = ls.split(';', 1)[0].strip()
            if not code:
                continue
            cmd_lines += 1
            # Skip quoted RESPOND/NOTIFY/M117 prose when checking NaN/Inf tokens
            head_cmd = code.split(None, 1)[0].upper()
            if head_cmd not in ('RESPOND', 'NOTIFY', 'M117', 'M118',
                                '_FILE_INFO', 'EXCLUDE_OBJECT_DEFINE',
                                'EXCLUDE_OBJECT_START', 'EXCLUDE_OBJECT_END'):
                if _NONFINITE_TOKEN_RE.search(code):
                    errors.append(f'line {lno}: non-finite token in command')
                    break
            md = _EO_DEF_RE.match(code)
            if md:
                eo_defs.add(md.group(1))
                continue
            ms = _EO_START_RE.match(code)
            if ms:
                eo_starts += 1
                nm = ms.group(1)
                if eo_open is not None:
                    errors.append(
                        f'line {lno}: EXCLUDE_OBJECT_START {nm} while {eo_open} is open')
                    break
                if eo_defs and nm not in eo_defs:
                    errors.append(
                        f'line {lno}: EXCLUDE_OBJECT_START {nm} not defined')
                    break
                eo_open = nm
                continue
            me = _EO_END_RE.match(code)
            if me:
                eo_ends += 1
                nm = me.group(1)
                if eo_open is None:
                    errors.append(f'line {lno}: EXCLUDE_OBJECT_END without open object')
                    break
                if nm and nm != eo_open:
                    errors.append(
                        f'line {lno}: EXCLUDE_OBJECT_END {nm} != open {eo_open}')
                    break
                eo_open = None
    if cmd_lines == 0 and not errors:
        errors.append('G-code contains zero executable commands')
    if eo_starts != eo_ends and not errors:
        errors.append(
            f'unbalanced EXCLUDE_OBJECT ({eo_starts} starts vs {eo_ends} ends)')
    return errors


def _validate_generated_obj(path):
    """Validate the simple interleaved vertex/triangle OBJ that we export.

    Structural checks only, not a watertightness or physical-printability test.
    """
    vertices = faces = 0
    try:
        with open(path, 'r', encoding='utf-8', errors='strict') as source:
            for number, line in enumerate(source, 1):
                parts = line.split()
                if not parts or parts[0].startswith('#'):
                    continue
                if parts[0] == 'v':
                    if len(parts) != 4 or not all(math.isfinite(float(v)) for v in parts[1:]):
                        return ['invalid OBJ vertex at line %d' % number]
                    vertices += 1
                elif parts[0] == 'f':
                    if len(parts) != 4:
                        return ['invalid OBJ face at line %d' % number]
                    indices = [int(v) for v in parts[1:]]
                    if any(i < 1 or i > vertices for i in indices) or len(set(indices)) != 3:
                        return ['invalid OBJ face indices at line %d' % number]
                    faces += 1
                else:
                    return ['unexpected OBJ record at line %d' % number]
    except (OSError, UnicodeError, ValueError, OverflowError) as exc:
        return ['unreadable or malformed OBJ: %s' % exc]
    return [] if vertices and faces else ['OBJ needs vertices and faces']


def validate_job_output(path, root_dir=None):
    """Validate a single job output artifact without modifying it."""
    p_str = str(path or '')
    errors = []
    if not p_str:
        return {'ok': False, 'path': p_str, 'kind': 'missing',
                'bytes': 0, 'sha256': None, 'errors': ['empty output path']}
    p = Path(p_str)
    if root_dir is not None:
        try:
            _, p, _ = _resolve_inside(root_dir, p)
        except ValueError as exc:
            return {'ok': False, 'path': p_str, 'kind': 'invalid',
                    'bytes': 0, 'sha256': None, 'errors': [str(exc)]}
    elif p.is_symlink():
        return {'ok': False, 'path': p_str, 'kind': 'symlink',
                'bytes': 0, 'sha256': None,
                'errors': [f'symlink output refused: {p_str}']}
    if is_protected_image(p):
        return {'ok': False, 'path': str(p), 'kind': 'protected_image',
                'bytes': 0, 'sha256': None,
                'errors': [f'protected image must not be a job output: {p.name}']}
    if not p.is_file():
        return {'ok': False, 'path': str(p), 'kind': 'missing',
                'bytes': 0, 'sha256': None,
                'errors': [f'output file missing: {p}']}
    digest, size = sha256_file(p)
    if size <= 0:
        return {'ok': False, 'path': str(p), 'kind': 'empty',
                'bytes': 0, 'sha256': digest,
                'errors': [f'output file is empty: {p.name}']}
    low = p.name.lower()
    if low.endswith('.obj.gcode'):
        kind = 'obj'
        errors.extend(_validate_generated_obj(p))
    elif low.endswith('.stl') or low.endswith('.stl.gcode'):
        kind = 'stl'
        errors.extend(_validate_binary_stl(p, size))
    elif low.endswith(('.gcode', '.gco', '.g')):
        kind = 'gcode'
        errors.extend(_validate_text_gcode(p))
    else:
        kind = 'other'
    return {
        'ok': not errors,
        'path': str(p),
        'kind': kind,
        'bytes': size,
        'sha256': digest,
        'errors': errors,
    }


class JobRegistry:
    """Thread-safe structured lifecycle tracker for background/offline jobs."""

    def __init__(self, max_history=64, persist_path=None):
        self.max_history = max(8, int(max_history))
        self.persist_path = str(persist_path) if persist_path else None
        self._lock = threading.Lock()
        self._seq = 0
        self._jobs = OrderedDict()     # job_id -> record dict
        self._active_by_key = {}       # key -> job_id
        if self.persist_path:
            with self._lock:
                self._load_unlocked()

    # -- durability (A38-06): the register survives a watcher restart ------
    # Each mutation writes one atomic JSON snapshot. On load every unfinished
    # record becomes 'interrupted' - a restart may already have published
    # output, so nothing is silently replayed and the dedup keys are freed.
    _PERSIST_SCHEMA = 'r2-jobs-persist/1'
    _PERSIST_MAX_BYTES = 2 * 1024 * 1024

    def _persist_unlocked(self):
        if not self.persist_path:
            return
        data = {
            'schema': self._PERSIST_SCHEMA,
            'seq': self._seq,
            'jobs': list(self._jobs.values()),
        }
        try:
            atomic_write_bytes(self.persist_path,
                               json.dumps(data, sort_keys=True).encode('utf-8'))
        except OSError:
            pass   # snapshot is best effort; the process copy stays authoritative

    def _load_unlocked(self):
        try:
            st = os.stat(self.persist_path)
            if not stat.S_ISREG(st.st_mode) or st.st_size > self._PERSIST_MAX_BYTES:
                return
            with open(self.persist_path, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return
        if not isinstance(data, dict) or data.get('schema') != self._PERSIST_SCHEMA:
            return
        now = round(time.time(), 3)
        for rec in (data.get('jobs') or []):
            if not isinstance(rec, dict):
                continue
            jid = rec.get('job_id')
            state = rec.get('state')
            if (not isinstance(jid, str) or not jid.startswith('job-')
                    or state not in JOB_STATES or 'key' not in rec):
                continue
            rec.setdefault('outputs', [])
            rec.setdefault('validation', [])
            if state not in TERMINAL_JOB_STATES:
                rec['state'] = 'interrupted'
                rec['error'] = str(rec.get('error') or '') + \
                    ('; ' if rec.get('error') else '') + \
                    'watcher restarted before completion; inspect outputs'
                rec['finished_at'] = now
            self._jobs[jid] = rec
            try:
                self._seq = max(self._seq, int(jid.split('-', 1)[1]))
            except (IndexError, ValueError):
                pass
        for jid, rec in self._jobs.items():
            if rec['state'] not in TERMINAL_JOB_STATES:
                self._active_by_key.setdefault(str(rec['key']), jid)
        self._trim_unlocked()
        if self._jobs:
            self._persist_unlocked()

    def enqueue(self, name, key, ram_min_mb=60):
        """Register a queued job; returns (job_id, accepted_bool)."""
        key = str(key)
        with self._lock:
            existing_id = self._active_by_key.get(key)
            if existing_id is not None:
                rec = self._jobs.get(existing_id)
                if rec and rec['state'] not in TERMINAL_JOB_STATES:
                    return existing_id, False
                self._active_by_key.pop(key, None)
            self._seq += 1
            jid = f'job-{self._seq:06d}'
            now = round(time.time(), 3)
            self._jobs[jid] = {
                'job_id': jid,
                'name': str(name),
                'key': key,
                'state': 'queued',
                'ram_min_mb': int(ram_min_mb),
                'created_at': now,
                'started_at': None,
                'finished_at': None,
                'outputs': [],
                'validation': [],
                'error': None,
            }
            self._active_by_key[key] = jid
            self._trim_unlocked()
            self._persist_unlocked()
            return jid, True

    def _trim_unlocked(self):
        if len(self._jobs) <= self.max_history:
            return
        drop = []
        for jid, rec in self._jobs.items():
            if len(self._jobs) - len(drop) <= self.max_history:
                break
            if rec['state'] in TERMINAL_JOB_STATES:
                drop.append(jid)
        for jid in drop:
            self._jobs.pop(jid, None)

    def transition(self, job_id, new_state, *, error=None, outputs=None,
                   validation=None):
        """Move job_id to new_state, enforcing allowed lifecycle transitions."""
        if new_state not in JOB_STATES:
            raise ValueError(f'unknown job state: {new_state!r}')
        with self._lock:
            rec = self._jobs.get(job_id)
            if rec is None:
                raise KeyError(f'unknown job_id: {job_id!r}')
            cur = rec['state']
            if new_state not in _ALLOWED_TRANSITIONS[cur]:
                raise ValueError(
                    f'illegal job transition {cur!r} -> {new_state!r}')
            now = round(time.time(), 3)
            rec['state'] = new_state
            if new_state == 'running' and rec['started_at'] is None:
                rec['started_at'] = now
            if outputs is not None:
                rec['outputs'] = [str(o) for o in outputs]
            if validation is not None:
                rec['validation'] = list(validation)
            if error is not None:
                rec['error'] = str(error)
            if new_state in TERMINAL_JOB_STATES:
                rec['finished_at'] = now
                if self._active_by_key.get(rec['key']) == job_id:
                    self._active_by_key.pop(rec['key'], None)
            self._persist_unlocked()
            return dict(rec)

    def active_job_for_key(self, key):
        with self._lock:
            jid = self._active_by_key.get(str(key))
            if jid is None:
                return None
            rec = self._jobs.get(jid)
            if not rec or rec['state'] in TERMINAL_JOB_STATES:
                return None
            return dict(rec)

    def get(self, job_id):
        with self._lock:
            rec = self._jobs.get(job_id)
            return dict(rec) if rec else None

    def snapshot(self):
        with self._lock:
            jobs = [dict(r, outputs=list(r['outputs']),
                         validation=list(r['validation']))
                    for r in self._jobs.values()]
            counts = {}
            for r in jobs:
                counts[r['state']] = counts.get(r['state'], 0) + 1
            return {
                'schema': 'r2-jobs/1',
                'total_recorded': len(jobs),
                'active_keys': sorted(self._active_by_key.keys()),
                'counts': counts,
                'jobs': jobs,
            }

    def run_sync(self, job_id, fn, *, root_dir=None,
                 remove_invalid_outputs=False):
        """Execute fn() through running -> validating -> succeeded/failed."""
        self.transition(job_id, 'running')
        try:
            raw_outs = fn() or []
        except Exception as exc:                              # noqa: BLE001
            return self.transition(
                job_id, 'failed', error=f'{exc.__class__.__name__}: {exc}')
        if isinstance(raw_outs, (str, os.PathLike)):
            outs = [str(raw_outs)]
        else:
            outs = [str(o) for o in raw_outs if o]
        if not outs:
            # A job that announces no artifact never succeeds: the family
            # contract requires at least one validated output (A38-06).
            return self.transition(
                job_id, 'failed', outputs=[],
                error='job produced no outputs')
        self.transition(job_id, 'validating', outputs=outs)
        checks = [validate_job_output(o, root_dir=root_dir) for o in outs]
        bad = [c for c in checks if not c['ok']]
        if bad:
            if remove_invalid_outputs:
                for c in bad:
                    p = c.get('path')
                    if p and not is_protected_image(p) and os.path.isfile(p):
                        try:
                            os.unlink(p)
                        except OSError:
                            pass
            msg = '; '.join(
                f'{os.path.basename(c["path"])}: {", ".join(c["errors"])}'
                for c in bad)
            return self.transition(
                job_id, 'failed', outputs=outs, validation=checks, error=msg)
        return self.transition(
            job_id, 'succeeded', outputs=outs, validation=checks)
