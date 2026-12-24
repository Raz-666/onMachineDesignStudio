#!/usr/bin/env python3
"""Validate an immutable release against committed product blobs, not worktree bytes.
Usage: python validate-archive.py SOURCE_COMMIT ZIP_PATH OUTPUT_JSON
The packer's product_path is the documented inclusion policy only; independent
ZIP enumeration, Git blob object hashes, modes, CRC and sidecar are checked here.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'tools'))
from build_release_zip import product_path

ref, filename, output = sys.argv[1:]
revision = subprocess.check_output(['git', 'rev-parse', '--verify', ref + '^{commit}'], cwd=ROOT, text=True).strip()
algorithm = subprocess.check_output(['git', 'rev-parse', '--show-object-format'], cwd=ROOT, text=True).strip()
assert algorithm in ('sha1', 'sha256')
entries = subprocess.check_output(['git', 'ls-tree', '-r', '-z', revision], cwd=ROOT).decode().split('\0')
expected = {}
for entry in filter(None, entries):
    meta, name = entry.split('\t', 1)
    mode, kind, blob = meta.split()
    if product_path(name):
        assert kind == 'blob'
        expected['klipper-e3-r2d2/' + name] = (int(mode, 8), blob)
path = Path(filename)
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None, 'CRC mismatch'
    assert len(z.namelist()) == len(set(z.namelist())), 'duplicate paths'
    assert set(z.namelist()) == set(expected), 'committed product file list mismatch'
    for info in z.infolist():
        data = z.read(info)
        mode, blob = expected[info.filename]
        assert info.external_attr >> 16 == mode, ('mode', info.filename)
        raw = b'blob ' + str(len(data)).encode() + b'\0' + data
        assert hashlib.new(algorithm, raw).hexdigest() == blob, ('blob', info.filename)
sha = hashlib.sha256(path.read_bytes()).hexdigest()
assert path.with_name(path.name + '.sha256').read_text() == sha + '  ' + path.name + '\n'
old = {
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.86.zip': '8fa7b82453f2e598ed98c23c22258ed425d08e77527a456dc6278073c590f3fe',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.85.zip': '5ec06e2b851cfe9d2659358af4f0ef26ebaa73b0237699e32d5fae681aeb496f',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.84.zip': '11002032d82971c3e1909cd94b918e60aaf269bb8293f51863f86a9bb281e55f',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.83.zip': '1ceb8a456afaa52246c28f375673ab71bd424fea699f2230dc5da84f71c917c6',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.82.zip': '2012aefb74e7fc1a828e123f393615bef0e27983eb7e32906e300267e274ef74',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.81.zip': '311b17b4f579ad3498b476369e30916483c8d49dc5d586920e909568a336ba9e',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.80.zip': '57d90b064b11cb328c1d16320d91c74d78ba5694440c35ceff89ad4748e3fa0c',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.79.zip': '3b545cdd794c2fc3833923bebbb4f7d429f8b8361ffbaee0bd66581c2004512d',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.78.zip': '3e61d61f88a6322cb2569ea85bd3b39ca195080475519d610c2ee0d4c877c6de',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.77.zip': '96acac7e211c17e2a4c07c07f99f36c91eaeafd93c69f9219b32d21a6ad147d3',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.76.zip': 'b2bfbecf10b212bfd77c253a52034af4c36c2403d2c867d5a8990fdcfd7c326a',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.75.zip': '06fcdeeace3afe5affc7aa3bf0377f1d71f46b6fe1b3a0b7046aff1326c97215',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-30.74.zip': 'a35b149d8e2bcb164b6b346105e0b5dabb3f5e90e1cead436afd6aba4a11b8ae',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-26.73.zip': '4ae8ac5188fe115e860f8694ccfd61cb86a7d8469feca543ca6be8bc8122acd6',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-26.72.zip': 'e9b4dad651f8474d91968351c38103c5d3a69f689ac0512d8418394590de6910',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-26.71.zip': 'f8e87760c2e4f576b43470600eca90273a0c97442276db232b9aed65b2899333',
    'micro-peace-lily-6614217-1-26.71-nozzle-0.3mm.zip': '054ede6596aa2e0b50c573c42a094eb5ba2c8967aac1890cf20eb3c7eccdebf2',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-26.70.zip': 'cec23f6cba0698d5affeef63a3c05f3ee7ba151793b3db55e9931e6a7c1ae936',
    'klipper-e3-r2d2-UPDATE-R2-2026-11-26.69.zip': '22c2c4e79d773f9f208c0844a485d2b81df0e67f5eebde013e91eb26531e3336',
    'micro-peace-lily-6614217-1-26.69-nozzle-0.3mm.zip': '53ea7f1309f9c6b006ee3fdb2dfc7ec5e11cf3056d1847f0f7ddc6f618ee4c36',
}
for name, digest in old.items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, ('historical archive changed', name)
result = dict(source_ref=revision, zip=path.name, bytes=path.stat().st_size,
              files=len(expected), crc=True, git_blobs_exact=True,
              git_modes_exact=True, no_duplicate_paths=True, sidecar_matches=True,
              sha256=sha, historical_69_to_86_archives_unchanged=True,
              historical_lily_inventory_gcode_proof_not_rerun_here=True,
              physical_assembled_sets_verified=0, all_botanicals_complete=False)
Path(output).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
