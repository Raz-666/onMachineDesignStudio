#!/usr/bin/env python3
"""Build two complete REVIEW-only archives; prove compact metadata loses no data.
Run from repository root after source/PDF writers have finished. Archives are
scratch artifacts under releases/apply89, not update packages or Git payload.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2];L=ROOT/'releases/apply89';sys.path.insert(0,str(ROOT/'tools'))
import build_review_bundle as new
oldfile=L/'review-tool-88.py';oldfile.write_bytes(subprocess.check_output(['git','show','867dfd7:tools/build_review_bundle.py']))
spec=importlib.util.spec_from_file_location('review88',oldfile);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
paths=new.source_paths(ROOT);assert paths==old.source_paths(ROOT)
assert new.MAX_BYTES==old.MAX_BYTES==128*1024*1024 and new.MAX_FILES==old.MAX_FILES==10000
receipt=new.check_source_budget(ROOT);a=L/'review-first.zip';b=L/'review-second.zip'
doc=new.build(ROOT,a);new.build(ROOT,b);assert a.read_bytes()==b.read_bytes();assert new.validate(a)==doc
with zipfile.ZipFile(a)as z:
 raw=z.read(new.MANIFEST);pretty=(json.dumps(doc,sort_keys=True,indent=2)+'\n').encode()
 assert json.loads(raw)==json.loads(pretty)==doc
 assert len(raw)==receipt['manifest_bytes']and sum(i.file_size for i in z.infolist())==receipt['total_bytes']
 for path in paths:
  payload=(ROOT/path).read_bytes();assert z.read('source/'+path)==payload
  assert doc['files']['source/'+path]==dict(bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
 assert z.read(new.NOTICE_NAME)==new.NOTICE
proof=dict(captured_before_proof_record_freeze=True,previous_tool_ref='867dfd7',file_selection_equal=True,payload_files=len(paths),payload_bytes=receipt['source_bytes'],canonical_file_hash_map_sha256=hashlib.sha256(new.manifest_bytes(doc['files'])).hexdigest(),indented_manifest_bytes=len(pretty),compact_manifest_bytes=len(raw),whitespace_bytes_saved=len(pretty)-len(raw),same_manifest_schema_and_values=True,all_source_bytes_compared=True,preflight_exact_uncompressed_archive_bytes=True,max_bytes=new.MAX_BYTES,max_files=new.MAX_FILES,limits_unchanged=True,old_indented_reader_compatibility_test='tools/test_release74_review_capacity.py',two_complete_review_archives_byte_identical=True,review_only_not_update=True,archive_sha256=hashlib.sha256(a.read_bytes()).hexdigest())
(ROOT/'docs-notes/verification-26.89/compact-review-proof.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
print(json.dumps(proof,separators=(',',':')))
