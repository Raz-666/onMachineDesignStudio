"""Adapted from supplied lego_rebrickable_ldraw_catalog.py; original preserved under imported-26.40.
No import-time prompts/network. See CATALOGUES-26.40 for scope and limitations.
"""
BOTANICALS_SETS = {'10280-1': 'Blumenstrauß', '10281-1': 'Bonsai-Baum', '10289-1': 'Paradiesvogelblume', '10309-1': 'Sukkulenten', '10311-1': 'Orchidee', '10313-1': 'Wildblumenstrauß', '10314-1': 'Trockenblumengesteck', '10328-1': 'Rosenstrauß', '10329-1': 'Mini-Pflanzen', '10342-1': 'Schöner rosafarbener Blumenstrauß', '10343-1': 'Mini-Orchidee', '10344-1': 'Glücksbambus', '10345-1': 'Blumenarrangement', '10347-1': 'Kleiner Sommerstrauß', '10348-1': 'Japanischer Roter Ahorn – Bonsai-Baum', '10349-1': 'Fröhliche Pflanzen', '10368-1': 'Chrysantheme', '10369-1': 'Pflaumenblüte', '10370-1': 'Weihnachtsstern', '10371-1': 'Gemütliche Pflanzen', '10372-1': 'Hibiskus', '10374-1': 'Rosa Rosenstrauß', '11501-1': 'Tulpenstrauß', '11502-1': 'Sonnenblumenstrauß', '11503-1': 'Blumen an der Wand', '11504-1': 'Friedenslilie', '11505-1': 'Waldpilze', '11506-1': 'Schaukelnde Pflanzen', '11509-1': 'Blühender Kaktus', '11510-1': 'Magnolienzweige', '11511-1': 'Seerosen', '11515-1': 'Pfingstrosenstrauß', '11516-1': 'Kirschblütenzweige', '11519-1': 'Wilde Orchidee', '11522-1': 'Pastellfarbiger Blumenstrauß', '30701-1': 'Feldblumen (Polybag)', '40460-1': 'Rosen', '40461-1': 'Tulpen', '40524-1': 'Sonnenblumen', '40646-1': 'Narzissen', '40647-1': 'Lotusblumen', '40683-1': 'Blumenrankgitter', '40725-1': 'Kirschblüten', '40747-1': 'Narzissen', '11508-1': 'Gänseblümchen', '11514-1': 'Kosmeen'}

import math
from functools import lru_cache
from pathlib import Path, PurePosixPath
import re
import urllib.parse
from r2_catalog import CatalogError, CatalogSourceMissing, atomic, identifier, require_part_inventory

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


# Zeitnahme = Uhren und Armbanduhren (Rebrickable-Thema "Clocks and Watches").
# Exact name match: "Overwatch" and "Time Cruisers" are different themes.
TIMING_THEME_NAME = 'clocks and watches'


# Formel 1 = Themen "Formula 1 Series 1/2" plus Sets, deren Name "Formula 1" enthaelt
# (z. B. McLaren Formula 1 Team 2022, Formula 1 Racer). "Fire Formula" zaehlt nicht.
FORMULA1_THEME_NAMES = {'formula 1 series 1', 'formula 1 series 2'}
FORMULA1_NAME_MARK = 'formula 1'


def formula1_set(row, theme_ids):
    """True for a set row that belongs to the Formel 1 catalogue."""
    return (int(row.get('theme_id') or -1) in theme_ids
            or FORMULA1_NAME_MARK in str(row.get('name', '')).lower())


def formula1_theme_ids(themes):
    ids = {int(t['id']) for t in themes
           if str(t.get('name', '')).strip().lower() in FORMULA1_THEME_NAMES}
    changed = True
    while changed:
        children = {int(t['id']) for t in themes if t.get('parent_id') in ids} - ids
        changed = bool(children)
        ids |= children
    return ids


def timing_theme_ids(themes):
    """Theme ids of the timing (clocks and watches) theme plus its children."""
    ids = {int(t['id']) for t in themes
           if str(t.get('name', '')).strip().lower() == TIMING_THEME_NAME}
    changed = True
    while changed:
        children = {int(t['id']) for t in themes if t.get('parent_id') in ids} - ids
        changed = bool(children)
        ids |= children
    return ids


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
        timing_ids = timing_theme_ids(themes)
        formula1_ids = formula1_theme_ids(themes)
        for kind, endpoint, key in [('colors','colors/','id'),('parts','parts/','part_num'),('sets','sets/','set_num')]:
            for row in pages(http, endpoint, {'page_size':1000}, force):
                ident = str(row[key])
                store.put('bricks',kind,ident,row['name'],row)
                if kind == 'sets' and (ident in BOTANICALS_SETS or row.get('theme_id') in botanical_ids):
                    store.put('bricks','botanicals',ident,row['name'],row)
                if kind == 'sets' and row.get('theme_id') in timing_ids:
                    store.put('bricks','timing',ident,row['name'],row)
                if kind == 'sets' and formula1_set(row, formula1_ids):
                    store.put('bricks','formula1',ident,row['name'],row)
        store.db.execute("INSERT OR REPLACE INTO meta VALUES ('bricks_updated',datetime('now'))")


