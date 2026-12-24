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
            'V05b_Groesser_Rahmen_TX.gcode':'Groesser-Rahmen-R2to8-TexX.gcode',
            '00_V05b_Groesser_Rahmen_TX.gcode':'Groesser-Rahmen-R2to8-TexX.gcode',
            '00_Groesser_Rahmen_V05b.gcode':'Groesser-Rahmen-R2to8.gcode',
            '00_Groesser_Rahmen_V05.gcode':'Groesser-Rahmen-R2to8.gcode',
            'Größer Rahmen.gcode':'Groesser-Rahmen-R2to8.gcode',
            'V03_Part_L1-9_TX.gcode':'Part-R2to8-R1to9-TexX.gcode',
            'Texture-V06a-Part--L1-9.gcode':'Part-R2to8-TexX-R1to9.gcode',
            'Part-L2-5.gcode':'Part-L2-5-R2to8.gcode',
        }
        for src,expected in cases.items():
            with self.subTest(source=src):
                self.assertEqual(expected,names.make_name('Range',src,['L2-8']))
        self.assertEqual(('Part-L2-5',['R7to9','TexX']),
                         names.split_stem('Range-V03aa-Part-L2-5--L7-9--TX.gcode'))
        for legacy,old_marker in [('Texture-V06a-Part.gcode','TexX'),
                                  ('Range-V06a-Part.gcode','Runknown'),
                                  ('Blocks-V06a-Part.gcode','BlkX'),
                                  ('Frames-V06a-Part.gcode','FrmX')]:
            with self.subTest(legacy=legacy):
                first=names.make_name('Range',legacy,['L2-8'])
                self.assertEqual('Part-R2to8-'+old_marker+'.gcode',first)
                self.assertEqual('Part-TexWellblech-R2to8-'+old_marker+'.gcode',
                                 names.make_name('Texture',first,name_hint='Wellblech'))
        self.assertEqual('Vase-TexWellblech-S100165085-T45.gcode',
                         names.make_name('Texture','Vase-S100165085-T45.gcode',name_hint='Wellblech'))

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

    def test_name_restrictions_and_unbounded_collision_suffix(self):
        with self.assertRaises(ValueError):names.make_name('Other','s.gcode')
        self.assertEqual('hello-world-TexX.gcode',names.make_name('Texture','hello_world.gcode'))
        for name in ('../x.gcode','x_y.gcode','x--y.gcode','x.stl'):
            with self.subTest(name=name),self.assertRaises(ValueError):names.Output('.',name)
        result='Part-R2to8-TexX.gcode'
        for _ in range(30):result=names.b_suffix(result)
        self.assertEqual('Part-R2to8'+'B'*30+'-TexX.gcode',result)
        self.assertEqual(('Part',['R2to8'+'B'*30,'TexX']),names.split_stem(result))

    def test_long_history_compacts_without_losing_newest_marker(self):
        source='A-readable-object-'+'-'.join('T%d' % i for i in range(1,100))+'.gcode'
        first=names.make_name('Range',source,['L2-8'])
        self.assertLessEqual(len(first.encode()),240)
        base,tags=names.split_stem(first)
        self.assertTrue(base.startswith('A-readable-object'))
        self.assertEqual('R2to8',tags[0])
        self.assertRegex(tags[-1],r'^Hist[0-9a-f]{12}$')
        self.assertEqual(first,names.make_name('Range',source,['L2-8']))
        second=names.make_name('Texture',first,name_hint='Wellblech')
        self.assertEqual('TexWellblech',names.split_stem(second)[1][0])
        self.assertLessEqual(len(second.encode()),240)

    def test_legacy_sequence_scanner_reports_errors_without_guessing(self):
        # Kept for legacy callers; Range/Texture themselves no longer scan.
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
            name=names.make_name('Range','part',['L2-4'])
            def save(i):
                data=('COMPLETE %d\n'%i).encode()*100
                with names.Output(d,name) as job:
                    Path(job.path).write_bytes(data)
                    result=job.publish()
                self.assertEqual(Path(result).read_bytes(),data)
                return Path(result).name
            with ThreadPoolExecutor(max_workers=8) as pool:result=list(pool.map(save,range(32)))
            self.assertEqual(len(set(result)),32)
            self.assertEqual({'part-R2to4'+'B'*i+'.gcode' for i in range(32)},set(result))
            self.assertFalse(list(Path(d).glob('.r2pending-*')))

    def test_private_until_complete_and_failure_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(RuntimeError,'build failed'):
                with names.Output(d,names.make_name('Texture','part')) as job:
                    Path(job.path).write_text('partial')
                    self.assertFalse(list(Path(d).glob('*.gcode')))
                    raise RuntimeError('build failed')
            self.assertEqual([],list(Path(d).iterdir()))

    def test_existing_file_directory_and_dangling_link_never_changed(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d,'part-TexWellblech.gcode');a.write_bytes(b'ORIGINAL')
            b=Path(d,'part-TexWellblechB.gcode');b.mkdir()
            c=Path(d,'part-TexWellblechBB.gcode');c.symlink_to('missing')
            with names.Output(d,a.name) as job:
                Path(job.path).write_text('COMPLETE');out=job.publish()
            self.assertEqual(Path(out).name,'part-TexWellblechBBB.gcode')
            self.assertEqual(a.read_bytes(),b'ORIGINAL');self.assertTrue(b.is_dir());self.assertTrue(c.is_symlink())
            self.assertFalse(Path(d,'missing').exists())

    def test_long_history_many_collisions_remains_bounded_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as d:
            source='Long-'+''.join('T%d-' % i for i in range(1,100))+'Shape.gcode'
            name=names.insert_marker(source,'T15')+'.gcode'
            self.assertGreater(len(name.encode()),230)
            paths=[]
            for i in range(60):
                with names.Output(d,name) as job:
                    Path(job.path).write_text('result %d' % i)
                    paths.append(Path(job.publish()))
            self.assertEqual(60,len(set(paths)))
            self.assertTrue(all(len(p.name.encode())<=240 for p in paths))
            self.assertEqual(['result %d' % i for i in range(60)], [p.read_text() for p in paths])
            self.assertTrue(all(names.split_stem(p.name)[1][0].startswith('T15') for p in paths))
            self.assertFalse(list(Path(d).glob('.r2pending-*')))

    def test_long_collision_names_are_safe_under_concurrent_publishers(self):
        with tempfile.TemporaryDirectory() as d:
            source='Long-'+''.join('T%d-' % i for i in range(1,100))+'Shape.gcode'
            name=names.insert_marker(source,'T15')+'.gcode'
            def publish(i):
                with names.Output(d,name) as job:
                    Path(job.path).write_text(str(i))
                    return Path(job.publish())
            with ThreadPoolExecutor(max_workers=8) as pool:
                paths=list(pool.map(publish,range(32)))
            self.assertEqual(32,len(set(paths)))
            self.assertEqual(set(map(str,range(32))),{p.read_text() for p in paths})
            self.assertTrue(all(len(p.name.encode())<=240 for p in paths))
            self.assertFalse(list(Path(d).glob('.r2pending-*')))

    def test_collision_rejects_unrepresentable_newest_marker_without_data_loss(self):
        with tempfile.TemporaryDirectory() as d:
            name='Part-Tex'+'A'*229+'.gcode'
            original=Path(d)/name;original.write_text('existing')
            with self.assertRaisesRegex(ValueError,'preserve newest marker'):
                with names.Output(d,name) as job:
                    Path(job.path).write_text('new')
                    job.publish()
            self.assertEqual('existing',original.read_text())
            self.assertEqual([original],list(Path(d).iterdir()))

    def test_unsupported_filesystem_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(OSError):
                with names.Output(d,names.make_name('Range','part')) as job:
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
            self.assertEqual(Path(tex).name,'SRC-TexRIDGES-Labels.gcode')
            self.assertEqual(info['file'],Path(tex).name)
            texture_before=hashlib.sha256(Path(tex).read_bytes()).hexdigest()
            out,_=pp.make_range(tex,2,4,out_dir=d)
            self.assertEqual(Path(out).name,'SRC-R2to4-TexRIDGES-Labels.gcode')
            self.assertEqual(gcode_meta.finalize(out,src=tex),'same')
            self.assertEqual(hashlib.sha256(Path(tex).read_bytes()).hexdigest(),texture_before)
            self.assertEqual(hashlib.sha256(Path(source).read_bytes()).hexdigest(),before)
            self.assertFalse(list(Path(d).glob('.r2pending-*')))
            self.assertTrue(Path(out).read_text().splitlines()[-1].startswith('PRINT_END'))

    def test_range_no_sequence_scan_and_publication_error_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            source,_=pp.make_labels(['SRC'],out_dir=d)
            original=Path(source).read_bytes()
            # There is no version to guess: block the old helper and confirm
            # Range still succeeds. Real publication must nevertheless fail
            # closed if the filesystem refuses its final hard link.
            with patch.object(names,'next_version',side_effect=AssertionError('unexpected sequence scan')):
                result,_=pp.make_range(source,2,4,out_dir=d)
            self.assertEqual('SRC-R2to4-Labels.gcode',Path(result).name)
            before=Path(result).read_bytes()
            with patch.object(names.os,'link',side_effect=PermissionError('cannot publish')):
                with self.assertRaises(PermissionError):pp.make_range(source,2,4,out_dir=d)
            self.assertEqual(before,Path(result).read_bytes())
            self.assertEqual(original,Path(source).read_bytes())
            self.assertEqual({Path(source),Path(result)},set(Path(d).iterdir()))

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
