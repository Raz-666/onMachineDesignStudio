"""Adapted from supplied lego_rebrickable_ldraw_catalog.py; original preserved under imported-26.40.
No import-time prompts/network. See CATALOGUES-26.40 for scope and limitations.
"""
BOTANICALS_SETS = {'10280-1': 'Blumenstrauß', '10281-1': 'Bonsai-Baum', '10289-1': 'Paradiesvogelblume', '10309-1': 'Sukkulenten', '10311-1': 'Orchidee', '10313-1': 'Wildblumenstrauß', '10314-1': 'Trockenblumengesteck', '10328-1': 'Rosenstrauß', '10329-1': 'Mini-Pflanzen', '10342-1': 'Schöner rosafarbener Blumenstrauß', '10343-1': 'Mini-Orchidee', '10344-1': 'Glücksbambus', '10345-1': 'Blumenarrangement', '10347-1': 'Kleiner Sommerstrauß', '10348-1': 'Japanischer Roter Ahorn – Bonsai-Baum', '10349-1': 'Fröhliche Pflanzen', '10368-1': 'Chrysantheme', '10369-1': 'Pflaumenblüte', '10370-1': 'Weihnachtsstern', '10371-1': 'Gemütliche Pflanzen', '10372-1': 'Hibiskus', '10374-1': 'Rosa Rosenstrauß', '11501-1': 'Tulpenstrauß', '11502-1': 'Sonnenblumenstrauß', '11503-1': 'Blumen an der Wand', '11504-1': 'Friedenslilie', '11505-1': 'Waldpilze', '11506-1': 'Schaukelnde Pflanzen', '11509-1': 'Blühender Kaktus', '11510-1': 'Magnolienzweige', '11511-1': 'Seerosen', '11515-1': 'Pfingstrosenstrauß', '11516-1': 'Kirschblütenzweige', '11519-1': 'Wilde Orchidee', '11522-1': 'Pastellfarbiger Blumenstrauß', '30701-1': 'Feldblumen (Polybag)', '40460-1': 'Rosen', '40461-1': 'Tulpen', '40524-1': 'Sonnenblumen', '40646-1': 'Narzissen', '40647-1': 'Lotusblumen', '40683-1': 'Blumenrankgitter', '40725-1': 'Kirschblüten', '40747-1': 'Narzissen', '11508-1': 'Gänseblümchen', '11514-1': 'Kosmeen'}

import math
from pathlib import PurePosixPath
import re
import urllib.parse
from r2_catalog import CatalogError, atomic, identifier

BASE = 'https://rebrickable.com/api/v3/lego/'


def pages(http, endpoint, params=None, force=False):
    url = BASE+endpoint.lstrip('/')
    if params:
        url += '?'+urllib.parse.urlencode(params)
    seen = set()
    for _ in range(20000):
        http.tick()
        if url in seen or not url.startswith(BASE):
            raise CatalogError('Unsafe or repeated catalogue pagination')
        seen.add(url)
        data = http.json(url, force)
        if not isinstance(data, dict) or not isinstance(data.get('results'), list):
            raise CatalogError('Invalid Rebrickable page')
        yield from data['results']
        url = data.get('next')
        if not url:
            return
    raise CatalogError('Catalogue page safety limit reached - no partial refresh published')


def refresh(store, http, force=False):
    # SQLite transaction + bounded page responses. Old snapshot survives errors.
    with store.db:
        store.db.execute("DELETE FROM items WHERE domain='bricks'")
        themes = list(pages(http, 'themes/', {'page_size':1000}, force))
        botanical_ids = {int(t['id']) for t in themes if 'botanical' in str(t.get('name','')).lower()}
        changed = True
        while changed:
            children = {int(t['id']) for t in themes if t.get('parent_id') in botanical_ids}
            changed = bool(children-botanical_ids)
            botanical_ids |= children
        for kind, endpoint, key in [('colors','colors/','id'),('parts','parts/','part_num'),('sets','sets/','set_num')]:
            for row in pages(http, endpoint, {'page_size':1000}, force):
                ident = str(row[key])
                store.put('bricks',kind,ident,row['name'],row)
                if kind == 'sets' and (ident in BOTANICALS_SETS or row.get('theme_id') in botanical_ids):
                    store.put('bricks','botanicals',ident,row['name'],row)
        store.db.execute("INSERT OR REPLACE INTO meta VALUES ('bricks_updated',datetime('now'))")