@lru_cache(maxsize=1)
def _bundled_botanical_snapshot():
    """Load the retained .107 inventory snapshot, not an invented BOM.

    It is dated and may be incomplete/outdated; no part geometry is bundled.
    Source-file hashes and historical inventory IDs remain in the snapshot.
    """
    import hashlib, json, lzma
    path = Path(__file__).with_name('r2_botanical_inventory_107.json.xz')
    try:
        with path.open('rb') as stream:
            raw = stream.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != \
                'aaf8e67d3bf9c420f4a3374388ca4c65385da3c7cf5da8d3e330a9f4a226a5b5':
            raise ValueError('snapshot hash mismatch')
        decoder = lzma.LZMADecompressor(memlimit=64 * 1024 * 1024)
        text = decoder.decompress(raw, max_length=8 * 1024 * 1024 + 1)
        if not decoder.eof or decoder.unused_data or len(text) > 8 * 1024 * 1024:
            raise ValueError('snapshot exceeds budget')
        data = json.loads(text)
        if not isinstance(data.get('names'), dict) or not isinstance(data.get('requested'), dict):
            raise ValueError('invalid snapshot')
        return data
    except (OSError, ValueError, lzma.LZMAError) as exc:
        raise CatalogError('Botanicals: gespeicherter Inventarsnapshot fehlt oder ist beschaedigt') from exc


def _bundled_botanical_rows(set_num):
    data = _bundled_botanical_snapshot()
    raw_rows = data['requested'].get(set_num, [])
    if not isinstance(raw_rows, list) or len(raw_rows) > 4096:
        raise CatalogError('Botanicals: ungueltiger Inventarsnapshot')
    rows = []
    for row in raw_rows:
        if not isinstance(row, dict) or not isinstance(row.get('data'), dict):
            raise CatalogError('Botanicals: ungueltige Inventarposition')
        ident = identifier(row.get('id', ''))
        color = str(row.get('color', ''))
        qty = row.get('quantity')
        if (str(row['data'].get('part_num', '')) != ident or
                not re.fullmatch(r'[0-9]{1,6}', color) or
                type(qty) is not int or not 1 <= qty <= 100000):
            raise CatalogError('Botanicals: ungueltige Inventarposition')
        item = dict(row['data'])
        item.update(part_num=ident, color_id=color, quantity=qty, is_spare=False,
                    source_set=set_num, inventory_source_status='bundled-107-may-be-outdated')
        item.pop('contributions', None)
        rows.append(item)
    if sum(row['quantity'] for row in rows) > 100000:
        raise CatalogError('Botanicals: Inventar ueberschreitet Mengenbudget')
    return rows


def seed_botanicals(store):
    """Keep known set choices visible offline, without inventing inventories.

    Refreshed catalogue rows always win.  These names are a local index only;
    selecting one still obtains its actual inventory through the normal path.
    """
    import json
    with store.db:
        names = dict(_bundled_botanical_snapshot()['names'])
        names.update(BOTANICALS_SETS)
        for ident, name in names.items():
            identifier(ident)
            payload=dict(set_num=ident, name=name, local_index_only=True)
            store.db.execute('INSERT OR IGNORE INTO items VALUES (?,?,?,?,?)',
                             ('bricks','botanicals',ident,name,json.dumps(payload)))


