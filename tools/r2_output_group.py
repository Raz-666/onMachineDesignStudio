"""Best-effort grouped publication of already complete files.

Each link is atomic and never overwrites. A set cannot be made visible
atomically on a normal filesystem: on a caught error, links still pointing at
our staged inodes are rolled back. A crash or a concurrent rename during
rollback may leave a partial set; callers must not promise transactions.
"""
import os


def publish_group(pairs, collision=None, tick=None):
    """Publish (private temporary path, target path) pairs; return actual paths.

    `collision`, if provided, derives the next candidate from a target path.
    The caller owns the temporary paths and removes them in all cases.
    """
    pairs = list(pairs)
    published = []
    try:
        if tick:
            tick()
        for temp, target in pairs:
            for _ in range(10000):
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
    except BaseException:
        for temp, target in reversed(published):
            try:
                # Never intentionally remove a file that replaced our link.
                if os.path.samestat(os.stat(temp, follow_symlinks=False),
                                    os.stat(target, follow_symlinks=False)):
                    os.unlink(target)
            except OSError:
                pass
        raise
