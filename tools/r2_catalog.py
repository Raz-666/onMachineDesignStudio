"""Shared catalogue storage/transport. Never imports secrets or starts network on import.

Source adapters use this bounded, paged SQLite store, not a RAM-sized whole
catalogue. All refreshes are transactional; failed refreshes keep the old view.
Downloaded source assets stay local. Outputs are models/BOMs, NEVER print jobs.
"""
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request


class CatalogError(ValueError):
    pass


class CatalogSourceMissing(CatalogError):
    """All supported original-geometry locations were checked and absent."""
    pass


class CatalogMappingUnavailable(CatalogError):
    """No metadata mapping and the same-number candidate could not be used."""
    pass


class CatalogInventoryUnavailable(CatalogError):
    """An explicitly selected set has no known inventory, not a part number."""
    pass


def require_part_inventory(row):
    """Reject the typed unknown-inventory request wherever geometry is read."""
    if row.get('inventory_unavailable') is True:
        number = identifier(row.get('source_set', ''))
        if row.get('part_num') != 'SET-' + number:
            raise CatalogError('Invalid unknown-inventory marker')
        raise CatalogInventoryUnavailable('Set %s: Stueckliste unbekannt; keine Teilezahlen geraten' % number)


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.catalog-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def local_root():
    return Path(os.environ.get('R2_CATALOG_HOME', Path.home() / '.local/share/r2-catalog'))


def settings():
    p = Path(os.environ.get('R2_CATALOG_CONFIG', Path.home() / '.config/r2-catalog/settings.json'))
    if not p.exists():
        return {}
    return json.loads(p.read_text())


def safe_text(value, limit=60):
    return re.sub(r'[^a-zA-Z0-9 ._:+/()-]', '_', str(value))[:limit]


def identifier(value):
    value = str(value)
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', value) or value in ('.', '..'):
        raise CatalogError('Invalid catalogue identifier')
    return value


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise CatalogError('Catalogue redirect refused')


