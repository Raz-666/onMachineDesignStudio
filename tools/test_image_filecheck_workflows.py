#!/usr/bin/env python3
"""Queued image identity and guarded bulk file rewrites; no printer required."""
import ast
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_postproc as pp
from r2_job_service import OriginalArchive
from test_file_fix_paths import idle_status

ROOT = Path(__file__).resolve().parents[1]


def watcher_handler(nonce):
    tree = ast.parse((ROOT / 'tools/r2_postproc.py').read_text())
    watch = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'watch')
    node = next(n for n in watch.body if isinstance(n, ast.While))
    for item in node.body:
        if (isinstance(item, ast.Try) and item.body and isinstance(item.body[0], ast.Assign)
                and isinstance(item.body[0].value, ast.Call)
                and any(isinstance(x, ast.Constant) and x.value == nonce
                        for x in ast.walk(item.body[0].value))):
            return compile(ast.fix_missing_locations(ast.Module(body=[item], type_ignores=[])),
                           '<watch handler>', 'exec')
    raise AssertionError(nonce)


class ImageJobs(unittest.TestCase):
    def enqueue(self, root, family):
        cases = {
            'litho': ('litho_nonce', 'last_litho_nonce', {'litho_file': 'photo.png'}),
            'stencil': ('stencil_nonce', 'last_stencil_nonce', {'stencil_file': 'photo.png'}),
            'colorpic': ('colorpic_nonce', 'last_colorpic_nonce', {'litho_file': 'photo.png'}),
            'stringart': ('stringart_nonce', 'last_stringart_nonce', {'stringart_src': 'photo.png', 'stringart_pattern': 'PHOTO'}),
        }
        nonce, last, values = cases[family]
        values.update({nonce: 1, 'gen_out': 0})
        jobs, notices = [], []
        env = dict(pp.__dict__)
        env.update(directory=str(root), rv=values, _bed_limits=lambda *a: (0, 0, 220, 220),
                   _gen_nozzle=lambda *a: .4, _gensub=lambda *a: str(root/'output'),
                   _moonraker_gcode=lambda text, **kw: notices.append(text) or True,
                   _spawn_job=lambda name, key, fn, **kw: jobs.append((name, key, fn)) or True)
        env[last] = None
        exec(watcher_handler(nonce), env)
        self.assertEqual(1, len(jobs), (family, notices))
        return jobs[0], notices

    def test_queued_replacement_is_rejected_before_generating_all_families(self):
        for family in ('litho', 'stencil', 'colorpic', 'stringart'):
            with self.subTest(family=family), tempfile.TemporaryDirectory() as d:
                root = Path(d); image = root/'photo.png'; image.write_bytes(b'original')
                (_, _, job), notices = self.enqueue(root, family)
                image.unlink(); image.write_bytes(b'replacement')
                with self.assertRaisesRegex(ValueError, 'changed since request'):
                    job()
                self.assertFalse((root/'output').exists())
                self.assertFalse(any('ready' in text.lower() for text in notices))
                self.assertEqual(b'replacement', image.read_bytes())

    def test_image_read_guards_replacement_during_open_and_allows_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            image = Path(d)/'photo.png'; image.write_bytes(b'first')
            revision = pp._image_revision(image)
            self.assertEqual(b'first', pp._read_image_bytes(image, revision))
            old_revision = pp._image_revision
            def replaced(path):
                image.unlink(); image.write_bytes(b'second')
                return old_revision(path)
            with patch.object(pp, '_image_revision', side_effect=replaced):
                with self.assertRaisesRegex(ValueError, 'changed during request'):
                    pp._read_image_bytes(image, revision)

    def test_stringart_spiral_ignores_old_photo_revision_and_uses_configured_bed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'gcodes';root.mkdir();(root/'unused.png').write_bytes(b'old')
            calls=[];jobs=[];notices=[]
            env=dict(pp.__dict__)
            env.update(directory=str(root),rv={'stringart_nonce':1,'stringart_pattern':0,
                'stringart_src':'unused.png','stringart_src_rev':'old-photo-revision'},
                last_stringart_nonce=None,
                _bed_limits=lambda path:calls.append(path) or (10,20,140,150),
                _spawn_job=lambda name,key,fn,**kw:jobs.append((name,key,fn)) or True,
                _moonraker_gcode=lambda text,**kw:notices.append(text) or True)
            exec(watcher_handler('stringart_nonce'),env)
            self.assertEqual(1,len(jobs),notices)
            self.assertEqual(str(Path(d)/'config'/'printer.cfg'),calls[0])
            self.assertFalse(any('error' in m.lower() for m in notices))

    def test_stringart_duplicate_key_includes_selected_image(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root/'photo.png').write_bytes(b'first')
            (_, key1, _), _ = self.enqueue(root, 'stringart')
            (root/'photo.png').unlink(); (root/'photo.png').write_bytes(b'second')
            (_, key2, _), _ = self.enqueue(root, 'stringart')
            self.assertNotEqual(key1, key2)


