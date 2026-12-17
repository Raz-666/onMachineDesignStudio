# SPDX-License-Identifier: GPL-3.0-or-later
"""Klipper extra: survive disappearing entries during SD file-list creation.

Normal listings are delegated unchanged to Klipper. Only if its recursive
listing raises FileNotFoundError do we repeat it, skipping vanished entries.
No source files or symlinks are removed or modified.
"""
import logging
import os
import importlib.util as _preview_import
_preview_spec = _preview_import.spec_from_file_location(
    '_r2_preview_data', os.path.join(os.path.dirname(os.path.realpath(__file__)), 'r2_preview_data.py'))
_preview_data = _preview_import.module_from_spec(_preview_spec)
_preview_spec.loader.exec_module(_preview_data)

MAX_ENTRIES = 100000
MAX_DIRS = 10000


def _rescan(sd, extensions):
    root = sd.sdcard_dirname
    result = []
    dirs_seen = 0
    entries_seen = 0
    def fail(error):
        raise error
    for folder, dirs, files in os.walk(root, followlinks=True, onerror=fail):
        dirs_seen += 1
        if dirs_seen > MAX_DIRS:
            raise OSError('SD directory limit exceeded')
        for name in files:
            entries_seen += 1
            if entries_seen > MAX_ENTRIES:
                raise OSError('SD entry limit exceeded')
            ext = name[name.rfind('.') + 1:]
            if ext not in extensions:
                continue
            path = os.path.join(folder, name)
            try:
                size = os.path.getsize(path)
            except FileNotFoundError:
                logging.warning('R2 SD guard: skipping disappeared SD entry %r', path)
                continue
            result.append((path[len(root) + 1:], size))
    return sorted(result, key=lambda item: item[0].lower())


class SDFileGuard:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.printer.register_event_handler('klippy:connect', self._connect)

    def _connect(self):
        sd = self.printer.lookup_object('virtual_sdcard', None)
        if sd is None:
            logging.info('R2 SD guard: no virtual_sdcard configured')
            return
        if getattr(sd, '_r2_sd_file_guard_active', False):
            return
        original = sd.get_file_list
        # Obtain Klipper's actual extension list, never guess its version.
        function = getattr(original, '__func__', None)
        extensions = getattr(function, '__globals__', {}).get('VALID_GCODE_EXTS')
        if not isinstance(extensions, (list, tuple, set, frozenset)):
            raise self.printer.config_error('R2 SD guard: unsupported Klipper virtual_sdcard')
        gcode = self.printer.lookup_object('gcode')

        def safe_list(check_subdirs=False):
            try:
                return [row for row in original(check_subdirs)
                        if not _preview_data.is_preview(os.path.join(sd.sdcard_dirname, row[0]))]
            except FileNotFoundError:
                if not check_subdirs:
                    raise gcode.error('SD file listing changed; retry selection')
                logging.exception('R2 SD guard: Klipper list failed; retrying safely')
                try:
                    return [row for row in _rescan(sd, extensions)
                            if not _preview_data.is_preview(os.path.join(sd.sdcard_dirname, row[0]))]
                except OSError:
                    logging.exception('R2 SD guard: safe SD rescan failed')
                    raise gcode.error('SD file listing unavailable; check Klipper log')
            except OSError:
                logging.exception('R2 SD guard: SD listing failed')
                raise gcode.error('SD file listing unavailable; check Klipper log')
        sd.get_file_list = safe_list
        sd._r2_sd_file_guard_active = True
        logging.info('R2 SD guard: recursive listing protection active')


def load_config(config):
    return SDFileGuard(config)