def inventory(store, http, set_num, force=False):
    set_num = identifier(set_num)
    # Authoritative inventory, not the uploaded adapted flower draft.
    budget={'nodes':0,'rows':0}
    def gather(number,stack=()):
        if number in stack or len(stack)>=8:raise CatalogError('Cyclic/deep set bundle')
        budget['nodes']+=1
        if budget['nodes']>128:raise CatalogError('Set bundle expansion budget')
        found=list(pages(http,'sets/'+number+'/parts/',{'page_size':1000,'inc_minifig_parts':1},force))
        if not found:
            children=list(pages(http,'sets/'+number+'/sets/',{'page_size':1000},force))
            if not children:raise CatalogError('Set inventory empty')
            for child in children:
                count=child['quantity'];child_num=identifier(child['set']['set_num'])
                if type(count)is not int or not 1<=count<=100000:raise CatalogError('Invalid child-set quantity')
                for row in gather(child_num,stack+(number,)):
                    row=dict(row);row['quantity']*=count
                    row['source_inventory_path']=[number]+row.get('source_inventory_path',[child_num])
                    found.append(row)
        budget['rows']+=len(found)
        if budget['rows']>100000 or sum(r['quantity']for r in found)>100000:
            raise CatalogError('Set bundle quantity budget')
        return found
    records=gather(set_num)
    with store.db:
        store.db.execute("DELETE FROM items WHERE domain='bricks' AND kind=?", ('inventory-'+set_num,))
        for index,row in enumerate(records):
            p = row['part']; c = row['color']
            ident = '%s:%s:%s:%d' % (p['part_num'], c['id'], row.get('is_spare',False),index)
            store.put('bricks','inventory-'+set_num,ident,p['name'],
                      dict(part_num=p['part_num'], name=p['name'], color_id=c['id'],
                           color_name=c['name'], color_rgb=c.get('rgb'), color_is_trans=bool(c.get('is_trans',False)), quantity=int(row['quantity']),
                           is_spare=bool(row.get('is_spare')), source_set=set_num,
                           source_inventory_path=row.get('source_inventory_path',[set_num]),
                           external_ids=p.get('external_ids',{})))
    return records


def add_set(store, http, set_num, multiplier=1):
    if not 1 <= int(multiplier) <= 100:
        raise CatalogError('Set count must be 1..100')
    set_num = identifier(set_num)
    cached = False
    bundled = None
    try:
        inventory(store, http, set_num)
    except CatalogError as exc:
        # A successfully stored inventory is committed as one transaction.
        # Permit a labelled snapshot when transport/credentials are unavailable
        # or a set is absent/empty. Never disguise malformed data as fresh.
        from r2_retry_policy import is_remote_unavailable
        unavailable = (is_remote_unavailable(exc) or
                       str(exc).startswith('Rebrickable key missing -') or
                       str(exc).startswith('Catalogue HTTP 404') or
                       str(exc) == 'Set inventory empty')
        has_snapshot = store.db.execute(
            "SELECT 1 FROM items WHERE domain='bricks' AND kind=? LIMIT 1",
            ('inventory-'+set_num,)).fetchone()
        if not unavailable:
            raise
        if not has_snapshot:
            bundled = _bundled_botanical_rows(set_num)
            if not bundled:
                snapshot = _bundled_botanical_snapshot()
                if set_num not in snapshot['requested'] or snapshot['requested'][set_num] != []:
                    raise
                # This is an explicit request marker, not a fictitious part or
                # invented BOM. It remains in the snapshot and every report.
                ident = 'SET-' + set_num
                marker = dict(part_num=ident, source_set=set_num, inventory_unavailable=True,
                              name='Set inventory unknown', color_id='0', quantity=1, is_spare=False)
                store.add('bricks', ident, '0', int(multiplier), marker)
                return {'cached_inventory': False, 'inventory_unknown': True, 'rows': 0}
        cached = True
    rows = store.db.execute("SELECT payload FROM items WHERE domain='bricks' AND kind=?",
                            ('inventory-'+set_num,)).fetchall()
    import json
    # One enclosing transaction: never leave half an inventory in a parts list.
    # Store.add uses a committing context, so apply via savepoint-free preflight.
    payloads = bundled if bundled is not None else [json.loads(row[0]) for row in rows]
    if cached and bundled is None:
        for row in payloads:
            row['inventory_source_status'] = 'cached-offline-may-be-outdated'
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
    return {'cached_inventory': cached, 'rows': len(payloads)}


