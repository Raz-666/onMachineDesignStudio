#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""WIP-Arbeitsstand-ZIP (schlank) fuer Unterbrechungen.

Packt den AKTUELLEN Arbeitsbereich (inkl. uncommitted Aenderungen) als
Endanwender-Komplettbestand + Doku/PDFe; Tests, Testfixtures, Alt-Check-
skripte (rNNN_* ausser Laufzeittools) und docs-notes-Subdaten bleiben draussen.
KEIN Installationspaket, KEINE Druckfreigabe.
"""
import hashlib, os, re, sys, fnmatch, zipfile
import subprocess
from pathlib import Path, PurePosixPath

REPO = Path(__file__).resolve().parent.parent
BASE_COMMIT = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, cwd=REPO).strip()

NAME = 'R2-ARBEITSSTAND-%s-NICHT-INSTALLIEREN.zip' % BASE_COMMIT[:7]
path = REPO / NAME
side = REPO / (NAME + '.sha256')
if path.exists() or side.exists():
    raise SystemExit('Checkpoint ZIP or checksum already exists; refusing to overwrite')

# Schlanker Produktfilter (wie tools/build_release_zip.py) + docs-notes/*.md oben.
EXCLUDE_DIRS = {'.git', 'analyse', 'manual_work', '__pycache__', 'r2_backups', 'backups',
                'testprotokolle', 'recovered-local', 'testkandidaten', '.mypy_cache', '.ruff_cache', '.pytest_cache', '.audio_cache',
                '.venv', 'uploads_ref', 'releases', 'node_modules', 'dist', 'build', '.cache',
                '.local', '.config', 'testfixtures', 'Unselected files'}
EXCLUDE_FILES = ['*.zip', '*.zip.sha256', '*.log', '.env', '.env.*', '*catalog-secrets*.json',
                 'test_*.py', '*_test.py', 'checkpoint_zip_*.py', 'R2-DOCTOR-*']
HISTORIC_TOOL_RE = re.compile(r'^r\d{3}_[a-z0-9_]+\.(py|sh)$')
RUNTIME_TOOLS = {'r168_stampcheck.py', 'r193_gen_sweep.py', 'r197_gen_sweep.py'}


def keep(rel):
    parts = PurePosixPath(rel).parts
    if not parts:
        return False
    if any(p in EXCLUDE_DIRS for p in parts):
        return False
    name = parts[-1]
    # Offline test runs can deposit generated G-code and watcher state in the
    # repository root. They are neither source nor printer installation files.
    if len(parts) == 1 and (name.lower().endswith(('.gcode', '.gco', '.g')) or
                            name in {'watch_state.json', 'watcher.lock'}):
        return False
    if rel.startswith('docs-notes/') and len(parts) > 2:
        return False  # nur docs-notes/*.md (Dokumentation), keine Sub-Artefakte
    if parts[0] == 'tools' and HISTORIC_TOOL_RE.match(name) and name not in RUNTIME_TOOLS:
        return False
    return not any(fnmatch.fnmatch(name, pat) for pat in EXCLUDE_FILES) \
        and not name.endswith(('.r2bak', '.r2tmp'))


entries = []
for dirpath, dirs, files in os.walk(REPO):
    dirs[:] = [d for d in sorted(dirs) if d not in EXCLUDE_DIRS]
    for fn in sorted(files):
        rel = str(Path(dirpath, fn).relative_to(REPO)).replace(os.sep, '/')
        if keep(rel):
            entries.append(rel)
if not entries:
    raise SystemExit('Empty source snapshot')

warning = f'''R2-D2 ARBEITSSTAND – NICHT INSTALLIEREN ODER DRUCKEN

Dies ist ein schlanker Quellcode-Zwischenstand (MIT uncommitted Aenderungen),
KEIN geprueftes Update und KEINE Druckfreigabe.
Git-Basis-Commit: {BASE_COMMIT}
Enthalten: System (macros, menus, web, tools-Laufzeit), setup.sh/update.sh,
PDFe und Doku (MANUAL/README/docs/docs-notes/*.md). NICHT enthalten: Tests,
Testfixtures, Alt-Checkskripte, docs-notes-Subdaten, alte ZIPs.
Der MCU-Shutdown ist weiterhin ungeklaert; der Ausloeser darf nicht erneut
getestet werden. Reale Drucker-/Heizungspruefungen fehlen; die volle Testsuite
ist nicht gruen (drei Alt-Rote aus dem Ausgangsstand: MANUAL-Index,
Cake-Endkuerzung, Auswahltestsuite 18/5).
In Arbeit: Job-Queue-Lifecycle (A38-06) und Bild-Revision-Binding (A38-05).
Hinweise: QUELLCODE/docs-notes/QUEUE-LIFECYCLE-BLOCK.md,
QUELLCODE/docs-notes/BILDDEKODER-GRENZEN.md,
QUELLCODE/docs-notes/FEATURE-MODAL-ORAKEL.md.

Keine enthaltene setup.sh / update.sh auf einem Drucker ausfuehren.
'''.encode('utf-8')

manifest = []
try:
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6,
                         allowZip64=True) as z:
        z.writestr('00-BITTE-LESEN-NICHT-INSTALLIEREN.txt', warning)
        for rel in entries:
            data = (REPO / rel).read_bytes()
            st = (REPO / rel).stat()
            info = zipfile.ZipInfo('QUELLCODE/' + rel, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (st.st_mode & 0o7777) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
            manifest.append(hashlib.sha256(data).hexdigest() + '  ' + rel + '\n')
        z.writestr('MANIFEST-SHA256.txt', ''.join(manifest).encode('utf-8'))
    with zipfile.ZipFile(path) as z:
        bad = z.testzip()
        if bad:
            raise ValueError('ZIP CRC failed: ' + bad)
        if len(z.namelist()) != len(entries) + 2:
            raise ValueError('ZIP entry count mismatch')
        if z.read('QUELLCODE/tools/r2_postproc.py') != (REPO / 'tools/r2_postproc.py').read_bytes():
            raise ValueError('Source content mismatch')
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            digest.update(b)
    with side.open('x', encoding='utf-8') as f:
        f.write(digest.hexdigest() + '  ' + NAME + '\n')
    print('%s: %d source files; %s bytes; base %s' % (NAME, len(entries), format(path.stat().st_size, ','), BASE_COMMIT))
    print('sha256:', digest.hexdigest())
except BaseException:
    if path.exists():
        path.unlink()
    if side.exists():
        side.unlink()
    raise
