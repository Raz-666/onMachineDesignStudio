"""Timeout and early-data HTTP failures remain retriable per part."""
import hashlib
import os
import tempfile
import time
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch
from r2_catalog import CatalogError, CatalogSourceMissing, HTTP
from r2_retry_policy import is_remote_unavailable, is_transient

class RetryHTTP(unittest.TestCase):
    def test_timeout_codes_are_transient_not_missing(self):
        for code in (408,425,429,500,503):
            with self.subTest(code=code):
                err=CatalogError('Catalogue HTTP %d - old cache retained'%code)
                self.assertTrue(is_transient(err));self.assertTrue(is_remote_unavailable(err))
        for code in (400,401,403,404,409,422):
            with self.subTest(code=code):
                err=CatalogError('Catalogue HTTP %d - old cache retained'%code)
                self.assertFalse(is_transient(err));self.assertFalse(is_remote_unavailable(err))
        self.assertFalse(is_remote_unavailable(CatalogSourceMissing('absent')))

    def test_stale_cache_is_used_only_for_transient_codes(self):
        url='https://library.ldraw.org/library/unofficial/parts/example.dat'
        with tempfile.TemporaryDirectory() as d:
            client=HTTP(root=d,config={},stale_on_error=True);client.last=0
            path=Path(d)/'http'/(hashlib.sha256(url.encode()).hexdigest()+'.bin');path.parent.mkdir();path.write_bytes(b'cached')
            os.utime(path,(time.time()-90000,time.time()-90000))
            for code in (408,425):
                error=urllib.error.HTTPError(url,code,'x',{},None)
                with patch('urllib.request.build_opener') as opener:
                    opener.return_value.open.side_effect=error
                    self.assertEqual(b'cached',client.get(url));self.assertIn(url,client.stale_urls)
                client.last=0
            with patch('urllib.request.build_opener') as opener:
                opener.return_value.open.side_effect=urllib.error.HTTPError(url,404,'x',{},None)
                self.assertIsNone(client.get(url,missing=True))

if __name__=='__main__':unittest.main()