def inventory(store, http, set_num, force=False):
    set_num = identifier(set_num)
    # Authoritative inventory, not the uploaded adapted flower draft.
    records = list(pages(http, 'sets/'+set_num+'/parts/', {'page_size':1000,'inc_minifig_parts':1}, force))
    if not records:
        raise CatalogError('Set inventory empty')
    with store.db:
        store.db.execute("DELETE FROM items WHERE domain='bricks' AND kind=?", ('inventory-'+set_num,))
        for index,row in enumerate(records):
            p = row['part']; c = row['color']
            ident = '%s:%s:%s:%d' % (p['part_num'], c['id'], row.get('is_spare',False),index)
            store.put('bricks','inventory-'+set_num,ident,p['name'],
                      dict(part_num=p['part_num'], name=p['name'], color_id=c['id'],
                           color_name=c['name'], quantity=int(row['quantity']),
                           is_spare=bool(row.get('is_spare')), source_set=set_num,
                           external_ids=p.get('external_ids',{})))
    return records


def add_set(store, http, set_num, multiplier=1):
    if not 1 <= int(multiplier) <= 100:
        raise CatalogError('Set count must be 1..100')
    inventory(store,http,set_num)
    rows = store.db.execute("SELECT payload FROM items WHERE domain='bricks' AND kind=?",
                            ('inventory-'+identifier(set_num),)).fetchall()
    import json
    # One enclosing transaction: never leave half an inventory in a parts list.
    # Store.add uses a committing context, so apply via savepoint-free preflight.
    payloads = [json.loads(row[0]) for row in rows]
    total = sum(r['quantity']*int(multiplier) for r in payloads if not r['is_spare'])
    current = sum(r['quantity'] for r in store.basket('bricks'))
    if total+current > 100000:
        raise CatalogError('Set inventory exceeds parts-list capacity')
    try:
        store.db.execute('BEGIN')
        for row in payloads:
            if row['is_spare']:
                continue
            store.add_uncommitted('bricks',row['part_num'],row['color_id'],
                                  row['quantity']*int(multiplier),row)
        store.db.commit()
    except BaseException:
        store.db.rollback()
        raise


