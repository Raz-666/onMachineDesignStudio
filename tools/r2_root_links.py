#!/usr/bin/env python3
"""Conservative root aliases for Klipper's flat LCD list.

Only symlinks recorded in our manifest *and still pointing to the exact recorded
relative target* can be removed. Existing user/legacy links are never adopted,
retargeted or deleted. A crash before the manifest is saved may leave an
unmanaged alias: this leaks an entry rather than risking user data.
"""
import fcntl
import itertools
import json
import os
import re
import stat
import tempfile
from pathlib import Path

MANIFEST = '.r2-managed-root-links.json'
LOCKFILE = '.r2-managed-root-links.lock'
PRINT_EXTENSIONS = ('.gcode', '.gco', '.g')
_LIMIT_WARNINGS = {}


def _load(root):
    path = root / MANIFEST
    if path.is_symlink():
        raise ValueError('root link manifest must not be a symlink')
    if not path.exists():
        return {}
    if not path.is_file() or path.stat().st_size > 1024 * 1024:
        raise ValueError('invalid root link manifest')
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema') != 'r2-root-links/1' or not isinstance(data.get('links'), dict):
        raise ValueError('invalid root link manifest')
    result = data['links']
    for name, rel in result.items():
        if (not isinstance(name, str) or not name.endswith(PRINT_EXTENSIONS) or
            Path(name).name != name or name.startswith('.') or
            not isinstance(rel, str) or os.path.isabs(rel) or '\\' in rel or
            any(p in ('', '.', '..') for p in rel.split('/')) or '/' not in rel):
            raise ValueError('invalid root link manifest entry')
    return result


def _save(root, links):
    path = root / MANIFEST
    if path.is_symlink():
        raise ValueError('root link manifest must not be a symlink')
    raw = (json.dumps({'schema': 'r2-root-links/1', 'links': links},
                      sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')
    fd, temp = tempfile.mkstemp(prefix='.r2-root-links-', dir=str(root))
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def sync_root_links(directory, cap=200, max_depth=3, quiet=True):
    """Return (created, removed, basename collisions); bounded and fail-closed.

    The cap and depth are existing limitations, not a claim of complete library
    coverage. Never substitute one target for another under an existing name.
    """
    root = Path(directory).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    # Serialize cooperating watcher instances across the complete read/modify/
    # write transaction. Never unlink this lockfile: another process may have
    # it open. flock is released automatically even if the process crashes.
    flags = os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW
    fd = os.open(root / LOCKFILE, flags, 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError('root link lock must be a regular file')
        fcntl.flock(fd, fcntl.LOCK_EX)
        return _sync_locked(root, cap, max_depth, quiet)
    finally:
        os.close(fd)


def _sync_locked(root, cap, max_depth, quiet):
    old = _load(root)
    links = dict(old)
    errors = []
    candidates = []
    deeper_directories = 0
    for dp, dirs, files in os.walk(root, onerror=errors.append, followlinks=False):
        folder = Path(dp)
        depth = len(folder.relative_to(root).parts)
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'crash_archive'
                   and not (folder / d).is_symlink()]
        if depth >= max_depth:
            deeper_directories += len(dirs)
            dirs[:] = []
        if depth == 0:
            continue
        for name in files:
            if (not name.lower().endswith(PRINT_EXTENSIONS)
                    or name.lower().endswith(('.stl.gcode', '.obj.gcode'))
                    or name.startswith('.') or "'" in name or '"' in name
                    or '\\' in name or ';' in name or any(ord(c) < 32 for c in name)):
                continue
            source = folder / name
            from r2_preview_data import is_preview
            if is_preview(source):
                continue
            try:
                if source.is_symlink() or not source.is_file():
                    continue
                candidates.append((source.stat().st_mtime_ns, source.relative_to(root).as_posix()))
            except OSError as exc:
                errors.append(exc)
    # A partial scan must not remove aliases for a temporarily unreadable folder.
    candidates.sort(key=lambda pair: (-pair[0], pair[1]))
    present = {rel for _, rel in candidates}
    counts = {}
    for _, rel in candidates:
        name = Path(rel).name
        counts[name] = counts.get(name, 0) + 1
    duplicates = sum(count - 1 for count in counts.values())
    added = removed = 0

    for name, rel in list(links.items()):
        alias = root / name
        try:
            if not alias.is_symlink() or os.readlink(alias) != rel:
                # Someone changed or removed the link: it is no longer ours.
                del links[name]
            elif not errors and rel not in present:
                alias.unlink()
                del links[name]
                removed += 1
        except OSError:
            # Do not claim successful cleanup if a filesystem operation failed.
            continue

    represented = set(links.values())
    # Existing links, including old versions or user links, are never adopted.
    # If they already expose a source, avoid creating a duplicate alias.
    for entry in root.iterdir():
        try:
            if entry.is_symlink() and entry.name.endswith(PRINT_EXTENSIONS):
                target = entry.resolve(strict=True)
                rel = target.relative_to(root).as_posix()
                if rel in present:
                    represented.add(rel)
        except (OSError, ValueError, RuntimeError):
            continue

    # Klipper falls back to case-insensitive lookup. Never create two root
    # entries which differ only by case and could select an unintended file.
    occupied_names = {entry.name.casefold() for entry in root.iterdir()}
    for _, rel in candidates:
        if rel in represented:
            continue
        if len(links) >= cap:
            break
        parts = rel.split('/')
        source_stem, source_ext = os.path.splitext(parts[-1])
        # The pinned Klipper reference matches extensions case-sensitively.
        ext = source_ext.lower()
        base = source_stem + ext
        prefix = re.sub(r'[^A-Za-z0-9_.-]', '_', '_'.join(parts[:-1]))[:48] or 'folder'
        # Keep aliases within common 255-byte filename limits, including suffix.
        short_base = source_stem.encode('utf-8')[:175].decode('utf-8', 'ignore') + ext
        alternate = prefix + '_' + short_base
        stem, ext = os.path.splitext(alternate)
        options = itertools.chain((base, alternate),
                                  ('%s_%d%s' % (stem, number, ext)
                                   for number in range(2, 10002)))
        for name in options:
            if name.casefold() in occupied_names:
                continue
            try:
                os.symlink(rel, root / name)  # fails, never overwrites
                links[name] = rel
                represented.add(rel)
                occupied_names.add(name.casefold())
                added += 1
                break
            except FileExistsError:
                occupied_names.add(name.casefold())
                continue
            except OSError:
                break
    if links != old:
        _save(root, links)
    missing = len(present - represented)
    warning = (missing, deeper_directories, len(errors))
    if any(warning) and (not quiet or _LIMIT_WARNINGS.get(str(root)) != warning):
        print('[links] LCD list may be incomplete: %d discovered file(s) without '
              'alias, %d deeper folder(s) not scanned, %d scan error(s) '
              '(cap=%d, depth=%d)' % (missing, deeper_directories, len(errors),
                                      cap, max_depth), flush=True)
    if any(warning):
        _LIMIT_WARNINGS[str(root)] = warning
    else:
        _LIMIT_WARNINGS.pop(str(root), None)
    return added, removed, duplicates
