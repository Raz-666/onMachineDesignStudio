"""Two full review-only snapshots, exact path selection and all payload bytes."""
from common import *
import sys,subprocess,zipfile
sys.path.insert(0,str(ROOT/'tools'));import build_review_bundle as b
assert b.MAX_BYTES==134217728 and b.MAX_FILES==10000
old=subprocess.check_output(['git','show',BASE+':tools/build_review_bundle.py']);assert old==(ROOT/'tools/build_review_bundle.py').read_bytes()
paths=b.source_paths(ROOT);budget=b.check_source_budget(ROOT);a=L/'review-a.zip';c=L/'review-b.zip'
for p in (a,c):b.build(ROOT,p)
assert a.read_bytes()==c.read_bytes();doc=b.validate(a)
with zipfile.ZipFile(a)as z:
 assert set(z.namelist())=={'source/'+p for p in paths}|{b.MANIFEST,b.NOTICE_NAME}
 for p in paths:assert z.read('source/'+p)==(ROOT/p).read_bytes(),p
 assert sum(i.file_size for i in z.infolist())==budget['total_bytes']
jsonfile('complete-review-proof.json',dict(captured_before_proof_record_freeze=True,previous_tool_ref=BASE,file_selection_and_tool_byte_equal=True,payload_files=len(paths),payload_bytes=budget['source_bytes'],canonical_file_hash_map_sha256=sha(json.dumps(doc['files'],sort_keys=True,separators=(',',':')).encode()),all_source_bytes_compared=True,preflight_exact_uncompressed_archive_bytes=True,max_bytes=b.MAX_BYTES,max_files=b.MAX_FILES,limits_unchanged=True,two_complete_review_archives_byte_identical=True,review_only_not_update=True,archive_sha256=sha(a.read_bytes())))
print('Two complete review archives and all source bytes match; unchanged fixed limits PASS',flush=True)
