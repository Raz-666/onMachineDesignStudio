#!/usr/bin/env python3
"""Regressions for original preservation, object ordering and read-only menu checks."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import menu_json_export
import menu_sync_check
import r2_job_service as jobs


class OriginalArchiveSafety(unittest.TestCase):
    def test_missing_or_corrupt_first_blob_never_redefines_original(self):
        for damage in ('missing', 'corrupt'):
            with self.subTest(damage=damage), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                source = root / 'upload.gcode'
                source.write_bytes(b'G1 X1\n')
                archive = jobs.OriginalArchive(root)
                original = archive.preserve(source)
                manifest = archive.manifest_path.read_bytes()
                blob = archive.blobs_dir / original['blob']
                source.write_bytes(b'G1 X2\n')  # a previously processed file
                if damage == 'missing':
                    blob.unlink()
                    exception = FileNotFoundError
                else:
                    blob.write_bytes(b'corrupted original')
                    exception = ValueError
                with self.assertRaises(exception):
                    archive.preserve(source)
                self.assertEqual(manifest, archive.manifest_path.read_bytes())
                self.assertEqual(b'G1 X2\n', source.read_bytes())
                self.assertEqual([blob] if damage == 'corrupt' else [], list(archive.blobs_dir.iterdir()))

    def test_existing_content_addressed_blob_is_verified_before_manifest_write(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'upload.gcode'
            data = b'G1 X1\n'
            source.write_bytes(data)
            archive = jobs.OriginalArchive(root)
            archive.blobs_dir.mkdir(parents=True)
            blob = archive.blobs_dir / (hashlib.sha256(data).hexdigest() + '.orig')
            blob.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'blob hash mismatch'):
                archive.preserve(source)
            self.assertFalse(archive.manifest_path.exists())
            self.assertEqual(b'wrong', blob.read_bytes())
            self.assertEqual(data, source.read_bytes())

    def test_restore_changed_blob_never_publishes_bad_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'upload.gcode'
            source.write_bytes(b'original')
            archive = jobs.OriginalArchive(root)
            entry = archive.preserve(source)
            target = root / 'restore.gcode'
            target.write_bytes(b'keep existing target')
            original_copy = jobs.atomic_copy_file

            def corrupt_after_check(src, dst, **kwargs):
                Path(src).write_bytes(b'changed between check and copy')
                return original_copy(src, dst, **kwargs)

            with mock.patch.object(jobs, 'atomic_copy_file', side_effect=corrupt_after_check):
                with self.assertRaises(OSError):
                    archive.restore('upload.gcode', target)
            self.assertEqual(b'keep existing target', target.read_bytes())
            self.assertFalse(list(root.glob('.r2orig_*.tmp')))
            self.assertEqual(entry['sha256'], json.loads(archive.manifest_path.read_text())['entries']['upload.gcode']['sha256'])

    def test_restore_rejects_internal_archive_destinations_and_aliases(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'upload.gcode'
            source.write_bytes(b'original')
            archive = jobs.OriginalArchive(root)
            entry = archive.preserve(source)
            before_manifest = archive.manifest_path.read_bytes()
            blob = archive.blobs_dir / entry['blob']
            before_blob = blob.read_bytes()
            alias = root / 'alias'
            alias.symlink_to(archive.archive_dir, target_is_directory=True)
            for target in (archive.manifest_path, blob, archive.archive_dir / 'new', alias / 'new'):
                with self.subTest(target=target), self.assertRaises(ValueError):
                    archive.restore('upload.gcode', target)
            self.assertEqual(before_manifest, archive.manifest_path.read_bytes())
            self.assertEqual(before_blob, blob.read_bytes())
            self.assertFalse((archive.archive_dir / 'new').exists())

    def test_invalid_entries_and_symlinks_fail_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'upload.gcode'
            source.write_bytes(b'original')
            archive = jobs.OriginalArchive(root)
            entry = archive.preserve(source)
            good = json.loads(archive.manifest_path.read_text())
            for field, value in (('blob', '../../upload.gcode'), ('sha256', 'bad'),
                                 ('bytes', True), ('rel_path', '../upload.gcode')):
                with self.subTest(field=field):
                    damaged = json.loads(json.dumps(good))
                    damaged['entries']['upload.gcode'][field] = value
                    archive.manifest_path.write_text(json.dumps(damaged))
                    for action in (lambda: archive.restore('upload.gcode'), archive.verify,
                                   lambda: archive.preserve(source)):
                        with self.assertRaises(ValueError):
                            action()
                    self.assertEqual(b'original', source.read_bytes())
            archive.manifest_path.write_text(json.dumps(good))
            blob = archive.blobs_dir / entry['blob']
            blob.unlink()
            blob.symlink_to(source)
            with self.assertRaises(FileNotFoundError):
                archive.restore('upload.gcode')
            self.assertFalse(archive.verify()['ok'])
            with self.assertRaises(FileNotFoundError):
                archive.preserve(source)
            self.assertEqual(b'original', source.read_bytes())

    def test_preserve_changed_copy_does_not_publish_blob_or_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'upload.gcode'
            source.write_bytes(b'original')
            archive = jobs.OriginalArchive(root)
            original_copy = jobs.atomic_copy_file

            def change_source(src, dst, **kwargs):
                Path(src).write_bytes(b'changed')
                return original_copy(src, dst, **kwargs)

            with mock.patch.object(jobs, 'atomic_copy_file', side_effect=change_source):
                with self.assertRaises(OSError):
                    archive.preserve(source)
            self.assertFalse(archive.manifest_path.exists())
            self.assertEqual([], list(archive.blobs_dir.iterdir()))

    def test_postprocessor_stops_before_either_in_place_rewrite(self):
        tools = Path(__file__).resolve().parent
        for engine in ('r2_postproc.py', 'r2_postproc_next.py'):
            spec = importlib.util.spec_from_file_location('test_archive_' + engine.replace('.', '_'), tools / engine)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for rewrite in (False, True):
                with self.subTest(engine=engine, retract_rewrite=rewrite), tempfile.TemporaryDirectory() as td:
                    source = Path(td) / 'upload.gcode'
                    source.write_bytes(b'G90\nG1 X1 E1\n')
                    archive = jobs.OriginalArchive(td)
                    first = archive.preserve(source)
                    (archive.blobs_dir / first['blob']).unlink()
                    edited = b'G90\nG1 X2 E1\n'
                    source.write_bytes(edited)
                    manifest = archive.manifest_path.read_bytes()
                    with self.assertRaises(FileNotFoundError):
                        module.process(str(source), preserve_original=td, retract_rewrite=rewrite)
                    self.assertEqual(edited, source.read_bytes())
                    self.assertEqual(manifest, archive.manifest_path.read_bytes())

    def test_valid_first_original_and_explicit_overwrite_remain_supported(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / 'upload.gcode'
            source.write_bytes(b'original')
            archive = jobs.OriginalArchive(td)
            first = archive.preserve(source)
            source.write_bytes(b'changed')
            self.assertEqual(first['sha256'], archive.preserve(source)['sha256'])
            second = archive.preserve(source, overwrite_entry=True)
            self.assertNotEqual(first['sha256'], second['sha256'])
            archive.restore('upload.gcode')
            self.assertEqual(b'changed', source.read_bytes())


class ObjectOrderSafety(unittest.TestCase):
    def test_complete_validator_rejects_bad_sequences_and_accepts_valid_ones(self):
        samples = {
            'end-before-start': ('EXCLUDE_OBJECT_END NAME=A\nEXCLUDE_OBJECT_START NAME=A\n', False),
            'nested': ('EXCLUDE_OBJECT_START NAME=A\nEXCLUDE_OBJECT_START NAME=B\nEXCLUDE_OBJECT_END NAME=B\nEXCLUDE_OBJECT_END NAME=A\n', False),
            'extra-end': ('EXCLUDE_OBJECT_END\n', False),
            'wrong-name': ('EXCLUDE_OBJECT_START NAME=A\nEXCLUDE_OBJECT_END NAME=B\n', False),
            'missing-end': ('EXCLUDE_OBJECT_START NAME=A\nG1 X1\n', False),
            'unnamed-end': ('EXCLUDE_OBJECT_START NAME=A\nG1 X1\nEXCLUDE_OBJECT_END\n', True),
            'multiple-sequential': ('EXCLUDE_OBJECT_DEFINE NAME=A\nEXCLUDE_OBJECT_DEFINE NAME=B\nEXCLUDE_OBJECT_START NAME=A\nG1 X1\nEXCLUDE_OBJECT_END NAME=A\nEXCLUDE_OBJECT_START NAME=B\nG1 X2\nEXCLUDE_OBJECT_END NAME=B\n', True),
            'no-object': ('G1 X1\n', True),
        }
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'output.gcode'
            for name, (text, expected) in samples.items():
                with self.subTest(name=name):
                    path.write_text(text)
                    result = jobs.validate_job_output(path, root_dir=td)
                    self.assertEqual(expected, result['ok'], result)


class MenuSyncReadOnly(unittest.TestCase):
    def test_botanical_draft_and_source_sets_are_distinguishable(self):
        cfg=Path(__file__).resolve().parents[1]/'menus'/'lcd_menues.cfg'
        rows={tuple(item['__path']):item for item in menu_json_export.parse_menu_cfg(cfg)}
        prefix=('__main','__gen','__bricks')
        self.assertEqual('Botanicals',rows[prefix+('__botanicals',)]['name'])
        self.assertEqual('Botanicals Sets',rows[prefix+('__originals',)]['name'])
        self.assertEqual("{'gcode_macro GEN_BOTANICALS' in printer}",rows[prefix+('__botanicals',)]['enable'])
        self.assertEqual('CATALOG_ACTION DOMAIN=bricks ACTION=page KIND=botanicals',
                         rows[prefix+('__originals','__open')]['gcode'])
        names=[item.get('name') for path,item in rows.items() if path[:-1]==prefix]
        self.assertEqual(1,names.count('Botanicals'))
        self.assertEqual(1,names.count('Botanicals Sets'))

    def test_clean_and_stale_checks_never_rewrite_export_or_cfg(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            cfg = root / 'lcd_menues.cfg'
            output = root / 'menu_structure.json'
            cfg.write_text('[menu __main]\ntype: list\nname: First\n')
            menu_json_export.export(cfg, output)
            page = root / 'index.html'
            page.write_text('const EMBEDDED_MENU_JSON = ' + json.dumps(json.loads(output.read_text())) + ';\n')
            with mock.patch.object(menu_sync_check, 'LCD_MENU', str(cfg)), \
                 mock.patch.object(menu_sync_check, 'COMMITTED', str(output)), \
                 mock.patch.object(menu_sync_check, 'EMBEDDED_PAGE', str(page)):
                original = output.read_bytes()
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(0, menu_sync_check.main())
                self.assertEqual(original, output.read_bytes())
                page.write_text('const EMBEDDED_MENU_JSON = {};\n')
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(1, menu_sync_check.main())
                page.write_text('const EMBEDDED_MENU_JSON = ' + json.dumps(json.loads(output.read_text())) + ';\n')
                cfg.write_text('[menu __main]\ntype: list\nname: Changed\n')
                changed_cfg = cfg.read_bytes()
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(1, menu_sync_check.main())
                self.assertEqual(original, output.read_bytes())
                self.assertEqual(changed_cfg, cfg.read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
