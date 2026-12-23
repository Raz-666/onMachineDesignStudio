"""Classify temporary resource/transport problems without changing requests."""
import errno
import re


# These failures need a correction to permissions, configuration or paths;
# silently retrying them indefinitely cannot repair the request. Resource
# exhaustion (including ENOSPC) remains retryable after the operator frees it.
_PERMANENT_OS_ERRORS = frozenset({
    errno.EACCES, errno.EPERM, errno.EROFS, errno.ENOTDIR, errno.EISDIR,
    errno.ENAMETOOLONG, errno.EINVAL, errno.ELOOP,
})


def is_transient(exc):
    if isinstance(exc, FileExistsError):
        return False
    if isinstance(exc, OSError):
        return exc.errno not in _PERMANENT_OS_ERRORS
    if isinstance(exc, MemoryError):
        return True
    if isinstance(exc, ValueError) and str(exc)=='persistent generator queue full':
        return True
    # Catalogue errors are ValueError subclasses; only explicitly transient
    # cases qualify. Geometry, input and validation errors must remain visible.
    if exc.__class__.__name__ == 'CatalogError':
        text = str(exc)
        return (text.startswith('Catalogue network failed') or
                bool(re.match(r'Catalogue HTTP (?:408|425|429|5[0-9][0-9])\b', text)) or
                text.startswith('Praxis-Slicer fehlgeschlagen') or
                text.startswith('Bricks: zu wenig freier Speicher'))
    return False


def is_remote_unavailable(exc):
    """Only a source transport problem, not local disk/geometry failures."""
    import errno
    import socket
    if isinstance(exc,(ConnectionError,TimeoutError)):
        return True
    if isinstance(exc,socket.gaierror):
        return exc.errno == socket.EAI_AGAIN
    if isinstance(exc,OSError) and exc.errno in (errno.ENETDOWN,errno.ENETUNREACH,errno.EHOSTUNREACH,errno.ETIMEDOUT,errno.ECONNRESET,errno.ECONNREFUSED,errno.ECONNABORTED,errno.EPIPE):
        return True
    if exc.__class__.__name__ == 'CatalogError':
        return str(exc).startswith('Catalogue network failed') or bool(re.match(r'Catalogue HTTP (?:408|425|429|5[0-9][0-9])\b',str(exc)))
    return False