class FileCheck(unittest.TestCase):
    def run_batch(self, root, rows, *, refix=False, status=None, moving=False, send=None):
        messages, rewrites = [], []
        def emit(text):
            messages.append(text)
            return True if send is None else send(text)
        def rewrite(path):
            path = Path(path); rewrites.append(path.name)
            path.write_bytes(path.read_bytes() + b' changed')
            return 3 if refix else {'skipped': False}
        with patch.object(pp, '_moonraker_status', return_value=idle_status() if status is None else status), \
             patch.object(pp, '_printer_moving', return_value=moving), \
             patch.object(pp, '_moonraker_gcode', side_effect=emit), \
             patch.object(pp, 'rederive_apply_types' if refix else 'process', side_effect=rewrite):
            result = pp._file_check_rewrite_batch(root, rows, refix)
        return result, messages, rewrites

    def test_both_modes_archive_original_then_restore_without_overwrite(self):
        for refix in (False, True):
            with self.subTest(refix=refix), tempfile.TemporaryDirectory() as d:
                root = Path(d); (root/'part.gcode').write_bytes(b'G1 X1\n')
                result, msgs, writes = self.run_batch(root, [{'name':'part.gcode'}], refix=refix)
                self.assertEqual(['part.gcode'], writes); self.assertEqual(1, result['processed'])
                self.assertEqual(3 if refix else 0, result['markers'])
                self.assertEqual(2, len(msgs)); self.assertIn('VALUE=0', msgs[-1])
                OriginalArchive(root).restore('part.gcode','restored.gcode',no_replace=True)
                self.assertEqual(b'G1 X1\n', (root/'restored.gcode').read_bytes())
                self.assertFalse((root/'part.gcode.r2bak').exists())

    def test_real_retag_and_refix_preserve_both_original_revisions(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); source = root/'piece.gcode'
            original = ('; generated by slicer\nG90\nM83\n;LAYER_CHANGE\n;Z:0.2\n'
                        'G1 Z0.2 F1200\n;TYPE:Wall outer\nG1 X1 Y1 E.1 F1200\n'
                        'G1 X5 Y1 E.2\n;LAYER_CHANGE\n;Z:0.4\nG1 Z0.4\nG1 X1 Y1 E.1\n')
            source.write_text(original)
            with patch.object(pp, '_moonraker_status', return_value=idle_status()), \
                 patch.object(pp, '_printer_moving', return_value=False), \
                 patch.object(pp, '_moonraker_gcode', return_value=True):
                result = pp._file_check_rewrite_batch(root, [{'name':'piece.gcode'}])
                self.assertEqual(1, result['processed'])
                self.assertIn('APPLY_TYPE TYPE=WALL-OUTER', source.read_text())
                stale = source.read_text().replace('APPLY_TYPE TYPE=WALL-OUTER', 'APPLY_TYPE TYPE=CUSTOM')
                source.write_text(stale)
                result = pp._file_check_rewrite_batch(root, [{'name':'piece.gcode'}], refix=True)
                self.assertGreater(result['markers'], 0)
                self.assertIn('APPLY_TYPE TYPE=WALL-OUTER', source.read_text())
            archive = OriginalArchive(root); entry = archive.list_entries()['piece.gcode']
            self.assertEqual(1, len(entry['revisions']))
            archive.restore('piece.gcode', 'first.gcode', no_replace=True)
            archive.restore('piece.gcode', 'second.gcode', sha256=entry['revisions'][0]['sha256'], no_replace=True)
            self.assertEqual(original, (root/'first.gcode').read_text())
            self.assertEqual(stale, (root/'second.gcode').read_text())

    def test_blocked_status_and_uncertain_hold_never_rewrite(self):
        for status, moving, send in (({}, False, None), (None, True, None),
                                     (None, False, lambda msg: False)):
            with self.subTest(status=status, moving=moving), tempfile.TemporaryDirectory() as d:
                root = Path(d); (root/'a.gcode').write_bytes(b'G1 X1\n')
                with self.assertRaises(RuntimeError):
                    self.run_batch(root, [{'name':'a.gcode'}], status=status, moving=moving, send=send)
                self.assertEqual(b'G1 X1\n', (root/'a.gcode').read_bytes())
                self.assertFalse((root/'.r2_originals').exists())

    def test_calibration_and_symlink_skipped_and_archive_failure_stops(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root/'cal.gcode').write_bytes(b'; R2 FLOW SD schema=1\nG1 X1\n')
            (root/'a.gcode').write_bytes(b'G1 X1\n'); (root/'link.gcode').symlink_to('a.gcode')
            result, _, writes = self.run_batch(root, [{'name':'cal.gcode'}, {'name':'link.gcode'}, {'name':'a.gcode'}])
            self.assertEqual(2, result['skipped']); self.assertEqual(['a.gcode'], writes)
            archive = OriginalArchive(root); entry = archive.list_entries()['a.gcode']
            (archive.blobs_dir/entry['blob']).unlink(); before = (root/'a.gcode').read_bytes()
            with self.assertRaises(FileNotFoundError): self.run_batch(root, [{'name':'a.gcode'}])
            self.assertEqual(before, (root/'a.gcode').read_bytes())

    def test_source_replaced_after_archive_never_rewritten(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); source = root/'a.gcode'; source.write_bytes(b'G1 X1\n')
            preserve = OriginalArchive.preserve
            def replace_after_archive(archive, path, **kwargs):
                result = preserve(archive, path, **kwargs)
                source.unlink(); source.write_bytes(b'G1 X2\n')
                return result
            with patch.object(OriginalArchive, 'preserve', replace_after_archive):
                with self.assertRaisesRegex(OSError, 'changed while preserving'):
                    self.run_batch(root, [{'name':'a.gcode'}])
            self.assertEqual(b'G1 X2\n', source.read_bytes())
            OriginalArchive(root).restore('a.gcode', 'restore.gcode', no_replace=True)
            self.assertEqual(b'G1 X1\n', (root/'restore.gcode').read_bytes())

    def test_batch_limit_and_partial_failure_do_not_claim_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rows = [{'name': '%02d.gcode' % i} for i in range(22)]
            for row in rows: (root/row['name']).write_bytes(b'G1 X1\n')
            result, _, writes = self.run_batch(root, rows)
            self.assertEqual(20, result['processed']); self.assertEqual(2, result['remaining'])
            self.assertEqual(20, len(writes)); self.assertEqual(b'G1 X1\n', (root/'20.gcode').read_bytes())

    def test_refixtype_does_not_enter_when_local_generator_active(self):
        code = watcher_handler('file_check_nonce')
        called, notices = [], []
        env = dict(pp.__dict__)
        env.update(directory='/tmp', rv={'file_check_nonce': 1, 'file_check_retag': 2},
                   last_file_check_nonce=None, file_check_cursor='', file_check_cursor_mode='', _take_aux=lambda: False,
                   _release_aux=lambda: self.fail('must not release another job hold'),
                   file_check_scan=lambda _: ([{'name':'a.gcode','status':'CURRENT','age':0,'size':.1,'tex':False}],
                       {'files':1,'current':1,'old':0,'stale':0,'untouched':0,'plot':0}),
                   _file_check_rewrite_batch=lambda *a: called.append(a),
                   _moonraker_gcode=lambda text, **kw: notices.append(text) or True)
        exec(code, env)
        self.assertEqual([], called)
        self.assertTrue(any('rewrite stopped' in msg for msg in notices))
        self.assertTrue(any('_SOUND_LIB NAME=r2_error' in msg for msg in notices))
        self.assertFalse(any('_SOUND_LIB NAME=r2_done' in msg for msg in notices))

    def test_refixtype_repeated_explicit_batches_advance_and_reset(self):
        code = watcher_handler('file_check_nonce')
        rows = [{'name':'%02d.gcode' % i, 'status':'CURRENT','age':0,'size':.1,'tex':False} for i in range(23)]
        batches = []
        def batch(root, candidates, refix):
            chosen = candidates[:20]; batches.append([r['name'] for r in chosen])
            return {'processed':len(chosen), 'skipped':0, 'markers':0,
                    'remaining':len(candidates)-len(chosen), 'last_name':chosen[-1]['name']}
        env = dict(pp.__dict__)
        env.update(directory='/tmp', rv={'file_check_nonce': 1, 'file_check_retag': 2},
                   last_file_check_nonce=None, file_check_cursor='', file_check_cursor_mode='',
                   _take_aux=lambda: True, _release_aux=lambda: None,
                   file_check_scan=lambda _: (rows, {'files':23,'current':23,'old':0,'stale':0,'untouched':0,'plot':0}),
                   _file_check_rewrite_batch=batch, _moonraker_gcode=lambda *a, **kw: True)
        for nonce in (1, 2, 3):
            env['rv']['file_check_nonce'] = nonce; exec(code, env)
        self.assertEqual([r['name'] for r in rows[:20]], batches[0])
        self.assertEqual([r['name'] for r in rows[20:]], batches[1])
        self.assertEqual(batches[0], batches[2])

    def test_refixtype_request_branch_is_reachable(self):
        code = watcher_handler('file_check_nonce')
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root/'a.gcode').write_bytes(b'G1 X1\n')
            called, messages = [], []
            env = dict(pp.__dict__)
            env.update(directory=str(root), rv={'file_check_nonce': 1, 'file_check_retag': 2},
                       last_file_check_nonce=None, file_check_cursor='', file_check_cursor_mode='', _take_aux=lambda: True, _release_aux=lambda: None,
                       file_check_scan=lambda _: ([{'name':'a.gcode','status':'CURRENT','age':0,'size':.1,'tex':False}],
                           {'files':1,'current':1,'old':0,'stale':0,'untouched':0,'plot':0}),
                       _file_check_rewrite_batch=lambda root, rows, refix: called.append((rows, refix)) or
                           {'processed':1,'skipped':0,'markers':2,'remaining':0,'last_name':'a.gcode'},
                       _moonraker_gcode=lambda text, **kw: messages.append(text) or True)
            exec(code, env)
            self.assertEqual(1, len(called)); self.assertTrue(called[0][1])
            self.assertTrue(any('RE-FIX: 1 processed' in x for x in messages))


if __name__ == '__main__': unittest.main(verbosity=2)
