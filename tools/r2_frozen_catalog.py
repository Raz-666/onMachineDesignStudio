"""Capture catalogue responses for independently replayable strict plate jobs."""
import base64
import json
from r2_catalog import CatalogError, CatalogSourceMissing

MAX_CAPTURE=64*1024*1024

class Capture:
    def __init__(self, http):
        self.http=http
        self.data={}
        self.tick=getattr(http,'tick',lambda:None)
    def get(self,url,force=False,missing=False):
        key='get:'+url
        if key not in self.data:
            raw=self.http.get(url,force=force,missing=missing)
            self.data[key]=None if raw is None else base64.b64encode(raw).decode('ascii')
        value=self.data[key]
        if value is None:
            if missing:return None
            raise CatalogError('Originalquelle fehlt')
        return base64.b64decode(value,validate=True)
    def json(self,url,force=False):
        key='json:'+url
        if key not in self.data:self.data[key]=self.http.json(url,force=force)
        return self.data[key]
    def serialize(self):
        raw=json.dumps({'schema':'r2-frozen-catalog/1','entries':self.data},ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        if len(raw)>MAX_CAPTURE:raise CatalogError('Originalquelle zu gross fuer Plattenkopie')
        return raw

class Replay:
    def __init__(self,raw,tick=lambda:None):
        if len(raw)>MAX_CAPTURE:raise CatalogError('Originalquelle zu gross')
        record=json.loads(raw)
        if record.get('schema')!='r2-frozen-catalog/1' or not isinstance(record.get('entries'),dict):raise CatalogError('Originalquelle ungueltig')
        self.data=record['entries'];self.tick=tick
        self.stale_urls=record.get('stale_urls',[])
        if not isinstance(self.stale_urls,list) or any(not isinstance(x,str) for x in self.stale_urls):raise CatalogError('Originalquelle Cache-Metadaten ungueltig')
        self.unverified_mapping=record.get('unverified_mapping',[])
        if not isinstance(self.unverified_mapping,list):raise CatalogError('Originalquelle Metadaten ungueltig')
    def get(self,url,force=False,missing=False):
        self.tick();key='get:'+url
        if key not in self.data:raise CatalogError('Originalquelle nicht eingefroren')
        val=self.data[key]
        if val is None:
            if missing:return None
            raise CatalogError('Originalquelle fehlt')
        return base64.b64decode(val,validate=True)
    def json(self,url,force=False):
        self.tick();key='json:'+url
        if key not in self.data:raise CatalogError('Katalogdetail nicht eingefroren')
        return self.data[key]


def capture_part(http,row,settings,tick=lambda:None):
    from lego_rebrickable_ldraw_catalog import part_mesh
    from r2_practical_sources import ExactIdHTTP
    exact=ExactIdHTTP(http)
    capture=Capture(exact)
    start=len(exact.fallback_errors)
    try:
        _,geometry=part_mesh(capture,row['data'],tick)
    except CatalogSourceMissing as exc:
        exact.resolve_missing(start,exc)
    if settings.get('color_mode','OFF')=='MANUAL':
        from r2_ldraw_texture import prepare
        prepare(capture,[dict(row,geometry=geometry)],tick)
    record=json.loads(capture.serialize())
    record['unverified_mapping']=exact.fallback_ids
    stale=getattr(http,'stale_urls',set())
    record['stale_urls']=sorted(url for url in stale if 'get:'+url in capture.data or 'json:'+url in capture.data)
    raw=json.dumps(record,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if len(raw)>MAX_CAPTURE:raise CatalogError('Originalquelle zu gross fuer Plattenkopie')
    return raw
