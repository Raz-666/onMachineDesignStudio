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
