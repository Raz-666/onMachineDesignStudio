"""Best-effort grouped publication of already complete files.

Each link is atomic and never overwrites. A set cannot be made visible
atomically on a normal filesystem: on a caught error, links still pointing at
our staged inodes are rolled back. A crash or a concurrent rename during
rollback may leave a partial set; callers must not promise transactions.
"""
import os


def _rollback(links):
    """Remove our known links; report inability to prove complete cleanup.

    A replaced destination belongs to another writer and must not be removed,
    but its replacement means the group can no longer be rolled back as an
    intact set. In particular, do not retry a coherent suffix after that.
    The stat/unlink pair is not a cross-process transaction.
    """
    clean = True
    for temp, target in reversed(links):
        try:
            try:
                target_stat = os.stat(target, follow_symlinks=False)
            except FileNotFoundError:
                continue
            staged_stat = os.stat(temp, follow_symlinks=False)
            if not os.path.samestat(staged_stat, target_stat):
                clean = False
                continue
            os.unlink(target)
        except FileNotFoundError:
            # The private inode disappeared during inspection. If the
            # destination is still present, its ownership is unprovable.
            if os.path.lexists(target):
                clean = False
        except OSError:
            clean = False
    return clean


def publish_group(pairs, collision=None, tick=None, coherent=False):
    """Publish (private temporary path, target path) pairs; return actual paths.

    `collision`, if provided, derives the next candidate from a target path.
    The caller owns the temporary paths and removes them in all cases.
    """
    pairs = list(pairs)
    if not pairs:
        raise ValueError('empty output group')
    targets = [os.path.abspath(os.fspath(target)) for _, target in pairs]
    if len(set(targets)) != len(targets):
        raise ValueError('duplicate output target')
    if coherent and collision is not None and len(pairs) > 1:
        # Retry the *whole* set with one shared suffix generation. Otherwise
        # a pre-existing plate 2 could produce plate 1 without B and plate 2
        # with B, making the new set indistinguishable from an old one.
        candidates = pairs
        for _ in range(10000):
            linked = []
            try:
                for temp, target in candidates:
                    if tick: tick()
                    os.link(temp, target, follow_symlinks=False)
                    linked.append((temp, target))
                return [target for _, target in linked]
            except BaseException as exc:
                if not _rollback(linked):
                    raise OSError('group publication rollback incomplete; inspect outputs') from exc
                if not isinstance(exc, FileExistsError):
                    raise
                candidates = [(temp, collision(target)) for temp, target in candidates]
                next_targets = [os.path.abspath(os.fspath(target)) for _, target in candidates]
                if len(set(next_targets)) != len(next_targets):
                    raise ValueError('duplicate collision target')
        raise FileExistsError('output variants exhausted')
    published = []
    try:
        for temp, target in pairs:
            for _ in range(10000):
                if tick: tick()
                try:
                    os.link(temp, target, follow_symlinks=False)
                except FileExistsError:
                    if collision is None:
                        raise
                    target = collision(target)
                    continue
                published.append((temp, target))
                break
            else:
                raise FileExistsError('output variants exhausted')
        return [target for _, target in published]
    except BaseException as exc:
        if not _rollback(published):
            raise OSError('group publication rollback incomplete; inspect outputs') from exc
        raise
