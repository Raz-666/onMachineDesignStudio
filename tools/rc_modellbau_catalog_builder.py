"""Adapted from supplied rc_modellbau_catalog_builder.py; original preserved under imported-26.40.
No import-time prompts/network. See CATALOGUES-26.40 for scope and limitations.
"""
API_SOURCES = [{'id': 'gh_ardupilot', 'type': 'github_repo_tree', 'manufacturer': 'ArduPilot', 'model': 'Multi-Vehicle (Drone / Heli / Rover)', 'category': 'Drohne / Helikopter / RC', 'owner': 'ArduPilot', 'repo': 'ardupilot', 'branch': 'master'}, {'id': 'gh_memory_halo_4', 'type': 'github_repo_tree', 'manufacturer': 'MemoryDrones', 'model': 'Halo 4 Long Range FPV Frame', 'category': 'Drohne / Frame & 3D-Teile', 'owner': 'MemoryDrones', 'repo': 'Memory-Halo-4-Long-Range-Drone-Frame', 'branch': 'main'}, {'id': 'gh_openracer', 'type': 'github_repo_tree', 'manufacturer': 'OpenRacer', 'model': 'OpenRacer Frame & Canopy', 'category': 'Drohne / Racing Frame', 'owner': 'OpenRacer', 'repo': 'OpenRacer', 'branch': 'main'}, {'id': 'gh_openrc', 'type': 'github_repo_tree', 'manufacturer': 'OpenRC', 'model': 'OpenRC Printable RC Vehicles', 'category': 'RC-Fahrzeug / 3D-Teile', 'owner': 'bryancostanich', 'repo': 'OpenRC', 'branch': 'master'}, {'id': 'gh_pokrion_speed_drone', 'type': 'github_repo_tree', 'manufacturer': 'POKRION', 'model': 'POKRION Micro Speed Quadcopter', 'category': 'Drohne / 3D-Teile & Frame', 'owner': 'pokrc', 'repo': 'POKRION-Speed-Drone', 'branch': 'main'}, {'id': 'gh_rcforge', 'type': 'github_repo_tree', 'manufacturer': 'RCForge', 'model': 'Open-Source RC Aircraft & Quads', 'category': 'Flugzeug / Drohne / VTOL', 'owner': 'adithya-s-k', 'repo': 'RCForge', 'branch': 'main'}]

import base64
import hashlib
from pathlib import PurePosixPath
import re
import struct
import urllib.parse
from r2_catalog import CatalogError

EXTENSIONS=('.obj','.stl','.step','.stp','.3mf','bom.csv','bom.json','bom.xlsx')


def refresh(store,http,force=False):
    # Resolve actual default branch + immutable tree SHA; never trust guessed
    # branches from the uploaded draft or truncate the first 25 candidates.
    with store.db:
        store.db.execute("DELETE FROM items WHERE domain='rc'")
        for source in API_SOURCES:
            base='https://api.github.com/repos/'+source['owner']+'/'+source['repo']
            repo=http.json(base,force)
            ref=http.json(base+'/commits/'+urllib.parse.quote(repo['default_branch'],safe=''),force)
            tree_sha=ref['commit']['tree']['sha']; commit=ref['sha']
            def tree(sha,prefix=''):
                http.tick()
                data=http.json(base+'/git/trees/'+sha+'?recursive=1',force)
                if data.get('truncated'):
                    direct=http.json(base+'/git/trees/'+sha,force)
                    if direct.get('truncated'):
                        raise CatalogError('RC source tree truncated - old snapshot retained')
                    for node in direct['tree']:
                        if node['type']=='tree':
                            yield from tree(node['sha'],prefix+node['path']+'/')
                        else:
                            yield dict(node,path=prefix+node['path'])
                else:
                    for node in data['tree']:
                        yield dict(node,path=prefix+node['path'])
            for node in tree(tree_sha):
                path=node['path']
                if node['type']!='blob' or not path.lower().endswith(EXTENSIONS):
                    continue
                ident=source['id']+'-'+hashlib.sha256(path.encode()).hexdigest()[:20]
                row=dict(id=ident,path=path,blob_sha=node['sha'],source=source,
                         repository=repo['full_name'],commit=commit,
                         license=(repo.get('license') or {}).get('spdx_id','UNKNOWN'),
                         printable_format=path.lower().endswith(('.obj','.stl')),
                         units_verified=False,assembly_verified=False)
                store.put('rc','parts',ident,path,row)
            store.put('rc','sets',source['id'],source['model'],dict(source=source,commit=commit,
                      warning='Repository collection, not a verified complete kit/BOM'))
        store.db.execute("INSERT OR REPLACE INTO meta VALUES ('rc_updated',datetime('now'))")


