"""Prove guard-only source scope and byte-identical unlocked historical bodies."""
from common import *
import subprocess
file='macros/05_materials.cfg';s=(ROOT/file).read_text();old=subprocess.check_output(['git','show',BASE+':'+file],text=True);reconstructed=s
for name in ('SET_MATERIAL','SAVE_MATERIAL_TEMPS'):
 header='[gcode_macro '+name+']'
 def block(text):
  a=text.index(header);b=text.index('\n# -------------------------------------------------------------------------------------',a);return text[a:b]
 new=block(s);original=block(old);prefix,body=new.split('gcode:\n',1);inner=body.split('    {% else %}\n',1)[1].rsplit('    {% endif %}',1)[0];inner=''.join(x[4:]if x.strip()else x for x in inner.splitlines(keepends=True));assert prefix==original.split('gcode:\n',1)[0]and inner.rstrip()==original.split('gcode:\n',1)[1].rstrip();reconstructed=reconstructed.replace(new,original)
assert reconstructed==old
rows=[]
for p in sorted((ROOT/'macros').glob('*.cfg')):
 if p.name=='05_materials.cfg':continue
 raw=p.read_bytes();previous=subprocess.check_output(['git','show',BASE+':'+str(p.relative_to(ROOT))]);normalized=raw.replace(b'R2-2026-11-30.95',b'R2-2026-11-30.94');assert normalized==previous,p;rows.append(dict(file=str(p.relative_to(ROOT)),sha256=sha(raw)))
meta=json.loads((E/'fixture.json').read_text());raw=lzma.decompress((ROOT/meta['file']).read_bytes());a=old.index('[gcode_macro _MATERIALS]');b=old.index('# -------------------------------------------------------------------------------------\n# SHOW_MATERIAL');assert raw==old[a:b].encode()
jsonfile('macro-scope-fidelity.json',dict(previous_ref=BASE,changed_macros=['SET_MATERIAL','SAVE_MATERIAL_TEMPS'],unlocked_bodies_equal_except_indentation=True,entire_other_material_source_byte_equal=True,original_fixture_byte_equal=True,other_macro_sources_equal_except_version_stamp=rows))
print('Only two early guards; all unlocked bodies/other macro bytes preserved PASS',flush=True)
