"""Classify temporary resource/transport problems without changing requests."""
import re


def is_transient(exc):
    if isinstance(exc, FileExistsError):
        return False
    if isinstance(exc, (OSError, MemoryError)):
        return True
    # Catalogue errors are ValueError subclasses; only explicitly transient
    # cases qualify. Geometry, input and validation errors must remain visible.
    if exc.__class__.__name__ == 'CatalogError':
        text = str(exc)
        return (text.startswith('Catalogue network failed') or
                bool(re.match(r'Catalogue HTTP (?:429|5[0-9][0-9])\b', text)) or
                text.startswith('Praxis-Slicer fehlgeschlagen') or
                text.startswith('Bricks: zu wenig freier Speicher'))
    return False
