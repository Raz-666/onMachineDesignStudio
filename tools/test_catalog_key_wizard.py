"""Interactive credential lifecycle; no real network or secrets."""
import contextlib, io, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import r2_catalog_cli as cli
from r2_catalog import CatalogError

class Wizard(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'settings.json'
        self.env=patch.dict(os.environ,{'R2_CATALOG_CONFIG':str(self.path),'REBRICKABLE_API_KEY':''})
        self.env.start();self.addCleanup(self.env.stop)
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(cli.os,'geteuid',return_value=1000))
        self.stack.enter_context(patch.object(cli.sys.stdin,'isatty',return_value=True))
        self.out=io.StringIO();self.stack.enter_context(contextlib.redirect_stdout(self.out))
        self.stack.enter_context(patch.object(cli.sys.stdout,'isatty',return_value=True))
    def saved(self):return json.loads(self.path.read_text())['rebrickable_key']
    def test_keep_and_check_never_prompt_for_secret(self):
        self.path.write_text('{"rebrickable_key":"OLDSECRET"}')
        with patch('builtins.input',return_value=''),patch.object(cli.getpass,'getpass',side_effect=AssertionError):cli.configure()
        self.assertEqual(self.saved(),'OLDSECRET');self.assertNotIn('OLDSECRET',self.out.getvalue())
        with patch('builtins.input',side_effect=AssertionError):cli.configure(check=True)
    def test_change_and_empty_preserves_original(self):
        self.path.write_text('{"rebrickable_key":"OLDSECRET","other":1}')
        with patch('builtins.input',side_effect=['a','n']),patch.object(cli.getpass,'getpass',return_value='NEWSECRET'):
            cli.configure()
        self.assertEqual(self.saved(),'NEWSECRET');self.assertEqual(self.path.stat().st_mode & 0o777,0o600)
        with patch('builtins.input',return_value='a'),patch.object(cli.getpass,'getpass',return_value=''):
            cli.configure()
        self.assertEqual(self.saved(),'NEWSECRET');self.assertNotIn('NEWSECRET',self.out.getvalue())
    def test_offline_rejected_and_success_are_distinct(self):
        self.path.write_text('{"rebrickable_key":"SECRET"}')
        with patch.object(cli.HTTP,'json',side_effect=CatalogError('Catalogue HTTP 403 - old cache retained')):
            self.assertFalse(cli.test_key())
        with patch.object(cli.HTTP,'json',side_effect=CatalogError('Catalogue network failed - old cache retained')):
            self.assertFalse(cli.test_key())
        with patch.object(cli.HTTP,'json',return_value={'results':[]}) as request:
            self.assertTrue(cli.test_key());self.assertTrue(request.call_args.kwargs['force'])
        text=self.out.getvalue();self.assertIn('abgelehnt',text);self.assertIn('nicht bewertet',text);self.assertIn('akzeptiert',text);self.assertNotIn('SECRET',text)
    def test_environment_precedence_explained(self):
        with patch.dict(os.environ,{'REBRICKABLE_API_KEY':'ENVSECRET'}),patch('builtins.input',return_value=''):
            cli.configure()
        self.assertIn('Vorrang',self.out.getvalue());self.assertNotIn('ENVSECRET',self.out.getvalue());self.assertFalse(self.path.exists())
