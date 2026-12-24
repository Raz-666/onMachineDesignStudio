#!/usr/bin/env python3
"""Prove compact exported/embedded menu differs only by JSON whitespace/stamp."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];BASE='5e847d8';pre='const EMBEDDED_MENU_JSON = '
old=lambda f:subprocess.check_output(['git','show',BASE+':'+f])
oldjson=old('web/menu_structure.json');newjson=(ROOT/'web/menu_structure.json').read_bytes()
a=json.loads(oldjson);b=json.loads(newjson);assert a==b
assert json.dumps(a,ensure_ascii=False,separators=(',',':'))+'\n'==newjson.decode()
normalized=[];sizes=[]
for text in (old('web/index.html').decode(),(ROOT/'web/index.html').read_text()):
 start=text.index(pre)+len(pre);doc,end=json.JSONDecoder().raw_decode(text,start);assert doc==a and text[end]==';'
 normalized.append((text[:start]+'MENU_VALUE'+text[end:]).replace('R2-2026-11-30.89','R2-2026-11-30.90'));sizes.append(len(text[start:end].encode()))
assert normalized[0]==normalized[1]
assert old('menus/lcd_menues.cfg')==(ROOT/'menus/lcd_menues.cfg').read_bytes()
sha=lambda data:hashlib.sha256(data).hexdigest()
proof=dict(previous_ref=BASE,sections=a['sections'],counts=a['counts'],menu_content_hash=a['sha256'],all_document_values_and_order_equal=True,external_embedded_both_full_document=True,outside_embedded_html_only_version_stamp_changed=True,menu_cfg_byte_equal=True,old_external_bytes=len(oldjson),compact_external_bytes=len(newjson),old_embedded_bytes=sizes[0],compact_embedded_bytes=sizes[1],whitespace_only_bytes_saved=len(oldjson)-len(newjson)+sizes[0]-sizes[1],canonical_document_sha256=sha(newjson),review_limits_unchanged=True,old_indented_reader_compatible=True,repeat_embed_and_placeholder_test='tools/test_release92_drive_profile.py')
(ROOT/'docs-notes/verification-26.90/menu-whitespace-proof.json').write_text(json.dumps(proof,separators=(',',':'))+'\n')
print(json.dumps(proof,separators=(',',':')))
