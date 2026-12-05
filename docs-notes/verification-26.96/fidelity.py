"""Source/UI and lossless historical evidence scope checks; no oracle relaxation."""
from common import *
import subprocess,re,sys
sys.path.insert(0,str(ROOT/'tools'));from restore_evidence_delta import restore
old=lambda f:subprocess.check_output(['git','show',BASE+':'+f])
allowed={'_LIVE_RESET','SET_RETRACTION','_START_RETRACTION','_APPLY_OV_RETRACT','_SET_OV_RETRACT','SET_LIVE_RETRACTION','PARAM_SOURCES','SET_EXTRUDER_DRIVE','SET_UNRETRACT_EXTRA','RELEASE_LIVE_RETRACTION'}
def blocks(s):
 matches=list(re.finditer(r'^\[gcode_macro ([^\]]+)\]',s,re.M));return {m[1]:s[m.start():(matches[i+1].start()if i+1<len(matches)else len(s))].rstrip()for i,m in enumerate(matches)}
f='macros/10_live_tuning.cfg';a=blocks(old(f).decode());b=blocks((ROOT/f).read_text());assert set(b)-set(a)=={'RELEASE_LIVE_RETRACTION'}
for n in a:
 if n not in allowed:assert a[n]==b[n],n
state=old('macros/01_state.cfg').decode().replace('R2-2026-11-30.95','R2-2026-11-30.96').replace('variable_live_retract_on: False','variable_live_retraction: {}     # Per-native-key LIVE pins, RAM until explicit release/restart\nvariable_live_retract_on: False',1);assert state==(ROOT/'macros/01_state.cfg').read_text()
for p in (ROOT/'macros').glob('*.cfg'):
 if p.name not in ('01_state.cfg','10_live_tuning.cfg'):assert p.read_bytes()==old(str(p.relative_to(ROOT)))
menu=(ROOT/'menus/lcd_menues.cfg').read_text();original=old('menus/lcd_menues.cfg').decode();clean=re.sub(r'\[menu __main __live __lmo __lrm __free_[^\]]+\]\n.*?(?=\[menu)', '',menu,flags=re.S);assert clean==original
new=json.loads((ROOT/'web/menu_structure.json').read_text());previous=json.loads(old('web/menu_structure.json'))
def strip(node):
 node=dict(node)
 if 'children'in node:node['children']=[strip(c)for c in node['children']if not c['id'].startswith('__main __live __lmo __lrm __free_')]
 return node
assert strip(new['tree'])==previous['tree'];assert new['sections']==previous['sections']+5
assert new['counts']==dict(previous['counts'],command=previous['counts']['command']+5)
def html(s):
 tag='const EMBEDDED_MENU_JSON = ';i=s.index(tag)+len(tag);doc,n=json.JSONDecoder().raw_decode(s[i:]);return s[:i],doc,s[i+n:]
x=html(old('web/index.html').decode());y=html((ROOT/'web/index.html').read_text());assert x[0].replace('R2-2026-11-30.95','R2-2026-11-30.96')==y[0]and x[2]==y[2]and y[1]==new
rows=[]
for version,name in (('94','macro-first.txt.xz'),('94','native-dual-logs.tar.xz'),('93','native-dual-logs.tar.xz'),('92','native-dual-logs.tar.xz'),('91','native-dual-logs.tar.xz')):
 f='docs-notes/verification-26.'+version+'/'+name;d=ROOT/(f+'.delta.xz');blob=restore(d);assert blob==old(f);ledger='docs-notes/verification-26.'+version+'/SHA256SUMS';assert old(ledger)==(ROOT/ledger).read_bytes();rows.append(dict(original=f,bytes=len(blob),sha256=sha(blob),all_original_xz_bytes_equal_git=True,ledger_unchanged=True))
jsonfile('older-evidence-preservation.json',rows);jsonfile('macro-ui-scope-fidelity.json',dict(previous_ref=BASE,allowed_macros=sorted(allowed),all_other_macros_byte_equal=True,state_only_map_and_stamp=True,old_menu_cfg_and_every_old_tree_node_preserved=True,added_release_commands=5,web_changes_only_embedded_export_and_version=True,original_evidence_files_reconstructed=5))
print('Macro scope, exact old UI plus five release commands, and five original evidence blobs PASS',flush=True)
