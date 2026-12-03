#!/usr/bin/env python3
"""R76's healthy-host unit fixture must not depend on real runner load/swap."""
import io
from pathlib import Path
import unittest
from unittest.mock import patch
import r2_postproc as pp


class HostFixture(unittest.TestCase):
    def test_existing_host_check_fixture_passes_even_on_an_overloaded_runner(self):
        source=Path(__file__).with_name('macro_render_test.py').read_text()
        block=source.split('# ============================= R76 TESTS (.60) =============================',1)[1].split('# ============================= R77 TESTS (.61) =============================',1)[0]
        original_open=open
        def overloaded(path,*args,**kwargs):
            if path=='/proc/loadavg':return io.StringIO('99.90 99.80 99.70 1/100 1234\n')
            return original_open(path,*args,**kwargs)
        scope=dict(_mod73=pp,tests=[]);original_gcode=pp._moonraker_gcode
        with patch('builtins.open',side_effect=overloaded):
            exec(compile(block,'macro_render_test.py:R76','exec'),scope)
            self.assertTrue(open('/proc/loadavg').read().startswith('99.90'))
        self.assertIs(pp._moonraker_gcode,original_gcode)
        self.assertEqual(len(scope['tests']),8)
        for name,passed,detail in scope['tests']:
            self.assertTrue(passed,(name,detail))

    def test_real_overload_and_swap_are_still_not_reported_as_healthy(self):
        self.assertFalse(pp._host_verdict(0,99.9,4,0)[0])
        self.assertIn('OVERLOADED',pp._host_verdict(0,99.9,4,0)[1])
        self.assertFalse(pp._host_verdict(0,.8,4,120)[0])
        self.assertTrue(pp._host_verdict(0,.8,4,0)[0])


if __name__=='__main__':unittest.main()
