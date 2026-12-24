#!/usr/bin/env python3
"""Exercise real pinned Klipper loader and the installation without hardware."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_sd_file_guard as guard
import r2_install_sd_guard as installer

repo=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pinned_vsd_guard', repo/'analyse/klipper-referenz/virtual_sdcard.py')
ref=importlib.util.module_from_spec(spec); spec.loader.exec_module(ref)

class CmdError(Exception): pass
class Printer:
    def __init__(self, sd):self.sd=sd; self.events={}
    def register_event_handler(self, name, fn):self.events[name]=fn
    def lookup_object(self, name, default=None):return self.sd if name=='virtual_sdcard' else self
    def error(self,msg):return CmdError(msg)
    def config_error(self,msg):return ValueError(msg)
class Config:
    def __init__(self,printer): self.printer=printer
    def get_printer(self):return self.printer
class Executor:
    def submit(self,fn,*args,**kwargs):return fn(*args,**kwargs)
    def wrap_obj(self,value):return value
class Stats:
    def set_current_file(self,name):self.name=name
class Command:
    def __init__(self, name):self.name=name;self.responses=[]
    def get(self, key):return self.name
    def respond_raw(self, msg):self.responses.append(msg)
    def error(self, msg):return CmdError(msg)

class Guard(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.root.joinpath('Shapes').mkdir()
        self.source=self.root/'Shapes/V01_Shape.gcode';self.source.write_text('G1 X1\n')
        self.sd=ref.VirtualSD.__new__(ref.VirtualSD); self.sd.sdcard_dirname=str(self.root)
        self.sd.executor=Executor();self.sd.print_stats=Stats();self.sd.work_timer=None
        self.sd._reset_file=lambda:None;self.resume=[];self.sd.do_resume=lambda:self.resume.append(True)
        p=Printer(self.sd); guard.load_config(Config(p));p.events['klippy:connect']()
    def test_missing_symlink_does_not_shutdown_or_replace_selected_file(self):
        alias=self.root/'Frames_V01_Frame.gcode';alias.symlink_to('Frames/gone.gcode')
        cmd=Command('Shapes/V01_Shape.gcode')
        with self.assertLogs(level='WARNING'):
            self.sd.cmd_SDCARD_PRINT_FILE(cmd)
        self.assertEqual(self.sd.current_file.read(),'G1 X1\n');self.sd.current_file.close()
        self.assertEqual(self.resume,[True]);self.assertTrue(alias.is_symlink())
        self.assertEqual(self.sd.print_stats.name,'Shapes/V01_Shape.gcode')
    def test_removed_between_walk_and_stat_recovers(self):
        alias=self.root/'Frames_V01_Frame.gcode'; alias.symlink_to('Shapes/V01_Shape.gcode')
        real=os.path.getsize; deleted=[]
        def vanish(path):
            if path==str(alias) and not deleted:alias.unlink();deleted.append(True)
            return real(path)
        with patch.object(ref.os.path,'getsize',side_effect=vanish), self.assertLogs(level='WARNING'):
            self.sd.cmd_SDCARD_PRINT_FILE(Command('Shapes/V01_Shape.gcode'))
        self.assertEqual(self.sd.current_file.read(),'G1 X1\n');self.sd.current_file.close()
        self.assertEqual(deleted,[True]);self.assertEqual(self.resume,[True])
    def test_selected_missing_does_not_resume(self):
        (self.root/'bad.gcode').symlink_to('gone.gcode')
        with self.assertLogs(level='WARNING'), self.assertRaises(CmdError):
            self.sd.cmd_SDCARD_PRINT_FILE(Command('Shapes/nonexistent.gcode'))
        self.assertEqual(self.resume,[]);self.assertTrue(self.source.exists())
    def test_rescan_error_is_command_error_not_shutdown(self):
        (self.root/'bad.gcode').symlink_to('gone.gcode')
        with patch.object(guard,'_rescan',side_effect=PermissionError('denied')), self.assertLogs(level='ERROR'), self.assertRaises(CmdError):
            self.sd.cmd_SDCARD_PRINT_FILE(Command('Shapes/V01_Shape.gcode'))
        self.assertEqual(self.resume,[])
    def test_clean_list_is_unchanged(self):
        original=ref.VirtualSD.get_file_list(self.sd,True)
        with patch.object(guard,'_rescan',side_effect=AssertionError('unnecessary rescan')):
            self.assertEqual(original,self.sd.get_file_list(True))

class Install(unittest.TestCase):
    def test_idempotent_conflict_and_missing_klipper(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);pkg=root/'pkg'; (pkg/'tools').mkdir(parents=True)
            (pkg/'tools/r2_sd_file_guard.py').write_text('# guard')
            (pkg/'tools/r2_queue_intake.py').write_text('# intake')
            helper=pkg/'tools/r2_preview_data.py'
            extras=root/'klipper/klippy/extras';extras.mkdir(parents=True)
            (extras/'virtual_sdcard.py').write_text('# ref')
            with self.assertRaisesRegex(ValueError,'preview data helper'):installer.install(pkg,root/'klipper')
            self.assertFalse((extras/'r2_sd_file_guard.py').exists())
            helper.write_text('# preview helper')
            dest=installer.install(pkg,root/'klipper');self.assertTrue(dest.is_symlink())
            self.assertTrue((extras/'r2_queue_intake.py').is_symlink())
            self.assertEqual(dest,installer.install(pkg,root/'klipper'))
            dest.unlink();dest.write_text('other person')
            with self.assertRaises(ValueError):installer.install(pkg,root/'klipper')
            self.assertEqual(dest.read_text(),'other person')
            with self.assertRaises((OSError,ValueError)):installer.install(pkg,root/'missing')

if __name__=='__main__':unittest.main(verbosity=2)
