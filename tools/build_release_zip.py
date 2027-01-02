#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the FULL versioned klipper-e3-r2d2 update from an immutable Git ref.

Prepare stamps: python3 tools/build_release_zip.py 2026-11-26.64 --prepare
Commit source/docs/PDF changes, then build:
  python3 tools/build_release_zip.py 2026-11-26.64 --ref HEAD
After green CI/approved merge rebuild from origin/main into releases/.
No diff-only checkpoint, nested ZIP, analyse/, cache or untracked file.
Existing archives and checksum sidecars are never overwritten.
"""
import argparse
import hashlib
import tarfile
import tempfile
import fnmatch
import os
import re
import sys
import zipfile
import subprocess
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PREFIX = 'klipper-e3-r2d2/'

EXCLUDE_DIRS = {'.git', 'analyse', 'manual_work', '__pycache__', 'r2_backups', 'backups',
                'testprotokolle', '.mypy_cache', '.ruff_cache',
                '.pytest_cache', '.audio_cache', '.venv', 'uploads_ref', 'releases',
                'node_modules', 'dist', 'build', '.cache', '.local', '.config',
                # Auslieferung = System + PDFe + Endanwender-Doku. Entwickler-
                # notizen, Recovery-/Verifikationsdaten und Testfixtures gehoeren
                # nicht in den Endanwender-Update (waren ~80 MB der ~72 MB ZIP).
                'docs-notes', 'testfixtures'}
EXCLUDE_FILES = ['*.zip', '*.zip.sha256', '*.log', '.env', '.env.*', '*catalog-secrets*.json',
                 # Testdateien werden IMMER mitgeliefert (Nutzerregel). Checkpoint-Builder und
                 # Alt-Diagnosedumps bleiben draussen.
                 'checkpoint_zip_*.py', 'handover_inventory.py', 'R2-DOCTOR-*']
# Historische Alt-Release-Checkskripte (rNNN_*): nur die zur Laufzeit referenzierten
# wandern ins Produkt (aus setup.sh/update.sh/macros/Watcher referenziert).
HISTORIC_TOOL_RE = re.compile(r'^r\d{3}_[a-z0-9_]+\.(py|sh)$')
RUNTIME_TOOLS = {'r168_stampcheck.py', 'r193_gen_sweep.py', 'r197_gen_sweep.py'}


def is_postproc_shim(source):
    return ("R2_POSTPROC_COMPAT_SHIM = 1" in source
            and ".with_name('r2_postproc.py')" in source
            and "exec(_compat_loader.get_code('r2_postproc'), globals())" in source)


def bump_version(version):
    new_ver = 'R2-%s' % version
    errors = []
    p = os.path.join(REPO, 'macros', '01_state.cfg')
    s = Path(p).read_text(encoding='utf-8')
    m = re.search(r"variable_version:\s*'([^']+)'", s)
    if m:
        old = m.group(1)
        s = s.replace("variable_version: '%s'" % old,
                      "variable_version: '%s'" % new_ver)
        Path(p).write_text(s, encoding='utf-8')
        print('[bump] macros/01_state.cfg: %s -> %s' % (old, new_ver))
    else:
        errors.append('variable_version not found in macros/01_state.cfg')

    for pp in ('tools/r2_postproc.py', 'tools/r2_postproc_next.py'):
        p = os.path.join(REPO, pp)
        if not os.path.isfile(p):
            continue
        s = Path(p).read_text(encoding='utf-8')
        m = re.search(r"POSTPROC_RELEASE\s*=\s*'([^']+)'", s)
        if m:
            old = m.group(1)
            s = re.sub(r"POSTPROC_RELEASE\s*=\s*'[^']*'",
                       "POSTPROC_RELEASE = '%s'" % new_ver, s)
            Path(p).write_text(s, encoding='utf-8')
            print('[bump] %s: %s -> %s' % (pp, old, new_ver))
        elif pp.endswith('r2_postproc_next.py') and is_postproc_shim(s):
            print('[bump] %s: compatibility shim uses canonical version' % pp)
        else:
            errors.append('POSTPROC_RELEASE not found in %s' % pp)

    # The UI shows the release but exposes the engine ABI/build separately.
    p = os.path.join(REPO, 'web', 'index.html')
    s = Path(p).read_text(encoding='utf-8')
    pp = Path(REPO, 'tools', 'r2_postproc.py').read_text(encoding='utf-8')
    build = re.search(r"POSTPROC_BUILD\s*=\s*'([^']+)'", pp).group(1)
    s, display_count = re.subn(r'(<span id="ver">)[^<]*(</span>)',
                              lambda m: m[1] + new_ver + m[2], s)
    s, api_count = re.subn(r"(evalEnable:evalEnable,ver:')[^']*('})",
                          lambda m: m[1] + build + m[2], s)
    if display_count != 1 or api_count != 1:
        errors.append('web version markers missing or ambiguous')
    else:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(s)
        print('[bump] web/index.html: release %s, engine %s' % (new_ver, build))

    # 26.36: human-readable primary version headers must not stay on .31
    # while macro/web/PDF stamps advance. Only the primary header is changed;
    # historical release references and examples remain untouched.
    for rel, pattern in (
        ('MANUAL.md', r'(\*\*Version:\*\*[^\n]*?`)R2-[0-9-]+\.[0-9]+[a-z]*'),
        ('docs/TOOLS_INVENTORY.md', r'(\*Stand: )R2-[0-9-]+\.[0-9]+[a-z]*'),
    ):
        p = os.path.join(REPO, rel)
        if not os.path.isfile(p):
            errors.append('primary document missing: ' + rel)
            continue
        with open(p, encoding='utf-8') as f:
            text = f.read()
        text, count = re.subn(pattern, lambda m: m[1] + new_ver, text, count=1)
        if count != 1:
            errors.append('primary version header missing: ' + rel)
        else:
            with open(p, 'w', encoding='utf-8') as f:
                f.write(text)
            print('[bump] %s: %s' % (rel, new_ver))

    if errors:
        for e in errors:
            print('[ERROR] %s' % e)
        return False
    return True


def run_gates():
    print('\n=== Gates ===')
    ok = True
    r = subprocess.run([sys.executable, os.path.join(HERE, 'config_validator.py')],
                       capture_output=True, text=True, cwd=REPO)
    if r.returncode == 0:
        print('[gate] config_validator: PASSED')
    else:
        print('[gate] config_validator: FAILED')
        print((r.stdout or '')[-500:])
        print((r.stderr or '')[-500:])
        ok = False
    for dirpath, dirs, files in os.walk(os.path.join(REPO, 'tools')):
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        for fn in sorted(files):
            if fn.endswith('.py'):
                p = os.path.join(dirpath, fn)
                try:
                    compile(open(p, encoding='utf-8').read(), p, 'exec')
                except SyntaxError as e:
                    print('[gate] SYNTAX FAIL: %s: %s' % (p, e))
                    ok = False
    for fn in ('setup.sh', 'update.sh'):
        p = os.path.join(REPO, fn)
        r = subprocess.run(['bash', '-n', p], capture_output=True, text=True)
        if r.returncode != 0:
            print('[gate] bash -n %s: FAILED: %s' % (fn, r.stderr))
            ok = False
        else:
            print('[gate] bash -n %s: OK' % fn)
    return ok


def product_path(rel):
    parts=Path(rel).parts
    if not parts:
        return False
    if any(p in EXCLUDE_DIRS for p in parts[:-1]):
        return False
    name = parts[-1]
    if parts[0] == 'tools' and HISTORIC_TOOL_RE.match(name) and name not in RUNTIME_TOOLS:
        return False
    return not any(fnmatch.fnmatch(name, pat) for pat in EXCLUDE_FILES) and not name.endswith(('.r2bak','.r2tmp'))


def komplett_path(rel):
    """Komplett-Paket (--komplett): ALLES aus dem Projekt ausser Git-Daten,
    alten Release-ZIPs (kein ZIP im ZIP), Sicherungen und Laufzeit-Logs.
    Die Rebrickable-Inventar-CSV bleibt drin (lego.py braucht sie fuer alle Sets).
    """
    parts = Path(rel).parts
    if not parts or parts[0] in ('.git', 'releases', 'backups'):
        return False
    if rel == 'reference-models/thall72/inventory_parts.csv.zip':
        return True
    name = parts[-1]
    if name.endswith(('.zip', '.zip.sha256')):
        return False
    # Testprotokolle (*.log in analyse/testprotokolle) gehoeren zum Komplettpaket.
    if any(fnmatch.fnmatch(name, pat) for pat in ('.env', '.env.*', '*catalog-secrets*.json', 'R2-DOCTOR-*')):
        return False
    return not name.endswith(('.r2bak', '.r2tmp'))


ENDANWENDER_ROOT_KEEP = {'COMPATIBILITY.md', 'INSTALL.md', 'ISHAPER.md', 'LICENSE', 'MANUAL.md',
                         'README.md', 'VORSCHAU.md', 'setup.sh', 'update.sh', 'printer.cfg.example'}
ENDANWENDER_DEV_TOOLS = {'run_release_checks.sh', 'run_review_checks.sh', 'repair_git.sh', 'r223_fixture.jpg', 'r2_menu_test.sh', 'r197_gen_sweep.py'}
ENDANWENDER_ROOT_DIRS = {'macros', 'menus', 'web', 'slicer', 'tools', 'docs', 'reference-models', 'docs-notes'}
# Einzige Entwicklernotiz, die der Drucker zur Laufzeit liest (Herkunftsnachweis Botanicals).
ENDANWENDER_RUNTIME_NOTES = {'docs-notes/imported-26.34/botanicals_modul.original.py.txt'}


def endanwender_closure(revision):
    """Python modules of tools/ that the printer really runs: everything named in
    macros/, web/, menus/, setup.sh, update.sh, printer.cfg.example, plus the
    static import closure of those. Test, golden and developer scripts stay out."""
    import ast
    names = {}
    for entry in subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', revision],
                                         cwd=REPO, text=True).split('\n'):
        if entry.startswith('tools/') and entry.endswith('.py') and entry.count('/') == 1:
            names[os.path.basename(entry)[:-3]] = entry
    def src(path):
        return subprocess.check_output(['git', 'show', revision + ':' + path], cwd=REPO).decode('utf-8', 'replace')
    todo = []
    runtime_sources = []
    for entry in subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', revision],
                                         cwd=REPO, text=True).split('\n'):
        if entry.startswith(('macros/', 'web/', 'menus/')) or entry in ('setup.sh', 'update.sh', 'printer.cfg.example'):
            runtime_sources.append(src(entry))
    for text in runtime_sources:
        for m in re.finditer(r'([A-Za-z0-9_]+)\.py', text):
            if m.group(1) in names:
                todo.append(m.group(1))
    for n in ('r2_postproc', 'lego'):
        if n in names:
            todo.append(n)
    seen = set()
    while todo:
        n = todo.pop()
        if n in seen or n not in names:
            continue
        seen.add(n)
        text = src(names[n])
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                todo.extend(a.name.split('.')[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                todo.append(node.module.split('.')[0])
        for m in re.finditer(r'([A-Za-z0-9_]+)\.py', text):
            if m.group(1) in names:
                todo.append(m.group(1))
    return {names[n] for n in seen}


def endanwender_path(rel, closure):
    """Endanwender-Paket: nur was der Drucker laeuft und was der Nutzer liest."""
    if rel in ENDANWENDER_RUNTIME_NOTES:
        return True
    if not product_path(rel):
        return False
    parts = Path(rel).parts
    name = parts[-1]
    if parts[0] not in ENDANWENDER_ROOT_DIRS and not (len(parts) == 1 and name in ENDANWENDER_ROOT_KEEP):
        return False
    if len(parts) == 1:
        return name in ENDANWENDER_ROOT_KEEP
    if parts[0] == 'reference-models':
        # Rebrickable-Tabellen als CSV (lego.py: Suche/Liste offline). Das grosse
        # Teile-Inventar (inventory_parts.csv.zip, 14 MB) bleibt beim Download.
        return len(parts) == 3 and parts[1] == 'thall72' and name.endswith('.csv')
    if parts[0] == 'docs':
        # Nur die Handbuecher (werden als Wurzel-PDFs ausgeliefert), keine Entwicklerberichte.
        return len(parts) == 3 and parts[1] == 'handbuecher' and name.lower().endswith('.pdf')
    if parts[0] == 'tools':
        if len(parts) > 2:
            return ('fixtures' not in parts and 'golden' not in name and not name.endswith('.md')
                    and not name.startswith('test_') and not name.endswith('_test.py')
                    and 'testfixtures' not in parts)
        if name.endswith('.py'):
            return rel in closure and name not in ENDANWENDER_DEV_TOOLS
        return (not name.endswith(('.md', '.txt')) and 'golden' not in name and '_test' not in name
                and name not in ENDANWENDER_DEV_TOOLS)
    return True


def build_zip(version,ref='HEAD',output_dir=None,komplett=False,endanwender=False):
    """All product files from git archive, never working-tree or diff bytes."""
    revision=subprocess.check_output(['git','rev-parse','--verify',ref+'^{commit}'],cwd=REPO,text=True).strip()
    expected='R2-'+version
    needs_root_links = False
    needs_transform_safety = False
    needs_imaging = False
    needs_path_preview = False
    needs_giftbox = False
    needs_durable_output = False
    needs_strict_recovery = False
    needs_durable_tree = False
    needs_range_openings = False
    needs_scale_profile = False
    needs_coin_clearance = False
    needs_substitution_notes = False
    for rel,pattern in [('macros/01_state.cfg',r"variable_version:\s*'([^']+)'"),
                        ('tools/r2_postproc.py',r"POSTPROC_RELEASE\s*=\s*'([^']+)'"),
                        ('tools/r2_postproc_next.py',r"POSTPROC_RELEASE\s*=\s*'([^']+)'"),
                        ('web/index.html',r'<span id="ver">([^<]+)</span>')]:
        raw=subprocess.check_output(['git','show',revision+':'+rel],cwd=REPO).decode('utf-8')
        marker=re.search(pattern,raw)
        if not marker or marker[1]!=expected:
            if not (rel == 'tools/r2_postproc_next.py' and not marker and is_postproc_shim(raw)):
                raise ValueError('Committed version does not match filename: '+rel)
        if rel in ('tools/r2_postproc.py', 'tools/r2_postproc_next.py'):
            needs_path_preview |= ('from r2_path_preview import' in raw or 'from r2_preview_publish import' in raw)
            needs_giftbox |= 'from r2_giftbox_geometry import' in raw
            needs_durable_output |= 'from r2_durable_output import' in raw
            needs_strict_recovery |= 'from r2_strict_plate_recovery import' in raw
            needs_durable_tree |= 'from r2_durable_tree import' in raw
            needs_range_openings |= 'from r2_range_openings import' in raw
            needs_coin_clearance |= 'from r2_coin_clearance import' in raw
            needs_scale_profile |= 'from r2_scale_profile import' in raw
            needs_substitution_notes |= 'from r2_practical import substitution_notes' in raw
            needs_root_links |= 'from r2_root_links import' in raw
            needs_transform_safety |= 'from r2_transform_safety import' in raw
            needs_imaging |= bool(re.search(r'(?m)^\s*(?:import r2_imaging\b|from r2_imaging\s+import\b)', raw))
    # The immutable source ref must also pass the same review cap as CI.
    # Checking worktree-only gates missed late committed evidence in .72.
    from build_review_bundle import check_committed_budget
    check_committed_budget(REPO,revision)
    root=Path(REPO if output_dir is None else output_dir)
    root.mkdir(parents=True,exist_ok=True)
    # Beide Paketarten tragen den UPDATE-Namen: update.sh erkennt nur klipper-e3-r2d2-UPDATE-R2-*.zip
    # (Runde 22: ein Endanwender-Name wurde nicht installiert). Die Art steht im Inhalt, nicht im Namen.
    destination=root/('klipper-e3-r2d2-UPDATE-R2-%s.zip'%version)
    sidecar=destination.with_name(destination.name+'.sha256')
    if destination.exists() or sidecar.exists():
        raise FileExistsError('Never overwrite an existing release ZIP/checksum: '+str(destination))
    entries=subprocess.check_output(['git','ls-tree','-r','-z',revision],cwd=REPO).decode().split('\0')
    modes={}
    closure=endanwender_closure(revision) if endanwender else set()
    for entry in filter(None,entries):
        header,rel=entry.split('\t',1)
        if endanwender:
            keep=endanwender_path(rel,closure)
        else:
            keep=komplett_path(rel) if komplett else product_path(rel)
        if keep:modes[rel]=int(header.split()[0],8)
    selected=set(modes)
    if not selected:raise ValueError('No product files in committed reference')
    # Product packages retain legacy root PDF paths for installed users, while
    # the repository and canonical package copies live in docs/handbuecher.
    pdf_prefix = 'docs/handbuecher/'
    pdf_aliases = {rel: rel[len(pdf_prefix):] for rel in selected
                   if rel.startswith(pdf_prefix) and '/' not in rel[len(pdf_prefix):]
                   and rel.lower().endswith('.pdf')}
    if set(pdf_aliases.values()) & selected:
        raise ValueError('Root PDF collides with handbook compatibility alias')
    if 'tools/r2_audio_synth.py' in selected:
        audio_source=subprocess.check_output(['git','show',revision+':tools/r2_audio_synth.py'],cwd=REPO)
        if b'def render_named(' in audio_source and not {
                'tools/r2_audio_build.py','tools/r2_voice_library.py'} <= selected:
            raise ValueError('Committed named audio requires its WAV builder and voice library')
    if 'tools/lego_rebrickable_ldraw_catalog.py' in selected:
        catalog_source = subprocess.check_output(
            ['git', 'show', revision + ':tools/lego_rebrickable_ldraw_catalog.py'], cwd=REPO)
        if (b'r2_botanical_inventory_107.json.xz' in catalog_source and
                'tools/r2_botanical_inventory_107.json.xz' not in selected):
            raise ValueError('Committed botanical catalogue requires its offline inventory snapshot')
    if needs_coin_clearance and not {'tools/r2_coin_clearance.py', 'tools/r2_coin_path.py', 'tools/r2_range_openings.py'} <= selected:
        raise ValueError('Committed postprocessor requires coin passage modules')
    if 'tools/r2_coin_top_slot.py' in selected and not {
            'tools/r2_coin_rewrite.py', 'tools/r2_coin_geometry.py', 'tools/r2_coin_path.py',
            'tools/r2_path_preview.py', 'tools/r2_shadow.py', 'tools/r2_output_group.py', 'tools/gcode_meta.py',
            'tools/r2_postproc.py'} <= selected:
        raise ValueError('Committed manual 3D coin tool requires its runtime modules')
    if 'tools/r2_coin_top_slot.py' in selected:
        coin_tool = subprocess.check_output(['git', 'show', revision + ':tools/r2_coin_top_slot.py'], cwd=REPO)
        if (b'from r2_coin_surface import' in coin_tool and not {
                'tools/r2_coin_surface.py', 'tools/r2_coin_clearance.py',
                'tools/r2_range_openings.py'} <= selected):
            raise ValueError('Committed sampled 3D coin tool requires its surface search modules')
    if needs_range_openings and 'tools/r2_range_openings.py' not in selected:
        raise ValueError('Committed postprocessor requires range opening geometry')
    if needs_scale_profile and 'tools/r2_scale_profile.py' not in selected:
        raise ValueError('Committed postprocessor requires scale profile interpolation')
    if needs_path_preview and not {'tools/r2_path_preview.py','tools/r2_preview_publish.py','tools/r2_preview_data.py','tools/r2_shadow.py','tools/gcode_meta.py'} <= selected:
        raise ValueError('Committed postprocessor requires perspective preview modules')
    if 'tools/r2_practical.py' in selected:
        practical_dependencies=subprocess.check_output(['git','show',revision+':tools/r2_practical.py'],cwd=REPO)
        if b'from r2_part_alternates import' in practical_dependencies and 'tools/r2_part_alternates.py' not in selected:
            raise ValueError('Committed practical generator requires alternate-part module')
    if needs_substitution_notes:
        if 'tools/r2_practical.py' not in selected:
            raise ValueError('Committed postprocessor requires practical substitution notes')
        practical_source = subprocess.check_output(
            ['git', 'show', revision + ':tools/r2_practical.py'], cwd=REPO)
        if not re.search(rb'(?m)^def substitution_notes\s*\(', practical_source):
            raise ValueError('Committed postprocessor requires practical substitution notes')
    if needs_root_links and 'tools/r2_root_links.py' not in selected:
        raise ValueError('Committed postprocessor requires missing tools/r2_root_links.py')
    if needs_transform_safety and 'tools/r2_transform_safety.py' not in selected:
        raise ValueError('Committed postprocessor requires missing tools/r2_transform_safety.py')
    if needs_imaging and 'tools/r2_imaging.py' not in selected:
        raise ValueError('Committed postprocessor requires missing tools/r2_imaging.py')
    if needs_giftbox and not {'tools/r2_giftbox_geometry.py','tools/r2_giftbox_plan.py'} <= selected:
        raise ValueError('Committed postprocessor requires giftbox geometry and plan modules')
    if needs_durable_output and 'tools/r2_durable_output.py' not in selected:
        raise ValueError('Committed postprocessor requires durable output recovery')
    if needs_strict_recovery and 'tools/r2_strict_plate_recovery.py' not in selected:
        raise ValueError('Committed postprocessor requires strict plate recovery')
    if needs_durable_tree and 'tools/r2_durable_tree.py' not in selected:
        raise ValueError('Committed postprocessor requires durable directory recovery')
    state = subprocess.check_output(['git', 'show', revision + ':macros/01_state.cfg'], cwd=REPO)
    if (re.search(rb'(?m)^\s*\[r2_sd_file_guard\]\s*$', state) and
            not {'tools/r2_sd_file_guard.py', 'tools/r2_install_sd_guard.py'} <= selected):
        raise ValueError('Committed SD guard configuration requires guard and installer')
    if (re.search(rb'(?m)^\s*\[r2_queue_intake\]\s*$', state) and
            not {'tools/r2_queue_intake.py', 'tools/r2_install_sd_guard.py'} <= selected):
        raise ValueError('Committed queue intake configuration requires extra and installer')
    if re.search(rb'(?m)^\s*\[r2_queue_intake\]\s*$', state) and 'tools/r2_botanical_catalog_data.json' not in selected:
        raise ValueError('Committed queue intake requires the botanical draft catalogue')
    if ((re.search(rb'(?m)^\s*\[r2_sd_file_guard\]\s*$', state) or
         re.search(rb'(?m)^\s*\[r2_queue_intake\]\s*$', state)) and
            'tools/r2_preview_data.py' not in selected):
        raise ValueError('Committed SD guard/intake require preview data helper')
    fd,temp=tempfile.mkstemp(prefix='.release-',suffix='.zip',dir=root);os.close(fd)
    try:
        # Stream git archive to avoid a second RAM-sized copy of audio/assets.
        process=subprocess.Popen(['git','archive','--format=tar',revision,'--',*sorted(selected)],cwd=REPO,stdout=subprocess.PIPE)
        seen=set()
        try:
            with tarfile.open(fileobj=process.stdout,mode='r|') as archive,zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as zf:
                for entry in archive:
                    rel=entry.name
                    if rel not in selected:continue
                    if not entry.isfile():raise ValueError('Unsupported product file type: '+rel)
                    info=zipfile.ZipInfo(PREFIX+rel,(1980,1,1,0,0,0))
                    info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=modes[rel]<<16
                    # Spool only duplicated PDFs; avoid reading arbitrary PDFs
                    # or other large files fully into memory.
                    with archive.extractfile(entry) as stream:
                        if rel in pdf_aliases:
                            with tempfile.TemporaryFile() as copy:
                                if not endanwender:
                                    with zf.open(info, 'w') as target:
                                        while True:
                                            chunk = stream.read(1024*1024)
                                            if not chunk: break
                                            target.write(chunk); copy.write(chunk)
                                else:
                                    # Endanwender: Handbuch nur einmal, als Wurzel-PDF.
                                    while True:
                                        chunk = stream.read(1024*1024)
                                        if not chunk: break
                                        copy.write(chunk)
                                copy.seek(0)
                                alias = zipfile.ZipInfo(PREFIX+pdf_aliases[rel], (1980,1,1,0,0,0))
                                alias.compress_type=zipfile.ZIP_DEFLATED; alias.external_attr=modes[rel]<<16
                                with zf.open(alias, 'w') as target:
                                    while True:
                                        chunk = copy.read(1024*1024)
                                        if not chunk: break
                                        target.write(chunk)
                        else:
                            with zf.open(info, 'w') as target:
                                while True:
                                    chunk=stream.read(1024*1024)
                                    if not chunk:break
                                    target.write(chunk)
                    seen.add(rel)
            if process.wait()!=0:raise ValueError('git archive failed')
        finally:
            if process.poll() is None:process.terminate();process.wait()
            process.stdout.close()
        if seen!=selected:raise ValueError('Incomplete committed product snapshot')
        with zipfile.ZipFile(temp) as zf:
            if zf.testzip() is not None:raise ValueError('Release ZIP CRC failed')
        # Publish without replacing an existing artifact (including races).
        os.link(temp,destination)
        digest=hashlib.sha256()
        with destination.open('rb') as stream:
            for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
        with sidecar.open('x') as stream:stream.write(digest.hexdigest()+'  '+destination.name+'\n')
        print('[zip] %s (%d files, source %s)'%(destination,len(seen),revision))
        print('[sha256] '+str(sidecar))
        return str(destination)
    finally:
        os.unlink(temp)


def validate_zip(zip_path):
    print('\n=== Validating ZIP ===')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'r199_zip_check.py'),
                        '--zip', zip_path],
                       capture_output=True, text=True, cwd=REPO)
    print((r.stdout or '')[-1000:])
    if r.returncode == 0:
        print('[validate] r199_zip_check: PASSED')
        return True
    print('[validate] r199_zip_check: FAILED')
    if r.stderr:
        print(r.stderr[-500:])
    return False


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('--prepare',action='store_true',help='Update version stamps only; commit and rebuild PDFs before packaging')
    parser.add_argument('--ref',default='HEAD',help='Committed source; use origin/main after the approved green merge')
    parser.add_argument('--output-dir')
    parser.add_argument('--komplett',action='store_true',help='Komplettes Paket: alles aus dem Projekt ausser Git-Daten, alten Release-ZIPs und Sicherungen')
    parser.add_argument('--endanwender',action='store_true',help='Endanwender-Paket: nur Drucker-Laufzeit und Handbuecher (klein)')
    args=parser.parse_args()
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}\.\d+[a-z]*',args.version):parser.error('Invalid version format')
    if args.prepare:
        return 0 if bump_version(args.version) else 1
    if not run_gates():return 1
    path=build_zip(args.version,args.ref,args.output_dir,komplett=args.komplett,endanwender=args.endanwender)
    return 0 if validate_zip(path) else 1


if __name__ == '__main__':raise SystemExit(main())