class LDraw:
    """Resolve type-1 transforms, type-3/4 faces, subparts and primitives.

    Lines/conditional lines are not surfaces. Units .4mm/LDU. No stud/tube
    envelope substitution. Source meshes are NOT guaranteed watertight/printable.
    """
    def __init__(self,http,tick=lambda:None):
        self.http=http; self.tick=tick; self.sources={}; self.mesh=[]; self.texts={}

    def load(self,name,primitive=False):
        name=name.replace('\\','/').lower()
        if (not re.fullmatch(r'[a-z0-9_./-]+\.dat',name)
                or any(p in ('','..','.') for p in name.split('/'))):
            raise CatalogError('Unsafe LDraw reference')
        # References s/... live under parts; 8/... and 48/... under p.
        choices = ['parts/'+name, 'p/'+name]
        if primitive or name.startswith(('48/','8/')):
            choices.reverse()
        for path in choices:
            if path in self.texts:
                return path,self.texts[path]
            data=self.http.get('https://library.ldraw.org/library/official/'+path,missing=True)
            if data is not None:
                import hashlib
                text=data.decode('utf-8-sig',errors='strict')
                self.sources[path]=dict(sha256=hashlib.sha256(data).hexdigest(),
                    url='https://library.ldraw.org/library/official/'+path,
                    notices=[line[2:].strip() for line in text.splitlines() if line.startswith('0 !LICENSE') or line.startswith('0 Author:')])
                self.texts[path]=text
                return path,text
        raise CatalogError('LDraw geometry or dependency missing - no substitute exported')

    def visit(self,name,transform=None,stack=()):
        self.tick()
        path,text=self.load(name)
        if path in stack or len(stack)>48:
            raise CatalogError('LDraw recursive/cyclic dependency refused')
        if transform is None:
            transform=([1.,0.,0.,0.,1.,0.,0.,0.,1.],[0.,0.,0.])
        m,t=transform
        def point(v):
            return [sum(m[i*3+k]*v[k] for k in range(3))+t[i] for i in range(3)]
        for line in text.splitlines():
            self.tick()
            v=line.split()
            if not v or v[0] in ('0','2','5'):
                continue
            if v[0] not in ('1','3','4'):
                raise CatalogError('Unsupported LDraw surface record')
            try:
                if v[0]=='1':
                    if len(v)!=15:
                        raise ValueError()
                    nums=list(map(float,v[2:14]))
                else:
                    if len(v)!=(11 if v[0]=='3' else 14):
                        raise ValueError()
                    nums=list(map(float,v[2:]))
                if not all(math.isfinite(x) and abs(x)<1e7 for x in nums):
                    raise ValueError()
            except ValueError:
                raise CatalogError('Invalid LDraw coordinates') from None
            if v[0]=='1':
                offset=point(nums[:3]); child=nums[3:]
                matrix=[sum(m[i*3+k]*child[k*3+j] for k in range(3)) for i in range(3) for j in range(3)]
                self.visit(v[14],(matrix,offset),stack+(path,))
            else:
                pts=[point(nums[i:i+3]) for i in range(0,len(nums),3)]
                self.mesh.append(pts[:3])
                if v[0]=='4':
                    self.mesh.append([pts[0],pts[2],pts[3]])
                if len(self.mesh)>50000:
                    raise CatalogError('LDraw mesh exceeds Pi safety budget')


def part_mesh(http, row, tick=lambda:None):
    ident=identifier(row['part_num'])
    detail=http.json(BASE+'parts/'+urllib.parse.quote(ident,safe='')+'/')
    names=detail.get('external_ids',{}).get('LDraw',[])
    if isinstance(names,str):
        names=[names]
    if not names:
        # Exact-number lookup only, never silently select a similar shape.
        names=[ident]
    if len(names)!=1:
        raise CatalogError('Ambiguous LDraw mapping - choose explicit verified variant first')
    name=identifier(names[0].removesuffix('.dat'))+'.dat'
    reader=LDraw(http,tick);reader.visit(name)
    if not reader.mesh:
        raise CatalogError('LDraw file has no surface geometry')
    mesh=[[(x*.4,z*.4,-y*.4) for x,y,z in tri] for tri in reader.mesh]
    return mesh,dict(part_num=ident,ldraw=name,dependencies=reader.sources,
                     scale_mm_per_ldu=.4,watertight_verified=False,assembly_verified=False)


def write_obj(path, triangles):
    # No automatic shape repair/rescaling of clutch dimensions.
    text=['# R2 original-source mesh; mm; model only, slice and verify separately']
    for tri in triangles:
        if len(tri)!=3:
            raise CatalogError('Invalid triangle')
        for pt in tri:
            if len(pt)!=3 or not all(math.isfinite(x) for x in pt):
                raise CatalogError('Non-finite mesh')
            text.append('v %.7g %.7g %.7g' % tuple(pt))
    for i in range(len(triangles)):
        text.append('f %d %d %d' % (i*3+1,i*3+2,i*3+3))
    atomic(path,('\n'.join(text)+'\n').encode())
