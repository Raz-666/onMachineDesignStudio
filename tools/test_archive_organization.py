"""Offline checks for the relocated historical archives; never install them."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'releases/archiv/verschiebungen.json'


def removed_paths():
    # Archives deliberately removed from the working tree are documented in
    # docs-notes/RELEASE-ZIP-AUSMISTEN-2026-12-26.md (path, bytes, SHA-256).
    doc = (ROOT / 'docs-notes/RELEASE-ZIP-AUSMISTEN-2026-12-26.md').read_text(encoding='utf-8')
    zips = {line.split('`')[1] for line in doc.splitlines() if line.startswith('- `')}
    return zips | {z + '.sha256' for z in zips}


class ArchiveOrganization(unittest.TestCase):
    def test_moves_preserve_blob_ids_and_have_unique_destinations(self):
        document = json.loads(MANIFEST.read_text(encoding='utf-8'))
        files = document['files']
        self.assertEqual(211, len(files))
        self.assertEqual(len(files), len({x['old'] for x in files}))
        self.assertEqual(len(files), len({x['new'] for x in files}))
        lines = subprocess.check_output(['git', 'ls-files', '-s', '-z'], cwd=ROOT).decode().split('\0')
        indexed = {}
        for line in lines:
            if line:
                metadata, path = line.split('\t', 1)
                indexed[path] = metadata.split()[1]
        removed = removed_paths()
        for row in files:
            with self.subTest(path=row['new']):
                self.assertTrue(row['new'].startswith('releases/archiv/'))
                self.assertNotIn(row['old'], indexed)
                if row['new'] in removed:
                    self.assertNotIn(row['new'], indexed)
                    continue
                self.assertEqual(row['git_blob'], indexed.get(row['new']))
                self.assertTrue((ROOT / row['new']).is_file())

    def test_no_tracked_archives_in_repository_root(self):
        paths = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
        self.assertFalse([p for p in paths if p and '/' not in p and p.lower().endswith(('.zip', '.zip.sha256'))])

    def test_existing_sidecars_stay_with_their_archives(self):
        files = json.loads(MANIFEST.read_text(encoding='utf-8'))['files']
        removed = removed_paths()
        sidecars = [ROOT / x['new'] for x in files if x['new'].endswith('.zip.sha256') and x['new'] not in removed]
        self.assertGreater(len(sidecars), 0)
        for sidecar in sidecars:
            with self.subTest(path=str(sidecar)):
                zip_path = sidecar.with_suffix('')
                self.assertTrue(zip_path.is_file())
                self.assertIn(zip_path.name, sidecar.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
