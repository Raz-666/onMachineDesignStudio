"""Recognize our PNG sidecars by an embedded, early PNG ownership chunk.

A filename alone is not ownership: .png.gcode is also used by plot uploads.
The marker never licenses deletion or overwriting of a file.
"""
import os
import struct
import zlib

PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
MARKER_TEXT = b'R2-PREVIEW\x00generated-path-image/1'


def png_marker():
    tag = b'tEXt'
    return struct.pack('>I', len(MARKER_TEXT)) + tag + MARKER_TEXT + struct.pack('>I', zlib.crc32(tag + MARKER_TEXT) & 0xffffffff)


def mark_png(data):
    if not data.startswith(PNG_SIGNATURE) or data[12:16] != b'IHDR' or len(data) < 33:
        raise ValueError('not a valid PNG header')
    return data[:33] + png_marker() + data[33:]


def is_preview_at(name, dir_fd=None):
    if not str(name).lower().endswith('.png.gcode'):
        return False
    try:
        fd = os.open(name, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0), dir_fd=dir_fd)
        try:
            head = os.read(fd, 33 + len(png_marker()))
        finally:
            os.close(fd)
        return head.startswith(PNG_SIGNATURE) and head[12:16] == b'IHDR' and head[33:] == png_marker()
    except OSError:
        return False


def is_preview(path):
    return is_preview_at(os.fspath(path))