def asset_bytes(http,row):
    repo=row['repository'];sha=row['blob_sha']
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo) or not re.fullmatch(r'[0-9a-f]{40}',sha):
        raise CatalogError('Invalid RC source identity')
    data=http.json('https://api.github.com/repos/'+repo+'/git/blobs/'+sha)
    if data.get('encoding')!='base64':
        raise CatalogError('Unsupported GitHub asset encoding')
    try:
        raw=base64.b64decode(data['content'].replace('\n',''),validate=True)
    except (ValueError,KeyError):
        raise CatalogError('Invalid GitHub asset') from None
    actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
    if actual!=sha:
        raise CatalogError('RC blob hash mismatch')
    return raw


def obj_from_asset(target,data,name):
    from lego_rebrickable_ldraw_catalog import write_obj
    if name.lower().endswith('.stl'):
        triangles=[]
        if len(data)>=84 and len(data)==84+50*struct.unpack('<I',data[80:84])[0]:
            count=struct.unpack('<I',data[80:84])[0]
            if count>50000:
                raise CatalogError('RC mesh exceeds Pi safety budget')
            for i in range(count):
                values=struct.unpack('<12f',data[84+50*i:132+50*i])[3:]
                triangles.append([values[j:j+3] for j in (0,3,6)])
        else:
            pts=[]
            for line in data.decode('ascii',errors='strict').splitlines():
                v=line.split()
                if v and v[0]=='vertex':
                    if len(v)!=4:
                        raise CatalogError('Invalid STL vertex')
                    pts.append(tuple(map(float,v[1:])))
                    if len(pts)>150000:
                        raise CatalogError('RC mesh exceeds Pi safety budget')
            if len(pts)%3:
                raise CatalogError('Incomplete STL facets')
            triangles=[pts[i:i+3] for i in range(0,len(pts),3)]
        if not triangles:
            raise CatalogError('RC mesh empty')
        write_obj(target,triangles)
    elif name.lower().endswith('.obj'):
        # Re-emit only validated vertices/faces. No mtllib paths/commands.
        import math
        vertices=[];triangles=[]
        for line in data.decode('utf-8-sig').splitlines():
            words=line.split()
            if not words or words[0].startswith('#'):
                continue
            if words[0]=='v':
                if len(words)!=4:
                    raise CatalogError('OBJ requires XYZ vertices')
                pt=tuple(map(float,words[1:]));vertices.append(pt)
                if not all(math.isfinite(v) for v in pt) or len(vertices)>150000:
                    raise CatalogError('OBJ vertex budget/non-finite value')
            elif words[0]=='f':
                indices=[int(v.split('/')[0]) for v in words[1:]]
                if len(indices)<3 or any(v==0 or abs(v)>len(vertices) for v in indices):
                    raise CatalogError('Invalid OBJ face')
                pts=[vertices[v-1 if v>0 else v] for v in indices]
                triangles.extend([[pts[0],pts[j],pts[j+1]] for j in range(1,len(pts)-1)])
                if len(triangles)>50000:
                    raise CatalogError('OBJ triangle budget exceeded')
        if not triangles:
            raise CatalogError('OBJ has no faces')
        write_obj(target,triangles)
    else:
        raise CatalogError('STEP/3MF/BOM requires separate CAD or slicer - not a print mesh')