class LDraw:
    """Resolve type-1 transforms, type-3/4 faces, subparts and primitives.

    Lines/conditional lines are not surfaces. Units .4mm/LDU. No stud/tube
    envelope substitution. Source meshes are NOT guaranteed watertight/printable.
    """
    def __init__(self,http,tick=lambda:None):
        self.http=http; self.tick=tick; self.sources={}; self.mesh=[]; self.face_colors=[]; self.texts={}; self.texture_mapping_present=False; self.custom_palette_present=False; self.bfc_double_sided_triangles=0; self.bfc_flips=0; self.texture_faces=[]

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
        # An original can be on the Parts Tracker before the official pack.
        # Never substitute another part ID, and retain the actual source tier.
        unreachable=False
        for tier in ('official','unofficial'):
            for path in choices:
                url='https://library.ldraw.org/library/'+tier+'/'+path
                try:
                    data=self.http.get(url,missing=True)
                except CatalogError:
                    unreachable=True
                    continue
                if data is not None:
                    return self._accept(path,data,url,tier)
        # library.ldraw.org unreachable or the part is not there: use the GitHub
        # mirror of the same LDraw library (CC BY 4.0), recorded as its own source.
        mirror=getattr(self.http,'mirror_read',None)
        if mirror is not None:
            for path in choices:
                try:
                    data=mirror(path)
                except CatalogError:
                    unreachable=True
                    break
                if data is not None:
                    return self._accept(path,data,'mirror:'+path,'github-mirror')
        if unreachable:
            raise CatalogError('LDraw source unreachable and mirror has no copy - no substitute exported')
        raise CatalogSourceMissing('LDraw geometry or dependency missing - no substitute exported')

    def _accept(self,path,data,url,tier):
        import hashlib
        text=data.decode('utf-8-sig',errors='strict')
        meta={}
        if tier=='github-mirror':
            meta=dict(archive=getattr(self.http,'mirror_meta',lambda:{})())
        self.sources[path]=dict(sha256=hashlib.sha256(data).hexdigest(),url=url,library=tier,
            notices=[line[2:].strip() for line in text.splitlines() if line.startswith('0 !LICENSE') or line.startswith('0 Author:')],**meta)
        self.texts[path]=text
        return path,text

    def visit(self,name,transform=None,stack=(),color='16',inverted=False,texture=None):
        self.tick()
        path,text=self.load(name)
        if path in stack or len(stack)>48:
            raise CatalogError('LDraw recursive/cyclic dependency refused')
        if transform is None:
            transform=([1.,0.,0.,0.,1.,0.,0.,0.,1.],[0.,0.,0.])
        m,t=transform
        determinant=(m[0]*(m[4]*m[8]-m[5]*m[7])-m[1]*(m[3]*m[8]-m[5]*m[6])+m[2]*(m[3]*m[7]-m[4]*m[6]))
        if not math.isfinite(determinant) or abs(determinant)<1e-15:
            raise CatalogError('Singular LDraw transform')
        ccw=True;certified=False;cull=True;invert_next=False
        def point(v):
            return [sum(m[i*3+k]*v[k] for k in range(3))+t[i] for i in range(3)]
        from r2_ldraw_texture import planar,uv
        active=texture;local_block=False;next_only=False;fallback=False;block_faces=0
        for line in text.splitlines():
            self.tick()
            v=line.split()
            if v[:2]==['0','!TEXMAP']:
                self.texture_mapping_present=True
                command=v[2] if len(v)>2 else ''
                if command in ('START','NEXT'):
                    if local_block or next_only:raise CatalogError('Nested local TEXMAP block')
                    active=planar(v,point,path,base=self.sources[path]['url'][:-len(path)]);local_block=command=='START';next_only=command=='NEXT'
                    block_faces=0;fallback=False
                elif command=='FALLBACK' and len(v)==3 and local_block and not fallback:
                    if block_faces==0:raise CatalogError('TEXMAP primary geometry missing')
                    fallback=True
                elif command=='END' and len(v)==3 and local_block:
                    if block_faces==0:raise CatalogError('TEXMAP primary geometry missing')
                    active=texture;local_block=False;fallback=False
                else:raise CatalogError('Malformed TEXMAP block')
                continue
            if fallback:continue
            if v[:2]==['0','!:']:
                if not active:raise CatalogError('TEXMAP protected geometry without mapping')
                v=v[2:]
                if not v or v[0] not in ('1','3','4'):raise CatalogError('Unsupported TEXMAP protected record')
            if v[:2]==['0','!COLOUR']:self.custom_palette_present=True
            if v[:2]==['0','BFC']:
                for token in v[2:]:
                    if token in ('CERTIFY','NOCERTIFY'):certified=token=='CERTIFY';ccw=True
                    elif token in ('CW','CCW'):ccw=token=='CCW'
                    elif token=='INVERTNEXT':invert_next=True
                    elif token in ('CLIP','NOCLIP'):cull=token=='CLIP'
            if not v or v[0] in ('0','2','5'):
                continue
            if len(v)<2 or not re.fullmatch(r'(?:[0-9]+|0[xX][23][0-9a-fA-F]{6})',v[1]):
                raise CatalogError('Invalid LDraw face color')
            face_color=color if v[1]=='16' else v[1]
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
                before=len(self.mesh)
                self.visit(v[14],(matrix,offset),stack+(path,),face_color,inverted ^ invert_next,active)
                if active:block_faces+=len(self.mesh)-before
                invert_next=False
                if next_only:active=texture;next_only=False
            else:
                if invert_next:raise CatalogError('BFC INVERTNEXT without following subfile')
                pts=[point(nums[i:i+3]) for i in range(0,len(nums),3)]
                flip=(not ccw) ^ inverted ^ (determinant<0)
                # Follow source BFC semantics, not a guessed mesh repair.
                tris=[pts[:3]]+([[pts[0],pts[2],pts[3]]] if v[0]=='4' else [])
                if flip:self.bfc_flips+=len(tris)
                if not certified or not cull:self.bfc_double_sided_triangles+=len(tris)
                for tri in tris:
                    tri=list(reversed(tri)) if flip else tri
                    if active:
                        self.texture_faces.append(dict(triangle=len(self.mesh),url=active['url'],
                            declared_in=active['declared_in'],color=face_color,uv=[uv(active,p) for p in tri]))
                        block_faces+=1
                    self.mesh.append(tri)
                    self.face_colors.append(face_color)
                if next_only:active=texture;next_only=False
                if len(self.mesh)>50000:
                    raise CatalogError('LDraw mesh exceeds Pi safety budget')
        if invert_next:raise CatalogError('Dangling BFC INVERTNEXT')
        if local_block or next_only:raise CatalogError('Unterminated TEXMAP block')


