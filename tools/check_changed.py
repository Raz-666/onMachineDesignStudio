#!/usr/bin/env python3
"""Fast, explicit offline checks for changed paths; NOT a release or safety approval.

Default comparison: working tree (including staged changes) against HEAD, plus
untracked, non-ignored files. Pass --base COMMIT to include committed changes
since that commit as well. Dynamic dependencies cannot be inferred reliably:
unknown paths are reported, and these checks do not replace the full CI.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def changed_paths(base='HEAD', root=ROOT):
    commit = subprocess.check_output(
        ['git', 'rev-parse', '--verify', '--end-of-options', base + '^{commit}'],
        cwd=root, text=True).strip()
    def paths(command):
        data = subprocess.check_output(command, cwd=root)
        return {os.fsdecode(p) for p in data.split(b'\0') if p}
    # Disable rename detection so both old and new paths are classified.
    return sorted(paths(['git', 'diff', '--no-renames', '--name-only', '-z', commit, '--']) |
                  paths(['git', 'ls-files', '--others', '--exclude-standard', '-z']))


def plan(paths, tier='fast'):
    """Return (checks, uncovered); checks are argument lists, not shell commands."""
    checks = []
    uncovered = []
    def add(*cmd):
        item = tuple(cmd)
        if item not in checks:
            checks.append(item)
    def unit(*modules):
        add('-m', 'unittest', *modules)

    pyfiles = sorted(p for p in paths if p.endswith('.py'))
    if pyfiles:
        add('-m', 'py_compile', *pyfiles)
    if any(p.endswith('.cfg') for p in paths):
        add('tools/config_validator.py')
    if any(p.startswith('menus/') or p in ('web/menu_structure.json', 'web/index.html',
           'tools/menu_json_export.py', 'tools/menu_sync_check.py') for p in paths):
        add('tools/menu_sync_check.py')
    if tier == 'changed' and any(p.endswith('.cfg') for p in paths):
        add('tools/r166_template_check.py')

    groups = {
        'filament': ('test_filament_pause_handoff', 'test_calibration_and_pause_guards'),
        'queue': ('test_queue_automatic_retry', 'test_durable_queue_recovery',
                  'test_queue_source_consistency', 'test_queue_snapshot_bounds'),
        'image': ('test_image_pick_ack', 'test_image_map_provenance'),
        'bricks': ('test_bricks_empty_job',),
        'texture': ('test_texture_geometry_safety', 'test_texture_periodic_fields'),
        'calibration': ('test_baseline_validation', 'test_opt_keep_current'),
        'install': ('test_service_unit_installation', 'test_release_preflight',
                    'test_update_transaction'),
        'pdf': ('test_pdf_version_parity', 'test_mold_pdf_roles'),
        'runner': ('test_check_changed',),
    }
    selected = set()
    for p in paths:
        if p in ('tools/check_changed.py', 'tools/test_check_changed.py', 'Makefile'):
            selected.add('runner')
        if p == 'macros/09_pause_filament.cfg': selected.add('filament')
        if p in ('macros/01_state.cfg', 'macros/05_materials.cfg'):
            selected.add('calibration')
        if p.startswith('tools/r2_') and ('queue' in p or 'retry' in p): selected.add('queue')
        if p.startswith('tools/') and ('image_pick' in p or 'image_map' in p): selected.add('image')
        if p.startswith('tools/') and ('bricks' in p or 'brickkit' in p): selected.add('bricks')
        if p.startswith('tools/') and 'texture' in p: selected.add('texture')
        if p in ('setup.sh', 'update.sh', 'tools/r2_release_preflight.py',
                 'tools/r2_safe_update.py', 'tools/r2_update_transaction.py',
                 'tools/r2_service_unit.py'):
            selected.add('install')
        if ((p.startswith('tools/make_') and p.endswith('.py')) or
                p == 'MANUAL.md' or
                (p.startswith('docs/handbuecher/') and p.endswith('.pdf'))):
            selected.add('pdf')
        if p.startswith('slicer/') or p == 'tools/feature_type_check.py':
            unit('test_feature_type_check')
        if p.startswith('tools/test_') and p.endswith('.py'):
            module = Path(p).stem
            if module.isidentifier(): unit(module)
        # Reporting is intentionally conservative: mapped files still have
        # indirect dependencies not represented by this small explicit map.
        if p.endswith('.py') and not (
                p.startswith('tools/test_') or p.startswith('tools/make_') or
                p in ('tools/check_changed.py', 'tools/menu_json_export.py',
                      'tools/menu_sync_check.py', 'tools/feature_type_check.py',
                      'tools/r2_release_preflight.py', 'tools/r2_safe_update.py',
                      'tools/r2_update_transaction.py', 'tools/r2_service_unit.py') or
                any(x in p for x in ('queue', 'retry', 'image_pick', 'image_map', 'bricks', 'brickkit', 'texture'))):
            uncovered.append(p)
    if tier == 'changed':
        for group in sorted(selected):
            unit(*groups[group])
    return checks, uncovered


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', default='HEAD', help='compare against this commit (default HEAD)')
    parser.add_argument('--tier', choices=('fast', 'changed'), default='fast')
    parser.add_argument('--dry-run', action='store_true', help='show selected checks without running')
    args = parser.parse_args(argv)
    try:
        paths = changed_paths(args.base)
        checks, uncovered = plan(paths, args.tier)
        print('Changed paths (%d):' % len(paths), flush=True)
        for p in paths: print('  '+p, flush=True)
        print('Scope: offline %s checks; not full CI, a release gate, or hardware validation.' % args.tier, flush=True)
        # diff --check catches whitespace errors in tracked/staged changes;
        # untracked files are not covered by that Git check.
        commands = [['git', 'diff', '--check', args.base, '--']]
        for check in checks:
            if check[:2] == ('-m', 'py_compile'):
                # Deleted files and symlinks are reported, never followed here.
                files = [p for p in check[2:] if (ROOT/p).is_file() and not (ROOT/p).is_symlink()]
                for p in check[2:]:
                    if p not in files: print('No syntax compile (deleted or symlink): '+p, flush=True)
                if files: commands.append([sys.executable, '-m', 'py_compile', *files])
            elif check[:2] == ('-m', 'unittest'):
                modules = []
                for module in check[2:]:
                    path = 'tools/' + module + '.py'
                    if path in paths and not (ROOT/path).is_file():
                        print('No test execution (deleted test): '+path, flush=True)
                    else:
                        modules.append(module)
                if modules:
                    commands.append([sys.executable, '-m', 'unittest', *modules])
            else:
                commands.append([sys.executable, *check])
        for p in paths:
            if p.endswith('.sh') and (ROOT/p).is_file() and not (ROOT/p).is_symlink():
                commands.append(['bash', '-n', p])
        env = os.environ.copy()
        env['PYTHONPATH'] = str(ROOT/'tools') + (os.pathsep + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
        for command in commands:
            print('+ '+repr(command), flush=True)
            if not args.dry_run:
                subprocess.run(command, cwd=ROOT, env=env, check=True)
        for p in uncovered:
            print('WARNING: no focused test mapping for %s; choose tests manually.' % p, flush=True)
        if not paths: print('No changed paths. No feature tests selected.', flush=True)
        return 0
    except (OSError, subprocess.CalledProcessError) as exc:
        print('Check failed: %s' % exc, file=sys.stderr)
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
