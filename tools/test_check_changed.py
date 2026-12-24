"""Selection tests for the local fast/check-changed helper; no hardware."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from check_changed import changed_paths, plan

class Selection(unittest.TestCase):
    def test_safety_critical_cfg_and_indirect_unknown_are_visible(self):
        commands, missing = plan(['macros/09_pause_filament.cfg', 'tools/r2_postproc.py'], 'changed')
        self.assertIn(('tools/config_validator.py',), commands)
        self.assertIn(('tools/r166_template_check.py',), commands)
        self.assertIn(('-m','unittest','test_filament_pause_handoff','test_calibration_and_pause_guards'), commands)
        self.assertIn('tools/r2_postproc.py', missing)
    def test_changed_paths_and_selected_tests_are_distinct(self):
        paths=['tools/r2_retry_policy.py','tools/r2_durable_queue.py','menus/lcd_menues.cfg']
        fast,_=plan(paths,'fast'); changed,_=plan(paths,'changed')
        self.assertIn(('tools/menu_sync_check.py',),fast)
        queue=('-m','unittest','test_queue_automatic_retry','test_durable_queue_recovery',
               'test_queue_source_consistency','test_queue_snapshot_bounds')
        self.assertNotIn(queue,fast);self.assertEqual(1,changed.count(queue))
    def test_update_transaction_selects_update_and_preflight_checks(self):
        for path in ('tools/r2_update_transaction.py', 'tools/r2_safe_update.py', 'update.sh'):
            with self.subTest(path=path):
                commands, unknown = plan([path], 'changed')
                self.assertIn(('-m', 'unittest', 'test_service_unit_installation',
                               'test_release_preflight', 'test_update_transaction'), commands)
                self.assertNotIn(path, unknown)

    def test_docs_do_not_imply_code_coverage(self):
        cmds,unknown=plan(['docs/RELEASE_REPORT.md'],'changed')
        self.assertEqual([],cmds);self.assertEqual([],unknown)
    def test_moved_handbook_selects_pdf_feature_tests(self):
        cmds, _ = plan(['docs/handbuecher/MANUAL.pdf'], 'changed')
        self.assertIn(('-m', 'unittest', 'test_pdf_version_parity', 'test_mold_pdf_roles'), cmds)

    def test_testfile_selected_by_module_even_in_fast_mode(self):
        cmds,_=plan(['tools/test_mold_pdf_roles.py'],'fast')
        self.assertIn(('-m','unittest','test_mold_pdf_roles'),cmds)
    def test_staged_unstaged_untracked_deleted_and_base_commits(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def git(*args):return subprocess.check_output(['git',*args],cwd=root,stderr=subprocess.DEVNULL)
            git('init','-q');git('config','user.email','test@example.invalid');git('config','user.name','Test')
            (root/'a.py').write_text('x=1\n');(root/'gone.py').write_text('x=1\n')
            git('add','.');git('commit','-qm','initial');base=git('rev-parse','HEAD').decode().strip()
            self.assertEqual([], changed_paths(root=root))
            (root/'committed.py').write_text('x=1\n');git('add','.');git('commit','-qm','second')
            (root/'a.py').write_text('x=2\n');git('add','a.py');(root/'a.py').write_text('x=3\n')
            (root/'gone.py').unlink();(root/'new file.py').write_text('x=4\n')
            self.assertEqual({'a.py','gone.py','new file.py'},set(changed_paths(root=root)))
            self.assertEqual({'a.py','gone.py','new file.py','committed.py'},set(changed_paths(base,root)))

if __name__=='__main__': unittest.main()
