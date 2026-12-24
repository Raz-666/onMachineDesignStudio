#!/usr/bin/env python3
"""Read the delivered complete Lily ZIP; verify actual bytes and full inventory.
Usage: python validate-print-archive.py ZIP_PATH SOURCE_COMMIT OUTPUT_JSON
"""
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

filename, source_ref, output = sys.argv[1:]
path = Path(filename)
assert path.name == 'micro-peace-lily-6614217-1-26.71-nozzle-0.3mm.zip'
prefix = path.stem + '/'
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    names = z.namelist()
    assert len(names) == len(set(names)) == 20
    assert all(n.startswith(prefix) and '..' not in PurePosixPath(n).parts for n in names)
    def read(name):
        return z.read(prefix + name)
    manifest = json.loads(read('manifest.json'))
    proof = json.loads(read('independent-check.json'))
    assert proof['complete_original_inventory_gcode']
    assert proof['actual_original_objects'] == 46
    assert proof['actual_whole_body_centerlines'] == 151921
    assert proof['outside_body_centerlines'] == 0
    assert not proof['physical_print_verified'] and not proof['assembly_verified']
    assert manifest['settings']['nozzle'] == .3 and not manifest['autostart']
    assert manifest['quantity_check']['exact']
    assert manifest['quantity_check']['generated_instances'] == 46
    assert len(manifest['parts']) == 16 and len(manifest['plates']) == 15
    expected = {p['file']: p['gcode_sha256'] for p in manifest['plates']}
    assert expected == {p['file']: p['gcode_sha256'] for p in proof['proofs']}
    assert {n[len(prefix):] for n in names if n.endswith('.gcode')} == set(expected)
    for name, sha in expected.items():
        data = read(name)
        assert hashlib.sha256(data).hexdigest() == sha
        assert data.splitlines()[0] == b'; R2-GEN core R2-2026-11-26.71 (R285)'
    rows = list(csv.DictReader(io.StringIO(read('STUECKLISTE.csv').decode())))
    assert {(r['original_part'], r['color_id']): int(r['quantity']) for r in rows} == {
        (p['id'], str(p['color'])): p['quantity'] for p in manifest['parts']}
    hashes = dict(line.split('  ', 1)[::-1] for line in read('SHA256SUMS.txt').decode().splitlines())
    assert set(hashes) == {n[len(prefix):] for n in names} - {'SHA256SUMS.txt'}
    for name, sha in hashes.items():
        assert hashlib.sha256(read(name)).hexdigest() == sha
    text = read('BITTE-ZUERST-LESEN.md').decode()
    assert source_ref in text and '0,3-mm-Düse' in text
    assert 'KEINE physische' in text and 'NICHT bytegleich' in text
sha = hashlib.sha256(path.read_bytes()).hexdigest()
assert path.with_name(path.name + '.sha256').read_text() == sha + '  ' + path.name + '\n'
result = dict(zip=path.name, source_ref=source_ref, bytes=path.stat().st_size,
              files=20, crc=True, sha256=sha, external_sidecar_matches=True,
              internal_hash_list_exact=True, all_actual_gcode_hashes_match=True,
              original_rows=16, original_instances=46, gcode_files=15,
              body_centerlines=151921, outside_centerlines=0,
              physical_nozzle_mm=.3, physical_print_verified=False,
              assembly_verified=False, all_botanicals_complete=False)
Path(output).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
