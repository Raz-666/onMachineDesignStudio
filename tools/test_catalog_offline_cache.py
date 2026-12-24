"""Expired cached sources remain usable during transport outages, not 404s."""
import hashlib
import os
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch
from r2_catalog import CatalogError, HTTP

URL='https://library.ldraw.org/library/official/parts/3001.dat'

class OfflineCache(unittest.TestCase):
    def fixture(self,root):
        http=HTTP(root,config={},stale_on_error=True);http.root.mkdir()
        path=http.root/(hashlib.sha256(URL.encode()).hexdigest()+'.bin')
        path.write_bytes(b'original known bytes');os.utime(path,(time.time()-90000,)*2)
        return http,path
    def test_expired_source_used_only_for_temporary_failures(self):
        with tempfile.TemporaryDirectory() as root:
            http,path=self.fixture(root)
            for exc in [urllib.error.URLError('offline'),urllib.error.HTTPError(URL,503,'down',{},None)]:
                with patch('urllib.request.build_opener') as build:
                    build.return_value.open.side_effect=exc
                    self.assertEqual(b'original known bytes',http.get(URL));self.assertIn(URL,http.stale_urls)
            with patch('urllib.request.build_opener') as build:
                build.return_value.open.side_effect=urllib.error.HTTPError(URL,404,'missing',{},None)
                self.assertIsNone(http.get(URL,missing=True))
            with patch('urllib.request.build_opener') as build:
                build.return_value.open.side_effect=urllib.error.HTTPError(URL,403,'denied',{},None)
                with self.assertRaises(CatalogError):http.get(URL)
    def test_force_does_not_fall_back_and_unsafe_cache_is_not_used(self):
        with tempfile.TemporaryDirectory() as root:
            http,path=self.fixture(root)
            with patch('urllib.request.build_opener') as build:
                build.return_value.open.side_effect=urllib.error.URLError('offline')
                with self.assertRaises(CatalogError):http.get(URL,force=True)
                path.unlink();path.symlink_to(Path(root)/'elsewhere')
                with self.assertRaises(CatalogError):http.get(URL)

class FrozenOfflineGeometry(unittest.TestCase):
    def test_practical_and_strict_use_expired_cache_and_freeze_actual_bytes(self):
        import json
        import lego_rebrickable_ldraw_catalog as lego
        import r2_frozen_catalog as frozen
        import r2_practical as practical
        with tempfile.TemporaryDirectory() as root,patch.dict(os.environ,{'R2_PRACTICAL_HOME':root}):
            http=HTTP(root,config={},stale_on_error=True);http.root.mkdir()
            meta=lego.BASE+'parts/3001/'
            geometry='https://library.ldraw.org/library/official/parts/3001.dat'
            def cache(url,raw):
                p=http.root/(hashlib.sha256(url.encode()).hexdigest()+'.bin');p.write_bytes(raw);os.utime(p,(time.time()-90000,)*2)
            cache(meta,json.dumps({'external_ids':{'LDraw':['3001']}}).encode())
            cache(geometry,b'0 Author: Fixture\n3 16 0 0 0 20 0 0 0 20 0\n')
            row={'id':'3001','color':'4','quantity':1,'data':{'part_num':'3001'}}
            with patch('urllib.request.build_opener') as build:
                build.return_value.open.side_effect=urllib.error.URLError('offline')
                mesh,info=practical.source_mesh(http,row,lambda:None)
                self.assertEqual(1,len(mesh));self.assertTrue(info['source']['dependencies']['parts/3001.dat']['cached_during_outage'])
                raw=frozen.capture_part(http,row,{'color_mode':'OFF'})
            # A plate job is independent of subsequent cache removal and network.
            for item in http.root.iterdir():item.unlink()
            replay=frozen.Replay(raw);mesh,provenance=lego.part_mesh(replay,row['data'])
            self.assertEqual(1,len(mesh));self.assertIn(geometry,replay.stale_urls)
            self.assertEqual(geometry,provenance['dependencies']['parts/3001.dat']['url'])
