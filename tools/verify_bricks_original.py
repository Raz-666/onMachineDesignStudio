#!/usr/bin/env python3
"""Optional pinned original-source proof. Requires gh auth and pip install lib3mf.

Not part of printer runtime. No foreign geometry is committed or bundled.
Usage: python tools/verify_bricks_original.py [new-output-directory]
"""
import subprocess,json,base64,hashlib,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lego_rebrickable_ldraw_catalog as lego
from r2_brick_mesh_audit import audit_mesh
from r2_bricks_3mf import write_plate
from r2_plate_layout import pack_rectangles
import lib3mf
REPO='gkjohnson/ldraw-parts-library';REV='1f24cac1821b9a86a5a84cd3a40291aad24679b3'
root=Path(sys.argv[1] if len(sys.argv)>1 else 'releases/original47-verify')
root.mkdir(parents=True,exist_ok=False)
class Mirror:
 def __init__(self):self.requests=[]
 def get(self,url,force=False,missing=False):
  rel=url.removeprefix('https://library.ldraw.org/library/official/')
  assert not rel.startswith('http') and '..' not in rel
  p=root/'source'/rel
  api=f'repos/{REPO}/contents/complete/ldraw/{rel}?ref={REV}'
  proc=subprocess.run(['gh','api',api],capture_output=True,timeout=30)
  if proc.returncode:
   if b'404' in proc.stdout+proc.stderr and missing:return None
   raise RuntimeError('Mirror source fetch failed: '+rel)
  obj=json.loads(proc.stdout);raw=base64.b64decode(obj['content'])
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==obj['sha']
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  self.requests.append(dict(path=rel,url=f'https://github.com/{REPO}/blob/{REV}/complete/ldraw/{rel}',git_blob=obj['sha'],sha256=hashlib.sha256(raw).hexdigest()))
  return raw
h=Mirror();reader=lego.LDraw(h);reader.visit('3001.dat')
mesh=[[(x*.4,z*.4,-y*.4) for x,y,z in t] for t in reader.mesh]
proof=dict(ldraw='3001.dat',mirror_repository=REPO,mirror_commit=REV,
           bfc_orientation_applied=True,bfc_reversed_triangles=reader.bfc_flips,
           double_sided_source_triangles=reader.bfc_double_sided_triangles,
           original_scale_mm_per_ldu=.4,source_access='pinned public GitHub mirror, not a live official-library/Rebrickable acceptance',
           dependencies={path:dict(**s,actual_url=f'https://github.com/{REPO}/blob/{REV}/complete/ldraw/{path}') for path,s in reader.sources.items()})
audit=audit_mesh(mesh);bounds=audit['bounds_mm']
rows=[dict(id='LDraw-3001',color='4',quantity=2,data={},geometry=proof,source_bounds_mm=bounds)]
sizes=[(bounds[1][0]-bounds[0][0]+4,bounds[1][1]-bounds[0][1]+4)]*2
positions=pack_rectangles(sizes,(0,0,220,220));out=root/'Original-3001-2copies.3mf'
if out.exists():raise RuntimeError('proof output exists; do not overwrite')
pack=write_plate(out,rows,[mesh],[dict(row=0,copy=i+1) for i in range(2)],positions)
w=lib3mf.get_wrapper();model=w.CreateModel();rd=model.QueryReader('3mf');rd.ReadFromFile(str(out))
info=dict(schema='r2-original-brick-proof/1',source=proof,source_files=h.requests,
          audit=audit,package=pack,lib3mf=dict(version=w.GetLibraryVersion(),warnings=[rd.GetWarning(i) for i in range(rd.GetWarningCount())],mesh_objects=model.GetMeshObjects().Count(),build_items=model.GetBuildItems().Count()),
          fixed_ldraw_colors=sorted(set(reader.face_colors)),
          print_ready=False,assembly_verified=False,complete_set_verified=False,
          note='Foreign source/3MF are not bundled. Source positions unchanged except exact unit/axis conversion; source BFC orientation applied, no geometry repair.')
(root/'original-3001-source-proof.json').write_text(json.dumps(info,indent=2)+'\n')
print(json.dumps({k:v for k,v in info.items() if k not in ('source','source_files')},indent=2))
