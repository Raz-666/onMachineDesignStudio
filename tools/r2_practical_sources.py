#!/usr/bin/env python3
"""Pinned supplemental LDraw surfaces for practical printing only.

The pack retains original CC-BY author/license notices. Installation is an
explicit host operation, never an LCD-triggered download or script execution.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import urllib.request
import zipfile
from r2_catalog import CatalogError, CatalogSourceMissing, CatalogMappingUnavailable, atomic, local_root

REVISION='41e660b9b8f09cba9a21b7a7611a6e702abb66d0'
REPOSITORY='sdu07git/BrickLabo'
MEMBER='ressources/brickarchitect_ldraw.zip'
SHA256='0917f6d44b9c603fc7ede0b654223e87a4b15c87210a1bda2ab18a6aed6c487c'
URL='https://api.github.com/repos/'+REPOSITORY+'/contents/'+MEMBER+'?ref='+REVISION
PREFIX='https://library.ldraw.org/library/unofficial/'
MAX_BYTES=8*1024**2
MAX_EXPANDED=32*1024**2


def root():
    base=Path(os.environ.get('R2_PRACTICAL_HOME',local_root()/'practical'))
    return base/'source-packs'/SHA256


def install(archive=None):
    if archive is None:
        request=urllib.request.Request(URL,headers={'Accept':'application/vnd.github.raw+json','User-Agent':'R2-practical-source-setup'})
        with urllib.request.urlopen(request,timeout=120) as stream:raw=stream.read(MAX_BYTES+1)
    else:
        if Path(archive).stat().st_size>MAX_BYTES:raise CatalogError('Quellpaket-Dateibudget')
        raw=Path(archive).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:raise CatalogError('Quellpaket SHA256 stimmt nicht')
    members={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)>1000 or sum(i.file_size for i in infos)>MAX_EXPANDED:raise CatalogError('Quellpaket Groessenbudget')
        for info in infos:
            path=PurePosixPath(info.filename);mode=info.external_attr>>16
            if (str(path)!=info.filename or path.is_absolute() or '..' in path.parts or
                    '\\' in info.filename or info.filename in members or stat.S_ISLNK(mode) or
                    info.file_size>4*1024**2):raise CatalogError('Quellpaket Pfad/Dateibudget')
            if not (re.fullmatch(r'(?:parts|p)/[a-z0-9_./-]+\.dat',info.filename) or
                    re.fullmatch(r'licenses/(?:official|unofficial)/[a-z0-9_]+\.txt',info.filename) or
                    info.filename=='ORIGINES.json'):raise CatalogError('Quellpaket unbekanntes Mitglied')
            data=z.read(info)
            if info.filename.endswith('.dat'):
                text=data.decode('utf-8-sig')
                if '0 !LICENSE Licensed under CC BY' not in text or not re.search(r'^0 Author: .+',text,re.M):
                    raise CatalogError('Quellpaket Autor/Lizenz fehlt')
            members[info.filename]=data
    dest=root();dest.mkdir(parents=True,exist_ok=True)
    for name in list(members)+['receipt.json']:
        if not (dest/name).resolve().is_relative_to(dest.resolve()):raise CatalogError('Quellpaket lokaler Symlink-Pfad')
    for name,data in members.items():atomic(dest/name,data)
    record=dict(schema='r2-practical-source-pack/1',repository=REPOSITORY,revision=REVISION,
        member=MEMBER,sha256=SHA256,url=URL,files={n:hashlib.sha256(d).hexdigest()for n,d in members.items()},
        rights='Original CC BY notices retained per DAT file; not software GPL',geometry_modified=False)
    atomic(dest/'receipt.json',(json.dumps(record,indent=2)+'\n').encode())
    return dest


class SupplementalHTTP:
    """Prefer normal official source; serve pinned local extras as unofficial."""
    def __init__(self,http):
        self.http=http;self.tick=getattr(http,'tick',lambda:None);self.served={};self.files={}
        dest=root()
        if not (dest/'receipt.json').exists():return
        if (dest/'receipt.json').stat().st_size>256*1024:raise CatalogError('Quellpaket Belegbudget')
        record=json.loads((dest/'receipt.json').read_text())
        if record.get('sha256')!=SHA256 or record.get('revision')!=REVISION:raise CatalogError('Quellpaket Beleg ungueltig')
        self.files=record['files']
        if not isinstance(self.files,dict) or len(self.files)>1000 or any(
                not isinstance(name,str) or not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest)
                for name,digest in self.files.items()):raise CatalogError('Quellpaket Beleg ungueltig')

    def json(self,*args,**kwargs):return self.http.json(*args,**kwargs)

    def get(self,url,force=False,missing=False):
        if url.startswith(PREFIX):
            name=url[len(PREFIX):]
            if name in self.files and name.startswith(('parts/','p/')):
                path=(root()/name).resolve()
                if not path.is_relative_to(root().resolve()):raise CatalogError('Quellpaket Pfad ungueltig')
                if path.stat().st_size>4*1024**2:raise CatalogError('Quellpaket Datei zu gross')
                data=path.read_bytes()
                if hashlib.sha256(data).hexdigest()!=self.files[name]:raise CatalogError('Quellpaket Datei geaendert')
                self.served[url]=dict(repository=REPOSITORY,revision=REVISION,archive_sha256=SHA256,member=name)
                return data
        return self.http.get(url,force=force,missing=missing)

    def annotate(self,provenance):
        stale=getattr(self.http,'stale_urls',set())
        for info in provenance.get('dependencies',{}).values():
            if info.get('url') in self.served:info['local_supplemental_source']=self.served[info['url']]
            if info.get('url') in stale:info['cached_during_outage']=True
        # Limit the annotation to this part, not earlier lookups made by the
        # same HTTP session while preparing another row.
        used={info.get('url') for info in provenance.get('dependencies',{}).values()}
        palette=provenance.get('palette_source') or {}
        if isinstance(palette,dict):used.add(palette.get('url'))
        from urllib.parse import quote
        ident=provenance.get('part_num')
        if isinstance(ident,str):used.add('https://rebrickable.com/api/v3/lego/parts/'+quote(ident,safe='')+'/')
        relevant=sorted(url for url in stale if url in used)
        if relevant:provenance['cached_during_outage_urls']=relevant
        return provenance


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--archive',type=Path)
    args=parser.parse_args();print(install(args.archive))


if __name__=='__main__':main()


class ExactIdHTTP:
    """Use an available same-ID LDraw file if catalogue metadata is offline.

    This is a practical same-number lookup, not a verified Rebrickable mapping.
    It never changes the requested ID and still resolves actual LDraw geometry.
    """
    def __init__(self,http):
        self.http=http
        self.tick=getattr(http,'tick',lambda:None)
        self.fallback_ids=[]
        self.fallback_errors=[]
    def get(self,*args,**kwargs):return self.http.get(*args,**kwargs)
    def json(self,url,force=False):
        try:return self.http.json(url,force=force)
        except CatalogError as exc:
            match=re.fullmatch(r'https://rebrickable\.com/api/v3/lego/parts/([a-zA-Z0-9_-]+)/',url)
            message=str(exc)
            from r2_retry_policy import is_remote_unavailable
            if not match or not (message.startswith('Rebrickable key missing') or
                                 message.startswith('Catalogue HTTP 404') or
                                 is_remote_unavailable(exc)):
                raise
            ident=match.group(1)
            self.fallback_ids.append(ident)
            self.fallback_errors.append((ident, message, is_remote_unavailable(exc)))
            return {'external_ids':{'LDraw':[ident]}}

    def resolve_missing(self, start, error):
        """Do not turn an unverified same-number guess into a missing part.

        A successful same-ID source is usable and explicitly labelled. If that
        guess or one of its dependencies is missing, the unavailable catalogue
        could still map the requested part to another actual source. A transient
        metadata failure must retry; a permanent/unconfigured one is an
        unresolved mapping, not a confirmed orderable missing part.
        """
        recent=self.fallback_errors[start:]
        if not recent:
            raise error
        ident,message,transient=recent[0]
        if transient:
            raise CatalogError(message) from error
        raise CatalogMappingUnavailable('Katalogzuordnung fuer %s ungeklaert: %s; '
                           'gleichnamige LDraw-Quelle nicht vollstaendig' % (ident,message)) from error

    def part_mesh(self, loader, row, tick):
        start=len(self.fallback_errors)
        try:
            return loader(self,row,tick)
        except CatalogSourceMissing as exc:
            self.resolve_missing(start,exc)
