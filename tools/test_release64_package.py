#!/usr/bin/env python3
"""Full immutable product ZIP, correct prefix/stamps and no nested archives."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import build_release_zip as builder
import r2_release_preflight as preflight


class FullPackage(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.repo=self.root/'repo';self.repo.mkdir()
        self.git('init','-q');self.git('config','user.name','Package Test');self.git('config','user.email','package@example.invalid')
        self.files={
            'macros/01_state.cfg':"variable_version: 'R2-2026-11-26.64'\n",
            'tools/r2_postproc.py':"POSTPROC_RELEASE = 'R2-2026-11-26.64'\n",
            'tools/r2_postproc_next.py':"POSTPROC_RELEASE = 'R2-2026-11-26.64'\n",
            'web/index.html':'<span id="ver">R2-2026-11-26.64</span>\n',
            'setup.sh':'#!/bin/sh\ntrue\n','update.sh':'#!/bin/sh\ntrue\n',
            'menus/lcd_menues.cfg':'UNCHANGED PRODUCT FILE\n',
            'assets/audio/readme.txt':'keep existing audio assets\n',
            'MANUAL.pdf':'tracked PDF fixture\n',
            'analyse/private.txt':'not in release\n','old.zip':'not nested\n',
            '.cache/source.dat':'not shipped\n','.config/catalog-secrets-test.json':'not shipped\n',
            'old.zip.sha256':'not shipped\n','.env':'not shipped\n',
        }
        for name,content in self.files.items():self.put(name,content)
        (self.repo/'update.sh').chmod(0o755)
        self.git('add','.');self.git('commit','-qm','Full product fixture')
        self.head=self.git('rev-parse','HEAD').strip()

    def git(self,*args):return subprocess.check_output(['git','-C',str(self.repo),*args],text=True)
    def put(self,name,content):
        p=self.repo/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
    def build(self,where='release',ref='HEAD'):
        with patch.object(builder,'REPO',str(self.repo)):
            return Path(builder.build_zip('2026-11-26.64',ref,self.root/where))

    def test_full_product_not_just_changed_files_and_correct_root(self):
        self.put('new.txt','new product');self.git('add','new.txt');self.git('commit','-qm','Tiny change')
        path=self.build()
        with zipfile.ZipFile(path)as z:
            self.assertIsNone(z.testzip());self.assertTrue(all(n.startswith('klipper-e3-r2d2/')for n in z.namelist()))
            for name in ['menus/lcd_menues.cfg','assets/audio/readme.txt','setup.sh','update.sh','MANUAL.pdf','new.txt']:
                self.assertEqual(z.read(builder.PREFIX+name),(self.repo/name).read_bytes())
            self.assertTrue(z.getinfo(builder.PREFIX+'update.sh').external_attr>>16 & 0o111)

    def test_user_update_recovery_guide_is_packaged_but_dev_notes_are_not(self):
        guide = Path(__file__).resolve().parents[1] / 'docs/UPDATE-TRANSAKTION.md'
        self.put('docs/UPDATE-TRANSAKTION.md', guide.read_text(encoding='utf-8'))
        self.put('docs-notes/UPDATE-TRANSAKTION.md', 'developer redirect')
        self.git('add', '.'); self.git('commit', '-qm', 'User recovery guide')
        with zipfile.ZipFile(self.build()) as z:
            self.assertEqual(guide.read_bytes(), z.read(builder.PREFIX+'docs/UPDATE-TRANSAKTION.md'))
            self.assertNotIn(builder.PREFIX+'docs-notes/UPDATE-TRANSAKTION.md', z.namelist())

    def test_relocated_pdf_is_also_available_at_legacy_package_root(self):
        self.git('rm','MANUAL.pdf')
        self.put('docs/handbuecher/MANUAL.pdf','handbook bytes')
        self.git('add','.');self.git('commit','-qm','Relocated handbook')
        with zipfile.ZipFile(self.build()) as z:
            self.assertEqual(b'handbook bytes',z.read(builder.PREFIX+'docs/handbuecher/MANUAL.pdf'))
            self.assertEqual(b'handbook bytes',z.read(builder.PREFIX+'MANUAL.pdf'))
            self.assertEqual(z.getinfo(builder.PREFIX+'MANUAL.pdf').external_attr >> 16, 0o100644)

    def test_relocated_pdf_and_root_collision_fails_closed(self):
        self.put('docs/handbuecher/MANUAL.pdf','different handbook bytes')
        self.git('add','.');self.git('commit','-qm','Ambiguous handbooks')
        with self.assertRaisesRegex(ValueError,'collides'):
            self.build()

    def test_permissions_come_from_git_tree_not_git_archive_umask(self):
        self.git('config','tar.umask','000')
        with zipfile.ZipFile(self.build())as z:
            self.assertEqual(z.getinfo(builder.PREFIX+'update.sh').external_attr>>16,0o100755)
            self.assertEqual(z.getinfo(builder.PREFIX+'MANUAL.pdf').external_attr>>16,0o100644)

    def test_dirty_worktree_and_untracked_files_cannot_leak_into_zip(self):
        self.put('setup.sh','BROKEN DIRTY SETUP');self.put('untracked.gcode','not a product source')
        with zipfile.ZipFile(self.build())as z:
            self.assertEqual(z.read(builder.PREFIX+'setup.sh'),self.files['setup.sh'].encode())
            self.assertNotIn(builder.PREFIX+'untracked.gcode',z.namelist())

    def test_analyse_archives_caches_secrets_and_sidecars_are_excluded(self):
        with zipfile.ZipFile(self.build())as z:
            for n in z.namelist():
                self.assertNotIn('/analyse/',n);self.assertNotIn('/.cache/',n);self.assertNotIn('/.config/',n)
                self.assertFalse(n.endswith(('.zip','.zip.sha256','/.env')))

    def test_all_three_committed_stamps_must_match_filename(self):
        self.put('tools/r2_postproc_next.py',"POSTPROC_RELEASE = 'R2-2026-11-26.54'\n")
        self.git('add','.');self.git('commit','-qm','Bad version')
        with self.assertRaisesRegex(ValueError,'version'):self.build()
        self.assertFalse((self.root/'release').exists())

    def test_committed_web_display_stamp_is_checked_not_the_clean_worktree(self):
        self.put('web/index.html','<span id="ver">R2-2026-11-26.63</span>')
        self.git('add','.');self.git('commit','-qm','Stale committed Web display')
        self.put('web/index.html',self.files['web/index.html'])
        with self.assertRaisesRegex(ValueError,'version.*web/index.html'):self.build()
        self.assertFalse((self.root/'release').exists())

    def test_missing_web_marker_rejects_before_creating_any_release_file(self):
        self.put('web/index.html','<html>No release marker</html>')
        self.git('add','.');self.git('commit','-qm','Missing committed Web display')
        with self.assertRaisesRegex(ValueError,'version.*web/index.html'):self.build()
        self.assertFalse((self.root/'release').exists())

    def test_unified_shim_uses_canonical_version_and_is_packaged(self):
        shim = (Path(__file__).parent/'r2_postproc_next.py').read_text()
        self.put('tools/r2_postproc_next.py', shim)
        self.git('add', '.'); self.git('commit', '-qm', 'Unified compatibility shim')
        with zipfile.ZipFile(self.build()) as z:
            self.assertEqual(z.read(builder.PREFIX+'tools/r2_postproc_next.py'), shim.encode())
            self.assertIn(b'POSTPROC_RELEASE', z.read(builder.PREFIX+'tools/r2_postproc.py'))

    def test_named_audio_builder_and_library_must_be_in_committed_ref(self):
        self.put('tools/r2_audio_synth.py','def render_named(): pass\n')
        self.git('add','.');self.git('commit','-qm','Named audio')
        with self.assertRaisesRegex(ValueError,'WAV builder and voice library'):self.build()
        self.put('tools/r2_audio_build.py','# builder\n')
        self.put('tools/r2_voice_library.py','# voices\n')
        self.git('add','.');self.git('commit','-qm','Audio dependencies')
        with zipfile.ZipFile(self.build()) as z:
            self.assertIn(builder.PREFIX+'tools/r2_audio_build.py',z.namelist())
            self.assertIn(builder.PREFIX+'tools/r2_voice_library.py',z.namelist())

    def test_botanical_offline_snapshot_must_be_in_committed_package(self):
        self.put('tools/lego_rebrickable_ldraw_catalog.py', "SNAPSHOT = 'r2_botanical_inventory_107.json.xz'\n")
        self.git('add', '.'); self.git('commit', '-qm', 'Catalogue needs snapshot')
        self.put('tools/r2_botanical_inventory_107.json.xz', 'untracked snapshot')
        with self.assertRaisesRegex(ValueError, 'offline inventory snapshot'):
            self.build()
        self.git('add', 'tools/r2_botanical_inventory_107.json.xz')
        self.git('commit', '-qm', 'Include snapshot')
        with zipfile.ZipFile(self.build()) as z:
            self.assertEqual(z.read(builder.PREFIX+'tools/r2_botanical_inventory_107.json.xz'), b'untracked snapshot')

    def test_manual_coin_tool_requires_committed_dependencies(self):
        self.put('tools/r2_coin_top_slot.py', '# manual 3D coin tool\n')
        self.git('add', '.'); self.git('commit', '-qm', 'Manual coin tool')
        required=('r2_coin_rewrite.py','r2_coin_geometry.py','r2_coin_path.py',
                  'r2_path_preview.py','r2_shadow.py','r2_output_group.py','gcode_meta.py')
        for name in required:self.put('tools/'+name, '# untracked dependency\n')
        with self.assertRaisesRegex(ValueError, 'manual 3D coin tool requires'):
            self.build()
        self.git('add', *('tools/'+name for name in required))
        self.git('commit', '-qm', 'Include manual coin dependencies')
        with zipfile.ZipFile(self.build()) as z:
            for name in required:
                self.assertIn(builder.PREFIX+'tools/'+name,z.namelist())

    def test_sampled_coin_tool_requires_committed_surface_modules(self):
        self.put('tools/r2_coin_top_slot.py','from r2_coin_surface import propose_top_slot\n')
        required=('r2_coin_rewrite.py','r2_coin_geometry.py','r2_coin_path.py',
                  'r2_path_preview.py','r2_shadow.py','r2_output_group.py','gcode_meta.py')
        for name in required:self.put('tools/'+name,'# dependency\n')
        self.git('add','.');self.git('commit','-qm','Sampled coin tool')
        for name in ('r2_coin_surface.py','r2_coin_clearance.py','r2_range_openings.py'):
            self.put('tools/'+name,'# untracked surface dependency\n')
        with self.assertRaisesRegex(ValueError,'surface search modules'):self.build()
        self.git('add','tools/r2_coin_surface.py','tools/r2_coin_clearance.py','tools/r2_range_openings.py')
        self.git('commit','-qm','Include surface dependencies')
        with zipfile.ZipFile(self.build()) as z:
            for name in ('r2_coin_surface.py','r2_coin_clearance.py','r2_range_openings.py'):
                self.assertIn(builder.PREFIX+'tools/'+name,z.namelist())

    def test_practical_alternates_require_committed_module(self):
        self.put('tools/r2_practical.py','from r2_part_alternates import alternatives\n')
        self.git('add','.');self.git('commit','-qm','Practical alternates')
        self.put('tools/r2_part_alternates.py','# untracked helper\n')
        with self.assertRaisesRegex(ValueError,'alternate-part module'):self.build()
        self.git('add','tools/r2_part_alternates.py');self.git('commit','-qm','Alternate helper')
        with zipfile.ZipFile(self.build()) as z:
            self.assertIn(builder.PREFIX+'tools/r2_part_alternates.py',z.namelist())

    def test_practical_substitution_notes_must_be_in_committed_package(self):
        self.put('tools/r2_postproc.py',self.files['tools/r2_postproc.py']+
                 'from r2_practical import substitution_notes\n')
        self.git('add','.');self.git('commit','-qm','Postprocessor needs substitution notes')
        self.put('tools/r2_practical.py','def substitution_notes(rows): return []\n')
        with self.assertRaisesRegex(ValueError,'practical substitution notes'):self.build()
        self.put('tools/r2_practical.py','# older practical module without helper\n')
        self.git('add','tools/r2_practical.py');self.git('commit','-qm','Older practical module')
        with self.assertRaisesRegex(ValueError,'practical substitution notes'):self.build()
        self.put('tools/r2_practical.py','def substitution_notes(rows): return []\n')
        self.git('add','tools/r2_practical.py');self.git('commit','-qm','Include helper')
        with zipfile.ZipFile(self.build()) as z:
            self.assertIn(b'def substitution_notes',z.read(builder.PREFIX+'tools/r2_practical.py'))

    def test_root_link_dependency_must_be_in_committed_package(self):
        self.put('tools/r2_postproc.py', self.files['tools/r2_postproc.py'] +
                 'from r2_root_links import sync_root_links\n')
        self.git('add', '.'); self.git('commit', '-qm', 'Postprocessor needs links')
        # An untracked worktree copy must not mask the incomplete committed ref.
        self.put('tools/r2_root_links.py', '# required dependency\n')
        with self.assertRaisesRegex(ValueError, 'missing tools/r2_root_links.py'):
            self.build()
        self.assertFalse(list((self.root/'release').glob('*.zip')))
        self.git('add', 'tools/r2_root_links.py'); self.git('commit', '-qm', 'Include dependency')
        with zipfile.ZipFile(self.build()) as z:
            self.assertEqual(z.read(builder.PREFIX+'tools/r2_root_links.py'), b'# required dependency\n')

    def test_imaging_engine_must_be_in_committed_package(self):
        self.put('tools/r2_postproc.py', self.files['tools/r2_postproc.py'] +
                 'def render():\n    import r2_imaging as image\n')
        self.git('add', '.'); self.git('commit', '-qm', 'Postprocessor needs imaging')
        self.put('tools/r2_imaging.py', '# required image dependency\n')
        with self.assertRaisesRegex(ValueError, 'missing tools/r2_imaging.py'):
            self.build()
        self.git('add', 'tools/r2_imaging.py'); self.git('commit', '-qm', 'Include imaging')
        with zipfile.ZipFile(self.build()) as z:
            self.assertEqual(z.read(builder.PREFIX+'tools/r2_imaging.py'), b'# required image dependency\n')

    def test_offline_preflight_accepts_actual_builder_fixture(self):
        self.put('tools/r2_root_links.py', '# required by current candidate contract\n')
        self.git('add', 'tools/r2_root_links.py'); self.git('commit', '-qm', 'Include root links')
        path = self.build()
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        result = preflight.inspect_zip(path, digest, 'R2-2026-11-26.64')
        self.assertEqual(digest, result['sha256'])
        self.assertGreaterEqual(result['members'], 7)

    def test_existing_archive_and_checksum_are_never_overwritten(self):
        path=self.build();before=path.read_bytes()
        with self.assertRaises(FileExistsError):self.build()
        self.assertEqual(path.read_bytes(),before)
        path.unlink()
        with self.assertRaises(FileExistsError):self.build()

    def test_checksum_sidecar_matches_full_archive(self):
        path=self.build();sidecar=Path(str(path)+'.sha256')
        self.assertEqual(sidecar.read_text(),hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n')

    def test_rebuild_same_reference_is_byte_identical_and_old_ref_is_not_head(self):
        first=self.build('one',self.head)
        self.put('later.txt','not in older commit');self.git('add','.');self.git('commit','-qm','Later source')
        second=self.build('two',self.head)
        self.assertEqual(first.read_bytes(),second.read_bytes())
        with zipfile.ZipFile(second)as z:self.assertNotIn(builder.PREFIX+'later.txt',z.namelist())

    def test_committed_review_overflow_cannot_publish_even_with_small_clean_worktree(self):
        import build_review_bundle as review
        self.put('docs-notes/large-proof.json','entire committed evidence' * 80)
        self.git('add','.');self.git('commit','-qm','Large committed review evidence')
        # Worktree shrink must not hide the committed oversized source.
        self.put('docs-notes/large-proof.json','tiny dirty copy')
        with patch.object(review,'MAX_BYTES',1000):
            with self.assertRaisesRegex(ValueError,'review archive size limit'):
                self.build()
        self.assertFalse((self.root/'release').exists())

    def test_review_preflight_uses_requested_old_ref_not_current_head(self):
        import build_review_bundle as review
        old=review.check_committed_budget(self.repo,self.head)
        self.put('docs-notes/later.json','new evidence' * 1000)
        self.git('add','.');self.git('commit','-qm','Oversized newer source')
        with patch.object(review,'MAX_BYTES',old['total_bytes']):
            self.build(ref=self.head)
            with self.assertRaisesRegex(ValueError,'review archive size limit'):
                self.build(where='blocked',ref='HEAD')

    def test_symlink_is_rejected_instead_of_following_arbitrary_worktree_path(self):
        (self.repo/'linked.txt').symlink_to('/etc/passwd')
        self.git('add','linked.txt');self.git('commit','-qm','Symlink fixture')
        with self.assertRaisesRegex(ValueError,'type'):self.build()
        self.assertFalse(list((self.root/'release').glob('*.zip')))
        self.assertFalse(list((self.root/'release').glob('.release-*')))


if __name__=='__main__':unittest.main()