def part_mesh(http, row, tick=lambda:None):
    require_part_inventory(row)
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
    runs=[]
    for index,code in enumerate(reader.face_colors):
        if runs and runs[-1]['ldraw_color']==code:runs[-1]['count']+=1
        else:runs.append(dict(start=index,count=1,ldraw_color=code))
    if reader.custom_palette_present:
        raise CatalogError('Scoped LDraw custom palette needs explicit material resolver - no guessed color')
    fixed=set(reader.face_colors)-{'16'}
    palette={}
    palette_source=None
    if any(re.fullmatch(r'[0-9]+',code) for code in fixed):
        import hashlib
        url='https://library.ldraw.org/library/official/LDConfig.ldr'
        try:
            raw=http.get(url)
            palette_source=dict(url=url,sha256=hashlib.sha256(raw).hexdigest())
        except CatalogError:
            # Same colour table from the GitHub mirror when library.ldraw.org is unreachable.
            mirror=getattr(http,'mirror_read',None)
            raw=mirror('LDConfig.ldr') if mirror is not None else None
            if raw is None:
                raise
            palette_source=dict(url='mirror:LDConfig.ldr',sha256=hashlib.sha256(raw).hexdigest(),library='github-mirror',
                archive=getattr(http,'mirror_meta',lambda:{})())
        for line in raw.decode('utf-8-sig').splitlines():
            match=re.match(r'^0\s+!COLOUR\s+.+?\s+CODE\s+([0-9]+)\s+VALUE\s+(#?[0-9a-fA-F]{6})\b(.*)',line)
            if match:
                alpha=re.search(r'\bALPHA\s+([0-9]+)\b',match[3])
                opacity=int(alpha[1]) if alpha else 255
                if not 0<=opacity<=255:raise CatalogError('Invalid LDraw alpha')
                palette[match[1]]='#'+match[2].lstrip('#').upper()+('%02X'%opacity)
    for code in fixed:
        if re.fullmatch(r'0[xX]2[0-9a-fA-F]{6}',code):
            palette[code]='#'+code[3:].upper()+'FF'
        if code not in palette:raise CatalogError('LDraw fixed face color unresolved - no recoloring')
    palette={code:palette[code] for code in sorted(fixed)}
    return mesh,dict(part_num=ident,ldraw=name,dependencies=reader.sources,
                     unofficial_dependencies=sorted(p for p,d in reader.sources.items() if d['library']=='unofficial'),
                     scale_mm_per_ldu=.4,watertight_verified=False,assembly_verified=False,
                     face_color_runs=runs,fixed_face_palette=palette,palette_source=palette_source,
                     texture_mapping_present=reader.texture_mapping_present,
                     texture_mapping_supported=True,texture_faces=reader.texture_faces,
                     bfc_orientation_applied=True,bfc_reversed_triangles=reader.bfc_flips,
                     double_sided_source_triangles=reader.bfc_double_sided_triangles)



def write_obj(path, triangles):
    # No automatic shape repair/rescaling of clutch dimensions.
    text=['# R2 original-source mesh; mm; geometry-only fallback, no face colors/textures; slice and verify separately']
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
