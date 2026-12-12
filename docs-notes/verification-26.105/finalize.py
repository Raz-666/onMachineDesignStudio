"""Freeze only the achieved .105 changed-path results, with every log hash checked."""
from pathlib import Path
import sys,json,hashlib,lzma,re,subprocess
ROOT=Path.cwd();E=ROOT/'docs-notes/verification-26.105';sys.path.insert(0,str(E));from engine_fidelity import verify
verify()
for env in ('default','shapely18'):
    rows=json.loads((E/(env+'-targeted-results.json')).read_text());assert len(rows)==8
    methods=0
    for row in rows:
        raw=lzma.decompress((E/row['log']).read_bytes());assert hashlib.sha256(raw).hexdigest()==row['sha256']
        assert row['exit_code']==0 and raw.rstrip().endswith(b'OK')
        methods+=int(re.search(rb'Ran (\d+) tests? in',raw)[1])
    assert methods==147,(env,methods)
assert b'2085/2085 passed' in lzma.decompress((E/'macro_render_test.py.txt.xz').read_bytes())
assert b'481 checks, 0 FAIL' in lzma.decompress((E/'generator-ui-sweep.txt.xz').read_bytes())
assert b'\nOK\n' in lzma.decompress((E/'compact-menu.txt.xz').read_bytes())
proof=json.loads((E/'golden-stamp-proof.json').read_text());assert proof['cases']==23 and proof['previous_stamp_bytes_and_summaries_equal']
pdfs=json.loads((E/'pdf-stamps.json').read_text());assert len(pdfs)==28
for row in pdfs:assert hashlib.sha256((ROOT/row['file']).read_bytes()).hexdigest()==row['sha256']
assets=json.loads((E/'upload-audit.json').read_text())
for row in assets[:2]:
    assert hashlib.sha256((ROOT/'reference-models/thall72'/row['file'].removesuffix('.png')).read_bytes()).hexdigest()==row['sha256']
    assert row['audit']['boundary_edges']==0 and row['audit']['nonmanifold_edges']==0
assert len(assets[2]['members'])==16 and assets[2]['crc_checked']
d=json.loads((E/'botanicals-dependencies.json').read_text());assert d['dependent_set_count']==20 and d['inventories_available']==48 and d['catalogue_sets']==61
# New source checksums bind selective tests and documents to the actual freeze.
paths=['tools/r2_nozzle.py','tools/r2_blocks_print.py','tools/r2_bricks_gcode.py','tools/r2_extra_generators.py','tools/toolchain_steps.py','tools/r2_part_uploads.py','tools/botanicals_dependencies.py','tools/r2_postproc.py','tools/r2_postproc_next.py','tools/test_release107_nozzle_parts.py','tools/macro_render_test.py','macros/19_bricks.cfg','menus/lcd_menues.cfg','web/menu_structure.json','web/index.html']
(E/'source-file-hashes.json').write_text(json.dumps({p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},indent=2)+'\n')
subprocess.run([sys.executable,'tools/build_review_bundle.py','check'],check=True)
print('Achieved .105 selective qualification, actual source/model/PDF bytes and full log hashes PASS. Full GitHub CI remains separate.',flush=True)
