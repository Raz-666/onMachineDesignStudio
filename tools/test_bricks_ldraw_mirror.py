"""Bricks LDraw geometry falls back to the GitHub mirror when library.ldraw.org is unreachable.

Uses a real .tar.gz with the same layout as gkjohnson/ldraw-parts-library
(complete/ldraw/parts, p, LDConfig.ldr) served from a local file:// URL.
"""
import io
import os
import tarfile
import tempfile
import unittest
from pathlib import Path

import r2_catalog
from r2_catalog import CatalogError, CatalogSourceMissing, HTTP
from lego_rebrickable_ldraw_catalog import LDraw

PART = b"0 Test brick\n0 Author: Mirror Test\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat\n"
PRIM = b"0 Stud\n3 16 0 0 0 1 0 0 0 1 0 0\n"
CONFIG = b"0 !COLOUR Red CODE 4 VALUE #C91A09 EDGE #333333\n"


def make_archive(path):
    members = {
        "ldraw-parts-library-master/complete/ldraw/parts/3001.dat": PART,
        "ldraw-parts-library-master/complete/ldraw/p/stud.dat": PRIM,
        "ldraw-parts-library-master/complete/ldraw/LDConfig.ldr": CONFIG,
        "ldraw-parts-library-master/README.md": b"not used",
    }
    with tarfile.open(path, "w:gz") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


class Unreachable(HTTP):
    """library.ldraw.org fails at network level; mirror and root are real."""

    def get(self, url, force=False, missing=False):
        if "library.ldraw.org" in url:
            raise CatalogError("Catalogue network failed - old cache retained")
        return super().get(url, force, missing)


class Missing404(HTTP):
    def get(self, url, force=False, missing=False):
        if "library.ldraw.org" in url:
            return None
        return super().get(url, force, missing)


class MirrorBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.archive = Path(self.tmp.name) / "spiegel.tar.gz"
        make_archive(self.archive)
        self.saved_url = HTTP.MIRROR_URL
        HTTP.MIRROR_URL = self.archive.as_uri()
        self.root = Path(self.tmp.name) / "cache"

    def tearDown(self):
        HTTP.MIRROR_URL = self.saved_url
        self.tmp.cleanup()


class LDrawMirrorTests(MirrorBase):
    def test_part_loaded_from_mirror_when_official_unreachable(self):
        http = Unreachable(root=self.root, config={})
        path, text = LDraw(http).load("3001.dat")
        self.assertEqual(path, "parts/3001.dat")
        self.assertIn("Test brick", text)

    def test_mirror_source_is_recorded_with_archive_hash(self):
        http = Unreachable(root=self.root, config={})
        ldraw = LDraw(http)
        ldraw.load("3001.dat")
        src = ldraw.sources["parts/3001.dat"]
        self.assertEqual(src["library"], "github-mirror")
        self.assertEqual(len(src["archive"]["archive_sha256"]), 64)
        self.assertTrue(any("Mirror Test" in n for n in src["notices"]))

    def test_primitive_from_mirror(self):
        http = Unreachable(root=self.root, config={})
        path, _ = LDraw(http).load("stud.dat", primitive=True)
        self.assertEqual(path, "p/stud.dat")

    def test_palette_from_mirror_when_official_unreachable(self):
        http = Unreachable(root=self.root, config={})
        self.assertIn(b"CODE 4", http.mirror_read("LDConfig.ldr"))

    def test_absent_part_on_404_is_source_missing_not_network(self):
        http = Missing404(root=self.root, config={})
        with self.assertRaises(CatalogSourceMissing):
            LDraw(http).load("99999.dat")

    def test_unreachable_and_absent_is_network_error_not_missing(self):
        http = Unreachable(root=self.root, config={})
        with self.assertRaises(CatalogError) as ctx:
            LDraw(http).load("99999.dat")
        self.assertNotIsInstance(ctx.exception, CatalogSourceMissing)

    def test_mirror_is_downloaded_once(self):
        http = Unreachable(root=self.root, config={})
        LDraw(http).load("3001.dat")
        zpath = http._mirror_zip()
        mtime = zpath.stat().st_mtime_ns
        os.utime(self.archive, (0, 0))  # archive changes must not trigger a second download
        LDraw(Unreachable(root=self.root, config={})).load("stud.dat", primitive=True)
        self.assertEqual(zpath.stat().st_mtime_ns, mtime)

    def test_mirror_refuses_other_paths(self):
        http = Unreachable(root=self.root, config={})
        self.assertIsNone(http.mirror_read("../../etc/passwd"))
        self.assertIsNone(http.mirror_read("README.md"))

    def test_broken_mirror_is_reported_as_unreachable(self):
        HTTP.MIRROR_URL = (Path(self.tmp.name) / "missing.tar.gz").as_uri()
        http = Unreachable(root=self.root, config={})
        with self.assertRaises(CatalogError) as ctx:
            LDraw(http).load("3001.dat")
        self.assertNotIsInstance(ctx.exception, CatalogSourceMissing)


if __name__ == "__main__":
    unittest.main()
