#!/usr/bin/env python3
"""Additive Range/Texture naming migration and real no-clobber publication."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import r2_output_names as names
import r2_postproc as pp
import r2_texture as tx


class NamingTests(unittest.TestCase):
    def test_exact_new_grammar_and_legacy_source_history(self):
        cases={
            'V05b_Groesser_Rahmen_TX.gcode':'Range-V07a-Groesser-Rahmen--L2-8--TX.gcode',
            '00_V05b_Groesser_Rahmen_TX.gcode':'Range-V07a-Groesser-Rahmen--L2-8--TX.gcode',
            '00_Groesser_Rahmen_V05b.gcode':'Range-V07a-Groesser-Rahmen--L2-8.gcode',
            '00_Groesser_Rahmen_V05.gcode':'Range-V07a-Groesser-Rahmen--L2-8.gcode',
            'Größer Rahmen.gcode':'Range-V07a-Groesser-Rahmen--L2-8.gcode',
            'V03_Part_L1-9_TX.gcode':'Range-V07a-Part--L2-8--L1-9--TX.gcode',
            'Texture-V06a-Part--L1-9.gcode':'Range-V07a-Part--L2-8--TX--L1-9.gcode',
            'Part-L2-5.gcode':'Range-V07a-Part-L2-5--L2-8.gcode',
        }
        for src,expected in cases.items():
            self.assertEqual(names.make_name('Range',7,src,['L2-8']),expected)
        self.assertEqual(names.make_name('Texture',100,'Range-V99z-Part--L2-5.gcode'),
                         'Texture-V100a-Part--L2-5.gcode')
        self.assertEqual(names.source_parts('Range-V03aa-Part-L2-5--L7-9--TX.gcode'),
                         ('Part-L2-5',['L7-9','TX']))

    def test_mixed_directory_sequence_and_legacy_recognition(self):
        with tempfile.TemporaryDirectory() as d:
            legacy=['V02_part.gcode','00_V05b_x.gcode','00_y_V07.gcode','00_y_V07b.gcode',
                    'Range-V11aa-Object--L2-4.gcode','Texture-V100a-Object.gcode']
            for name in legacy:Path(d,name).write_text(name)
            self.assertEqual(names.next_version(d),101)
            self.assertEqual(pp._next_gen_version(d),101)
            for name in legacy+['V05b_part.gcode']:
                self.assertTrue(pp._is_gen_name(name),name)
            for name in ('Object.gcode','Range-V1a-x.stl.gcode','V2_x.obj.gcode'):
                self.assertFalse(pp._is_gen_name(name),name)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()),sorted(legacy))

    def test_name_restrictions_and_unbounded_letters(self):
        self.assertEqual([names.letters(i) for i in (1,2,26,27,52,53)],['a','b','z','aa','az','ba'])
        for args in (('Other',1,'s'),('Range',0,'s'),('Range',True,'s')):
            with self.assertRaises(ValueError):names.make_name(*args)
        with self.assertRaises(ValueError):names.make_name('Range',1,'x'*250+'.gcode')
        for name in ('Range-V01a-../../x.gcode','Range-V01a-x_y.gcode','Range-V01a-x\n.gcode'):
            with self.assertRaises(ValueError):names.Output('.',name)
        self.assertNotIn('_',names.make_name('Texture',1,'hello_world.gcode'))

    def test_failed_scan_is_not_guessed_version_one(self):
        with patch.object(names.Path,'iterdir',side_effect=PermissionError):
            with self.assertRaises(PermissionError):names.next_version('/unreadable')


class DocumentVersionTests(unittest.TestCase):
    def test_builder_updates_primary_headers_but_not_history(self):
        import build_release_zip as builder
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            files={
                'macros/01_state.cfg':"variable_version: 'R2-2026-11-26.35'\n",
                'tools/r2_postproc.py':"POSTPROC_RELEASE = 'R2-2026-11-26.35'\nPOSTPROC_BUILD = 'R285'\n",
                'tools/r2_postproc_next.py':"POSTPROC_RELEASE = 'R2-2026-11-26.35'\nPOSTPROC_BUILD = 'R285'\n",
                'web/index.html':"<span id=\"ver\">old</span> evalEnable:evalEnable,ver:'R285'}",
                'MANUAL.md':"**Version:** current `R2-2026-11-26.31`.\nHistory: R2-2026-11-26.31\n",
                'docs/TOOLS_INVENTORY.md':"*Stand: R2-2026-11-26.35 (R285).*\nHistory: R2-2026-11-26.35\n",
            }
            for name,text in files.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            with patch.object(builder,'REPO',d):
                self.assertTrue(builder.bump_version('2026-11-26.36'))
            self.assertIn('current `R2-2026-11-26.36`',(root/'MANUAL.md').read_text())
            self.assertIn('History: R2-2026-11-26.31',(root/'MANUAL.md').read_text())
            self.assertIn('*Stand: R2-2026-11-26.36',(root/'docs/TOOLS_INVENTORY.md').read_text())
            self.assertIn('History: R2-2026-11-26.35',(root/'docs/TOOLS_INVENTORY.md').read_text())

    def test_version_bump_keeps_unified_compatibility_entry(self):
        import build_release_zip as builder
        shim=(Path(__file__).parent/'r2_postproc_next.py').read_text()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            files={
                'macros/01_state.cfg':"variable_version: 'R2-2026-11-26.35'\n",
                'tools/r2_postproc.py':"POSTPROC_RELEASE = 'R2-2026-11-26.35'\nPOSTPROC_BUILD = 'R285'\n",
                'tools/r2_postproc_next.py':shim,
                'web/index.html':"<span id=\"ver\">old</span> evalEnable:evalEnable,ver:'R285'}",
                'MANUAL.md':"**Version:** current `R2-2026-11-26.35`.\n",
                'docs/TOOLS_INVENTORY.md':"*Stand: R2-2026-11-26.35 (R285).*\n",
            }
            for name,text in files.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
            with patch.object(builder,'REPO',d):
                self.assertTrue(builder.bump_version('2026-11-26.36'))
            self.assertEqual(shim, (root/'tools/r2_postproc_next.py').read_text())
            self.assertIn("POSTPROC_RELEASE = 'R2-2026-11-26.36'", (root/'tools/r2_postproc.py').read_text())


class PublicationTests(unittest.TestCase):
    def test_concurrent_identical_plan_atomic_and_distinct(self):
        with tempfile.TemporaryDirectory() as d:
            name=names.make_name('Range',1,'part',['L2-4'])
            def save(i):
                data=('COMPLETE %d\n'%i).encode()*100
                with names.Output(d,name) as job:
                    Path(job.path).write_bytes(data)
                    result=job.publish()
                self.assertEqual(Path(result).read_bytes(),data)
                return Path(result).name
            with ThreadPoolExecutor(max_workers=8) as pool:result=list(pool.map(save,range(32)))
            self.assertEqual(len(set(result)),32)
            self.assertIn('Range-V01aa-part--L2-4.gcode',result)
            self.assertFalse(list(Path(d).glob('.r2pending-*')))

    def test_private_until_complete_and_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'build failed'):
                with names.Output(d,names.make_name('Texture',1,'part')) as job:
                    Path(job.path).write_text('partial')
                    self.assertFalse(list(Path(d).glob('*.gcode')))
                    raise RuntimeError('build failed')
            self.assertEqual([],list(Path(d).iterdir()))

    def test_existing_file_directory_and_dangling_link_never_changed(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d,'Texture-V01a-part.gcode');a.write_bytes(b'ORIGINAL')
            b=Path(d,'Texture-V01b-part.gcode');b.mkdir()
            c=Path(d,'Texture-V01c-part.gcode');c.symlink_to('missing')
            with names.Output(d,a.name) as job:
                Path(job.path).write_text('COMPLETE');out=job.publish()
            self.assertEqual(Path(out).name,'Texture-V01d-part.gcode')
            self.assertEqual(a.read_bytes(),b'ORIGINAL');self.assertTrue(b.is_dir());self.assertTrue(c.is_symlink())
            self.assertFalse(Path(d,'missing').exists())

    def test_unsupported_filesystem_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                with names.Output(d,names.make_name('Range',1,'part')) as job:
                    Path(job.path).write_text('complete')
                    with patch.object(names.os,'link',side_effect=OSError('no hard links')):job.publish()
            self.assertEqual([],list(Path(d).iterdir()))


class WriterTests(unittest.TestCase):
    def test_real_range_texture_chain_preserves_source_and_ready_metadata(self):
        import gcode_meta
        with tempfile.TemporaryDirectory() as d:
            source,_=pp.make_labels(['SRC'],out_dir=d)
            before=hashlib.sha256(Path(source).read_bytes()).hexdigest()
            tex,info=tx.apply_texture(source,out_dir=d)
            self.assertEqual(Path(tex).name,'Texture-V02a-SRC.gcode')
            self.assertEqual(info['file'],Path(tex).name)
            texture_before=hashlib.sha256(Path(tex).read_bytes()).hexdigest()
            out,_=pp.make_range(tex,2,4,out_dir=d)
            self.assertEqual(Path(out).name,'Range-V03a-SRC--L2-4--TX.gcode')
            self.assertEqual(gcode_meta.finalize(out,src=tex),'same')
            self.assertEqual(hashlib.sha256(Path(tex).read_bytes()).hexdigest(),texture_before)
            self.assertEqual(hashlib.sha256(Path(source).read_bytes()).hexdigest(),before)
            self.assertFalse(list(Path(d).glob('.r2pending-*')))
            self.assertTrue(Path(out).read_text().splitlines()[-1].startswith('PRINT_END'))

    def test_range_refuses_unreadable_sequence_instead_of_guessing(self):
        with tempfile.TemporaryDirectory() as d:
            source,_=pp.make_labels(['SRC'],out_dir=d)
            with patch.object(names,'next_version',side_effect=PermissionError('cannot list')):
                with self.assertRaises(PermissionError):pp.make_range(source,2,4,out_dir=d)
            self.assertEqual([Path(source)],list(Path(d).iterdir()))

    def test_range_metadata_failure_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            source,_=pp.make_labels(['SRC'],out_dir=d)
            for status in ('error','skip','foreign',None):
                with patch.object(pp,'_meta_finalize',return_value=status):
                    with self.assertRaises(RuntimeError):pp.make_range(source,2,4,out_dir=d)
                self.assertEqual([Path(source)],list(Path(d).iterdir()))

    def test_texture_midwrite_failure_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            source,_=pp.make_labels(['SRC'],out_dir=d)
            original=tx._parse_move
            def fail(line):
                # First pass also parses moves; fail only while output is being built.
                if list(Path(d).glob('.r2pending-*')):raise RuntimeError('midwrite')
                return original(line)
            with patch.object(tx,'_parse_move',side_effect=fail):
                with self.assertRaisesRegex(RuntimeError,'midwrite'):tx.apply_texture(source,out_dir=d)
            self.assertEqual([Path(source)],list(Path(d).iterdir()))


if __name__=='__main__':unittest.main()
