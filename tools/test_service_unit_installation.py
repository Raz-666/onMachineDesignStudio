"""Offline installer rendering; does not install or start systemd."""
from pathlib import Path
import unittest
import r2_service_unit as unit

ROOT = Path(__file__).resolve().parents[1]

class ServiceUnitInstallation(unittest.TestCase):
    def test_active_package_and_gcode_directory_replace_reference_pi_paths(self):
        template = (ROOT / 'tools/r2-postproc.service').read_text()
        result = unit.render(template, 'maker', '/srv/printer config/r2', '/mnt/files gcodes')
        self.assertIn('User=maker\n', result)
        self.assertIn('ExecStart=/usr/bin/python3 "/srv/printer config/r2/tools/r2_postproc.py" --watch "/mnt/files gcodes"', result)
        self.assertNotIn('ExecStart=/usr/bin/python3 /home/pi/', result)

    def test_systemd_special_characters_and_invalid_input(self):
        template = 'User=pi\nExecStart=old\n'
        result = unit.render(template, 'pi', '/tmp/a%$b', '/tmp/gcodes')
        self.assertIn('/tmp/a%%$$b/tools/r2_postproc.py', result)
        for user, package in [('bad\nUser=root', '/tmp/x'), ('pi', 'relative'), ('pi', '/tmp/x\nOops')]:
            with self.subTest(user=user, package=package), self.assertRaises(ValueError):
                unit.render(template, user, package, '/tmp/gcodes')
        with self.assertRaises(ValueError): unit.render('User=pi\n', 'pi', '/tmp/x', '/tmp/gcodes')

if __name__ == '__main__': unittest.main()

class CatalogServiceAccount(unittest.TestCase):
    def test_both_setup_entrypoints_use_the_loaded_service_account(self):
        import os, subprocess, tempfile
        # Execute only the catalogue setup block with inert command stubs.
        # No installer, systemd, sudo, network, credentials or printer is touched.
        for script in ('setup.sh','update.sh'):
            text=(ROOT/script).read_text()
            block=text.split('# Catalogue credentials must belong',1)[1].split('\n# Install the practical Bricks',1)[0] if script=='update.sh' else text.split('# Catalogue credentials must belong',1)[1].split('\n# Prepare the Bricks',1)[0]
            for user,load,expected in [('maker','loaded','maker'),('','loaded','root'),('','not-found','operator')]:
                with self.subTest(script=script,user=user,load=load), tempfile.TemporaryDirectory() as tmp:
                    base=Path(tmp);(base/'tools').mkdir();(base/'tools/r2_catalog_cli.py').touch()
                    bindir=base/'bin';bindir.mkdir()
                    def stub(name,body):
                        f=bindir/name;f.write_text('#!/bin/sh\n'+body+'\n');f.chmod(0o755)
                    stub('systemctl','case "$*" in *"-p User"*) printf "%s\\n" "$TEST_USER";; *"-p LoadState"*) printf "%s\\n" "$TEST_LOAD";; esac')
                    stub('id','[ "$1" = -un ] && echo admin')
                    stub('sudo','printf "%s\\n" "$*" > "$CALLS"')
                    stub('python3','printf "%s\\n" "$*" > "$CALLS"')
                    env=dict(os.environ,PATH=str(bindir)+':'+os.environ['PATH'],DIR=str(base),SUDO_USER='operator',CHECK_ONLY='1',TEST_USER=user,TEST_LOAD=load,CALLS=str(base/'calls'))
                    result=subprocess.run(['bash','-c','# Catalogue credentials must belong'+block],env=env,text=True,capture_output=True)
                    self.assertEqual(0,result.returncode,result.stderr)
                    self.assertIn('Benutzer: '+expected,result.stdout)
                    self.assertIn('-u '+expected, (base/'calls').read_text())
                    self.assertIn('setup --check',(base/'calls').read_text())