class HTTP:
    HOSTS = {'rebrickable.com', 'library.ldraw.org', 'api.github.com'}

    def __init__(self, root=None, config=None, tick=lambda: None, stale_on_error=False):
        self.stale_on_error = bool(stale_on_error)
        self.root = Path(root or local_root()) / 'http'
        self.config = settings() if config is None else config
        self.tick = tick
        self.last = 0
        self.stale_urls = set()

    def get(self, url, force=False, missing=False):
        parsed = urllib.parse.urlsplit(url)
        if (parsed.scheme != 'https' or parsed.hostname not in self.HOSTS
                or parsed.username or parsed.password or parsed.port not in (None, 443)):
            raise CatalogError('Catalogue URL refused')
        p = self.root / (hashlib.sha256(url.encode()).hexdigest() + '.bin')
        def cached():
            # Never follow a cache symlink or read an unbounded response.
            try:
                import stat
                fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
                with os.fdopen(fd,'rb') as stream:
                    st=os.fstat(stream.fileno())
                    if not stat.S_ISREG(st.st_mode) or st.st_size>32*1024*1024:return None
                    data=stream.read(32*1024*1024+1)
                    if len(data)>32*1024*1024:return None
                    return data,st.st_mtime
            except OSError:return None
        saved=None if force else cached()
        if saved is not None and time.time()-saved[1] < 86400:
            return saved[0]
        def offline_copy():
            if saved is None or not self.stale_on_error:return None
            self.stale_urls.add(url)
            return saved[0]
        headers = {'User-Agent': 'R2-Catalog/26.40'}
        if parsed.hostname == 'rebrickable.com':
            if not parsed.path.startswith('/api/v3/lego/'):
                raise CatalogError('Rebrickable path refused')
            key = os.environ.get('REBRICKABLE_API_KEY') or self.config.get('rebrickable_key')
            if not key:
                raise CatalogError('Rebrickable key missing - run catalogue setup in terminal')
            headers['Authorization'] = 'key ' + key
        # No GitHub credentials copied from gh or forwarded to foreign hosts.
        delay = max(0, 1.05-(time.monotonic()-self.last))
        while delay > 0:
            self.tick()
            time.sleep(min(.1, delay))
            delay = max(0, 1.05-(time.monotonic()-self.last))
        self.tick()
        try:
            self.last = time.monotonic()
            with urllib.request.build_opener(NoRedirect).open(
                    urllib.request.Request(url, headers=headers), timeout=20) as response:
                chunks = []
                size = 0
                while True:
                    self.tick()
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > 32*1024*1024:
                        raise CatalogError('Catalogue response exceeds 32MiB safety limit')
                    chunks.append(chunk)
            data = b''.join(chunks)
        except urllib.error.HTTPError as exc:
            if missing and exc.code == 404:
                return None  # a verified 404 must not be disguised as a cached hit
            if exc.code in (408,425,429) or 500<=exc.code<=599:
                old=offline_copy()
                if old is not None:return old
            raise CatalogError('Catalogue HTTP %d - old cache retained' % exc.code) from None
        except (OSError, urllib.error.URLError):
            old=offline_copy()
            if old is not None:return old
            raise CatalogError('Catalogue network failed - old cache retained') from None
        atomic(p, data)
        return data

    def json(self, url, force=False):
        try:
            return json.loads(self.get(url, force))
        except (UnicodeError, json.JSONDecodeError):
            raise CatalogError('Invalid catalogue JSON') from None

    # GitHub mirror of the LDraw library (same as lego.py's fallback). Only this
    # exact archive URL is allowed; it is downloaded once, reduced to parts/,
    # p/ and LDConfig.ldr, and then read locally. Nothing else is fetched from it.
    MIRROR_URL = 'https://codeload.github.com/gkjohnson/ldraw-parts-library/tar.gz/refs/heads/master'
    MIRROR_MAX_BYTES = 400 * 1024 * 1024
    MIRROR_MEMBER_MAX = 8 * 1024 * 1024

    def _mirror_zip(self):
        return self.root / 'ldraw-mirror' / 'ldraw-mirror.zip'

    def _mirror_build(self):
        import tarfile, zipfile, tempfile
        if getattr(self, '_mirror_error', None):
            raise CatalogError(self._mirror_error)
        target = self._mirror_zip()
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, archive = tempfile.mkstemp(prefix='.ldraw-tgz-', dir=target.parent)
        digest = hashlib.sha256()
        try:
            with os.fdopen(fd, 'wb') as stream:
                req = urllib.request.Request(self.MIRROR_URL, headers={'User-Agent': 'R2-Catalog/26.40'})
                with urllib.request.build_opener(NoRedirect).open(req, timeout=900) as response:
                    size = 0
                    while True:
                        self.tick()
                        chunk = response.read(65536)
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > self.MIRROR_MAX_BYTES:
                            raise CatalogError('LDraw mirror exceeds size limit')
                        digest.update(chunk)
                        stream.write(chunk)
            fd2, zipname = tempfile.mkstemp(prefix='.ldraw-zip-', dir=target.parent)
            os.close(fd2)
            keep = 0
            with tarfile.open(archive, 'r:gz') as tar, zipfile.ZipFile(zipname, 'w', zipfile.ZIP_DEFLATED) as out:
                for member in tar.getmembers():
                    if not member.isfile() or member.size > self.MIRROR_MEMBER_MAX:
                        continue
                    rel = member.name.split('/', 1)[-1] if '/' in member.name else member.name
                    if rel.startswith('complete/ldraw/parts/') or rel.startswith('complete/ldraw/p/'):
                        name = rel[len('complete/ldraw/'):].lower()
                    elif rel == 'complete/ldraw/LDConfig.ldr':
                        name = 'ldconfig.ldr'
                    else:
                        continue
                    data = tar.extractfile(member).read()
                    out.writestr(name, data)
                    keep += 1
            if keep == 0:
                raise CatalogError('LDraw mirror contained no parts')
            os.replace(zipname, target)
            meta = dict(archive_sha256=digest.hexdigest(), url=self.MIRROR_URL, files=keep)
            atomic(target.parent / 'ldraw-mirror.json', json.dumps(meta, sort_keys=True).encode())
        except CatalogError as exc:
            self._mirror_error = str(exc)
            raise
        except (OSError, urllib.error.URLError, tarfile.TarError, zipfile.BadZipFile, ValueError):
            self._mirror_error = 'LDraw mirror unavailable - no substitute exported'
            raise CatalogError(self._mirror_error) from None
        finally:
            with contextlib.suppress(OSError):
                os.remove(archive)
            with contextlib.suppress(OSError, UnboundLocalError):
                os.remove(zipname)

    def mirror_read(self, name):
        """Return bytes of a mirrored LDraw file (lower-case name) or None if absent."""
        import zipfile
        name = name.lower()
        if name != 'ldconfig.ldr' and not name.startswith(('parts/', 'p/')):
            return None
        zpath = self._mirror_zip()
        if not zpath.is_file():
            self._mirror_build()
        with zipfile.ZipFile(zpath) as archive:
            try:
                return archive.read(name)
            except KeyError:
                return None

    def mirror_meta(self):
        try:
            return json.loads((self._mirror_zip().parent / 'ldraw-mirror.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return {}


class Store:
    def __init__(self, root=None):
        self.root = Path(root or local_root())
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.root/'catalog.sqlite', timeout=30)
        self.db.execute('PRAGMA cache_size=-2048')
        self.db.executescript('''
            CREATE TABLE IF NOT EXISTS items(domain TEXT, kind TEXT, id TEXT,
              title TEXT, payload TEXT, PRIMARY KEY(domain,kind,id));
            CREATE TABLE IF NOT EXISTS baskets(domain TEXT, id TEXT, color TEXT,
              quantity INTEGER, payload TEXT, PRIMARY KEY(domain,id,color));
            CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
        ''')

    def close(self):
        self.db.close()

    def put(self, domain, kind, ident, title, payload):
        self.db.execute('INSERT OR REPLACE INTO items VALUES (?,?,?,?,?)',
                        (domain, kind, str(ident), str(title), json.dumps(payload)))

    def page(self, domain, kind, page=0, query=''):
        page = max(0, int(page))
        # Literal search; %/_ from users are not SQL wildcards.
        query = query.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        where = "domain=? AND kind=? AND (title LIKE ? ESCAPE '\\' OR id LIKE ? ESCAPE '\\')"
        args = (domain, kind, '%'+query+'%', '%'+query+'%')
        count = self.db.execute('SELECT count(*) FROM items WHERE '+where, args).fetchone()[0]
        page = min(page, max(0, (count-1)//8))
        rows = self.db.execute('SELECT id,title,payload FROM items WHERE '+where+
                               ' ORDER BY id LIMIT 8 OFFSET ?', args+(page*8,)).fetchall()
        return dict(page=page, total=count, rows=[dict(id=i, title=t, **{'data': json.loads(p)})
                                                for i,t,p in rows])

    def item(self, domain, kind, ident):
        row = self.db.execute('SELECT payload FROM items WHERE domain=? AND kind=? AND id=?',
                              (domain, kind, str(ident))).fetchone()
        if not row:
            raise CatalogError('Catalogue entry missing - refresh/open catalogue first')
        return json.loads(row[0])

    def add(self, domain, ident, color, quantity, payload):
        if domain not in ('bricks','rc') or not 1 <= int(quantity) <= 9999:
            raise CatalogError('Invalid parts-list domain/count')
        with self.db:
            total = self.db.execute('SELECT coalesce(sum(quantity),0) FROM baskets WHERE domain=?',
                                    (domain,)).fetchone()[0]
            if total + int(quantity) > 100000:
                raise CatalogError('Parts list exceeds 100000 parts')
            self.add_uncommitted(domain, ident, color, quantity, payload)

    def add_uncommitted(self, domain, ident, color, quantity, payload):
        # Caller owns transaction + capacity preflight. Preserve membership when
        # the same original part/color is shared by several selected sets.
        old=self.db.execute('SELECT quantity,payload FROM baskets WHERE domain=? AND id=? AND color=?',
                            (domain,str(ident),str(color))).fetchone()
        data=json.loads(old[1]) if old else dict(payload)
        if old and (bool(data.get('inventory_unavailable')) != bool(payload.get('inventory_unavailable')) or
                    (data.get('inventory_unavailable') and data.get('source_set') != payload.get('source_set'))):
            raise CatalogError('Set request marker conflicts with an existing part')
        origins=dict(data.get('contributions',{}))
        source='set:'+payload['source_set'] if payload.get('source_set') else 'catalogue'
        origins[source]=origins.get(source,0)+int(quantity)
        data['contributions']=origins
        if payload.get('inventory_source_status') in ('cached-offline-may-be-outdated', 'bundled-107-may-be-outdated'):
            cached_sets = set(data.get('cached_inventory_sets', []))
            cached_sets.add(payload['source_set'])
            data['cached_inventory_sets'] = sorted(cached_sets)
        self.db.execute('INSERT OR REPLACE INTO baskets VALUES (?,?,?,?,?)',
                        (domain,str(ident),str(color),(old[0] if old else 0)+int(quantity),json.dumps(data)))

    def basket(self, domain):
        return [dict(id=i,color=c,quantity=n,data=json.loads(p)) for i,c,n,p in
                self.db.execute('SELECT id,color,quantity,payload FROM baskets WHERE domain=? ORDER BY id,color',
                                (domain,))]

    def clear(self, domain):
        with self.db:
            self.db.execute('DELETE FROM baskets WHERE domain=?', (domain,))

    def remove_last(self, domain):
        with self.db:
            self.db.execute('DELETE FROM baskets WHERE rowid=(SELECT max(rowid) FROM baskets WHERE domain=?)',
                            (domain,))

    def snapshot(self, domain):
        return json.loads(json.dumps(self.basket(domain)))


def version_dir(root, name):
    parent = Path(root)/name
    parent.mkdir(parents=True, exist_ok=True)
    for n in range(1, 1000000):
        p = parent/('V%02d_%s' % (n, name))
        try:
            p.mkdir()
            return p
        except FileExistsError:
            pass
    raise CatalogError('No free catalogue output version')


def export_models(store, http, domain, basket, output, tick=lambda: None):
    """All-or-nothing model export; no G-code, no auto selection, no mesh substitution."""
    import shutil
    from lego_rebrickable_ldraw_catalog import part_mesh, write_obj
    from rc_modellbau_catalog_builder import asset_bytes, obj_from_asset
    if domain not in ('bricks', 'rc') or not basket:
        raise CatalogError('Parts list empty')
    p = version_dir(output, 'BricksCatalog' if domain == 'bricks' else 'RCModels')
    try:
        manifest = dict(schema='r2-catalog-models/1', domain=domain, parts=basket,
                        geometry_only=True,face_colors_retained=False,textures_retained=False,
                        print_ready=False, assembly_verified=False,
                        warning='Original source surfaces only; slice/orient/support and verify fit separately. BOM is not assembly instructions.')
        for index, row in enumerate(basket):
            tick()
            # One mesh per unique part/color; count remains explicit in BOM.
            target = p/('%04d_%s.obj' % (index+1, safe_text(row['id'],40)))
            if domain == 'bricks':
                mesh, provenance = part_mesh(http, row['data'], tick)
                write_obj(target, mesh)
                row['geometry'] = provenance
            else:
                data = asset_bytes(http, row['data'])
                obj_from_asset(target, data, row['data']['path'])
            row['model'] = target.name
        atomic(p/'manifest.json', (json.dumps(manifest, indent=2)+'\n').encode())
        return [str(f) for f in sorted(p.iterdir())]
    except BaseException:
        shutil.rmtree(p)  # only this newly reserved output, never source/cache/old versions
        raise
