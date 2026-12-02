#!/usr/bin/env python3
"""Optional pinned real PLANAR-decal proof; gh + Pillow + lib3mf, no printer.

Usage: python tools/verify_bricks_texture.py [new-output-directory]
Downloaded third-party geometry/images stay in ignored releases/ by default.
No live official-library/Rebrickable or multicolor-print acceptance.
"""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import lib3mf
from r2_catalog_plates import build_plates
import lego_rebrickable_ldraw_catalog as lego

REPO='gkjohnson/ldraw-parts-library'
REV='1f24cac1821b9a86a5a84cd3a40291aad24679b3'
root=Path(sys.argv[1] if len(sys.argv)>1 else 'releases/texture48-verify')
root.mkdir(parents=True,exist_ok=False)


class Mirror:
    def __init__(self):self.requests=[];self.tick=lambda:None;self.cache={}
    def json(self,url,force=False):
        if url!=lego.BASE+'parts/2431pc2/':raise ValueError('Unexpected proof metadata URL')
        return dict(external_ids={'LDraw':['2431pc2']}) # Explicit proof binding, NOT live RB mapping.
    def get(self,url,force=False,missing=False):
        prefix='https://library.ldraw.org/library/official/'
        if not url.startswith(prefix):raise ValueError('Unexpected source host')
        rel=url.removeprefix(prefix)
        if '..' in rel or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789_./-' for c in rel):
            raise ValueError('Unsafe source path')
        if rel in self.cache:return self.cache[rel]
        api=f'repos/{REPO}/contents/complete/ldraw/{rel}?ref={REV}'
        proc=subprocess.run(['gh','api',api],capture_output=True,timeout=30)
        if proc.returncode:
            if b'404' in proc.stdout+proc.stderr and missing:return None
            raise RuntimeError('Pinned source fetch failed: '+rel)
        obj=json.loads(proc.stdout);raw=base64.b64decode(obj['content'])
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==obj['sha']
        p=root/'source'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);self.cache[rel]=raw
        self.requests.append(dict(path=rel,url=f'https://github.com/{REPO}/blob/{REV}/complete/ldraw/{rel}',
            git_blob=obj['sha'],sha256=hashlib.sha256(raw).hexdigest()))
        return raw


h=Mirror()
basket=[dict(id='2431pc2',color='proof-black',quantity=2,
             data=dict(part_num='2431pc2',color_rgb='000000',color_is_trans=False))]
files=build_plates(h,basket,root/'output',(0,0,220,220))
manifest=json.loads(Path(files[-1]).read_text());plate=next(p for p in files if p.endswith('.3mf'))
w=lib3mf.get_wrapper();model=w.CreateModel();reader=model.QueryReader('3mf');reader.ReadFromFile(plate)
warnings=[reader.GetWarning(i) for i in range(reader.GetWarningCount())]
assert warnings==[],warnings
assert model.GetTexture2Ds().Count()==1 and model.GetTexture2DGroups().Count()==1
assert model.GetBuildItems().Count()==2
with zipfile.ZipFile(plate) as z:assert z.testzip() is None
info=dict(schema='r2-original-texture-proof/1',part='2431pc2',mirror_repository=REPO,mirror_commit=REV,
    source_access='Pinned public mirror; file labels itself Unofficial_Part. NOT live official/RB acceptance.',
    backing_rgb='000000',backing_policy='Explicit proof input, not an inferred or live-verified Rebrickable palette color.',
    sources=h.requests,geometry=manifest['parts'][0]['geometry'],surface_audit=manifest['parts'][0]['surface_audit'],
    package=manifest['plates'][0]['model_3mf'],
    lib3mf=dict(version=w.GetLibraryVersion(),warnings=warnings,mesh_objects=model.GetMeshObjects().Count(),
                build_instances=model.GetBuildItems().Count(),texture_images=model.GetTexture2Ds().Count(),
                texture_groups=model.GetTexture2DGroups().Count()),
    print_ready=False,physical_multicolor_material_assignment=False,assembly_verified=False,complete_set_verified=False)
(root/'original-texture-proof.json').write_text(json.dumps(info,indent=2)+'\n')
print(json.dumps({k:v for k,v in info.items() if k not in ('sources','geometry')},indent=2))
