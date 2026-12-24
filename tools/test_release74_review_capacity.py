#!/usr/bin/env python3
"""Review capacity includes pending evidence and the exact manifest overhead."""
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import build_review_bundle as bundle


class Capacity(unittest.TestCase):
    def fixture(self, root, names):
        for name in names:
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b'unchanged complete evidence\n')
        def git(_root,*args):
            if args==('rev-parse','HEAD'):return b'1'*40+b'\n'
            selected=names if '--others' in args else []
            return ('\0'.join(selected)+'\0').encode()
        return git

    def test_unstaged_evidence_docs_and_fixtures_count_before_freeze(self):
        names=['docs-notes/new/proof.json','docs/new.md','testfixtures/new.json',
               '.github/workflows/new.yml','tools/new.py','analyse/new.txt','backups/new.py']
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp)
            with patch.object(bundle,'git_output',side_effect=self.fixture(root,names)):
                self.assertEqual(bundle.source_paths(root),sorted(names))
                receipt=bundle.check_source_budget(root)
                self.assertEqual(receipt['source_bytes'],sum((root/n).stat().st_size for n in names))
                self.assertEqual(receipt['files'],len(names)+2)

    def test_preflight_matches_every_actual_uncompressed_archive_byte(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);git=self.fixture(root,['docs-notes/new/proof.json','tools/new.py'])
            with patch.object(bundle,'git_output',side_effect=git):
                receipt=bundle.check_source_budget(root)
                archive=root/'review.zip';bundle.build(root,archive)
            with zipfile.ZipFile(archive)as z:
                self.assertEqual(receipt['total_bytes'],sum(i.file_size for i in z.infolist()))
                self.assertEqual(receipt['manifest_bytes'],z.getinfo(bundle.MANIFEST).file_size)
                self.assertEqual(receipt['files'],len(z.infolist()))

    def test_manifest_overflow_is_rejected_before_any_archive_is_written(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);git=self.fixture(root,['docs-notes/new/proof.json'])
            with patch.object(bundle,'git_output',side_effect=git):
                receipt=bundle.check_source_budget(root)
                with patch.object(bundle,'MAX_BYTES',receipt['total_bytes']-1):
                    # Payload alone fits; only accounting for manifest catches it.
                    self.assertLess(receipt['source_bytes']+len(bundle.NOTICE),bundle.MAX_BYTES)
                    with self.assertRaisesRegex(ValueError,'including manifest'):
                        bundle.build(root,root/'too-large.zip')
                self.assertFalse((root/'too-large.zip').exists())
                self.assertFalse(list(root.glob('.review-build-*')))

    def test_exact_cap_is_accepted_not_rounded_or_expanded(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);git=self.fixture(root,['tools/new.py'])
            with patch.object(bundle,'git_output',side_effect=git):
                receipt=bundle.check_source_budget(root)
                with patch.object(bundle,'MAX_BYTES',receipt['total_bytes']):
                    bundle.build(root,root/'at-cap.zip');bundle.validate(root/'at-cap.zip')
        self.assertEqual(bundle.MAX_BYTES,128*1024*1024)

    def test_unstaged_artifacts_caches_and_secrets_do_not_enter_review(self):
        names=['docs-notes/new/proof.json','releases/local.txt','.cache/source.dat','.env',
               'klipper-e3-r2d2-UPDATE-new.zip']
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp)
            with patch.object(bundle,'git_output',side_effect=self.fixture(root,names)):
                self.assertEqual(bundle.source_paths(root),['docs-notes/new/proof.json'])

    def test_unknown_untracked_source_roots_fail_visibly(self):
        for path in ('source/new_tool.py', 'new_feature.py', 'other/note.md'):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                with patch.object(bundle,'git_output',side_effect=self.fixture(root,[path])):
                    with self.assertRaisesRegex(ValueError,'Untracked paths outside review scope'):
                        bundle.source_paths(root)
        # Existing eligible docs-notes remain included, not reported missing.
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(bundle,'git_output',side_effect=self.fixture(root,['docs-notes/issue.md'])):
                self.assertEqual(['docs-notes/issue.md'],bundle.source_paths(root))

    def test_original_file_count_and_symlink_guards_stay_active(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);git=self.fixture(root,['tools/new.py'])
            with patch.object(bundle,'git_output',side_effect=git):
                with patch.object(bundle,'MAX_FILES',2):
                    with self.assertRaisesRegex(ValueError,'too many'):bundle.check_source_budget(root)
                (root/'tools/new.py').unlink();(root/'tools/new.py').symlink_to('/etc/passwd')
                with self.assertRaisesRegex(ValueError,'not a regular file'):bundle.check_source_budget(root)


class CompactManifest(unittest.TestCase):
    def test_canonical_encoding_preserves_schema_unicode_and_every_hash(self):
        doc={'format':'r2-review-source/1','files':{'source/ß.cfg':{'bytes':3,'sha256':'f'*64}},'status':'review only; incomplete; do not install','base_commit':'1'*40}
        encoded=bundle.manifest_bytes(doc)
        self.assertEqual(doc,json.loads(encoded))
        self.assertEqual(encoded,bundle.manifest_bytes(dict(reversed(list(doc.items())))))
        self.assertEqual(b'\n',encoded[-1:]);self.assertNotIn(b'\n  ',encoded)
        self.assertLess(len(encoded),len((json.dumps(doc,sort_keys=True,indent=2)+'\n').encode()))

    def test_old_indented_manifest_remains_readable_without_changing_payload(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);fixture=Capacity().fixture(root,['tools/new.py'])
            with patch.object(bundle,'git_output',side_effect=fixture):bundle.build(root,root/'new.zip')
            with zipfile.ZipFile(root/'new.zip')as src,zipfile.ZipFile(root/'old.zip','w')as dst:
                for info in src.infolist():
                    raw=src.read(info)
                    if info.filename==bundle.MANIFEST:raw=(json.dumps(json.loads(raw),sort_keys=True,indent=2)+'\n').encode()
                    dst.writestr(info,raw)
            self.assertEqual(bundle.validate(root/'new.zip'),bundle.validate(root/'old.zip'))

    def test_only_whitespace_saves_capacity_no_file_or_safety_field_is_dropped(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);fixture=Capacity().fixture(root,['tools/new.py','docs-notes/proof.json','testfixtures/quelle.txt'])
            with patch.object(bundle,'git_output',side_effect=fixture):
                receipt=bundle.check_source_budget(root);doc=bundle.build(root,root/'review.zip')
            expected={'source/tools/new.py','source/docs-notes/proof.json','source/testfixtures/quelle.txt',bundle.NOTICE_NAME}
            self.assertEqual(expected,set(doc['files']))
            old=(json.dumps(doc,sort_keys=True,indent=2)+'\n').encode()
            with zipfile.ZipFile(root/'review.zip')as z:
                raw=z.read(bundle.MANIFEST)
                self.assertEqual(doc,json.loads(old));self.assertEqual(doc,json.loads(raw))
                self.assertEqual(receipt['manifest_bytes'],len(raw))
                self.assertEqual(receipt['total_bytes'],sum(i.file_size for i in z.infolist()))
                for name,metadata in doc['files'].items():
                    self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(),metadata['sha256'])
                    self.assertEqual(len(z.read(name)),metadata['bytes'])
            self.assertEqual(bundle.MAX_BYTES,128*1024*1024);self.assertEqual(bundle.MAX_FILES,10000)

    def test_compact_manifest_still_rejects_one_byte_over_its_exact_cap(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);fixture=Capacity().fixture(root,['tools/new.py'])
            with patch.object(bundle,'git_output',side_effect=fixture):
                total=bundle.check_source_budget(root)['total_bytes']
                with patch.object(bundle,'MAX_BYTES',total-1):
                    with self.assertRaisesRegex(ValueError,'including manifest'):bundle.build(root,root/'over.zip')
                with patch.object(bundle,'MAX_BYTES',total):bundle.build(root,root/'exact.zip');bundle.validate(root/'exact.zip')
            self.assertFalse((root/'over.zip').exists())


class LosslessEvidence(unittest.TestCase):
    def test_all_compressed_evidence_has_exact_original_bytes(self):
        root=bundle.ROOT
        doc=json.loads((root/'docs-notes/verification-26.73/lossless-evidence-compression.json').read_text())
        old_sums={line.split('  ',1)[1]:line.split('  ',1)[0]for line in
                  (root/'docs-notes/verification-26.73/original-72-SHA256SUMS.txt').read_text().splitlines()}
        self.assertEqual(len(doc['records']),4)
        for row in doc['records']:
            data=(root/row['compressed_path']).read_bytes();raw=gzip.decompress(data)
            self.assertEqual(len(data),row['compressed_bytes'])
            self.assertEqual(hashlib.sha256(data).hexdigest(),row['compressed_sha256'])
            self.assertEqual(len(raw),row['original_bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),row['original_sha256'])
            self.assertEqual(old_sums[Path(row['original_path']).name],row['original_sha256'])
            json.loads(raw)


if __name__=='__main__':unittest.main(verbosity=2)
