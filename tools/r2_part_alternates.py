#!/usr/bin/env python3
"""Optional, pinned catalogue relationships for practical hobby substitutions.

This never supplies geometry. It suggests explicit child -> parent relationships
only; the normal catalogue/mesh pipeline must still load the candidate. An
alternative is NOT a verified original or a fit guarantee. Other relationship
types (including assemblies) are deliberately ignored.

The external dataset is not redistributed here. Install a separately obtained
archive with `python3 tools/r2_part_alternates.py --archive ARCHIVE.zip`, or explicitly
use `--download` at setup. Its exact SHA-256 is checked before use. No download
is made during a job.
"""
import csv
from functools import lru_cache
import hashlib
import io
import os
from pathlib import Path
import re
import stat
import tempfile
import zipfile
from r2_practical_sources import root as source_root

SHA256='246de868f673ae49d58d319bd242e061f336b774503a608ea9b34a3d1735bbe1'
REVISION='41e660b9b8f09cba9a21b7a7611a6e702abb66d0'
REPOSITORY='sdu07git/BrickLabo'
MEMBER='ressources/part_relationships.csv.zip'
URL='https://api.github.com/repos/'+REPOSITORY+'/contents/'+MEMBER+'?ref='+REVISION
MAX_ARCHIVE=1024*1024
MAX_CSV=8*1024*1024
MAX_RESULTS=4
PART=re.compile(r'[A-Za-z0-9_.-]{1,100}\Z')
PRIORITY={'P':0,'M':1,'A':2}


def archive_path():
    return source_root().parent/'part-relationships'/SHA256/'relationships.zip'


def _read_archive(path):
    """Bounded regular-file read, without following or blocking on an entry."""
    fd=os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size>MAX_ARCHIVE:
            raise ValueError('unsafe relationship archive')
        with os.fdopen(fd,'rb',closefd=False) as stream:
            raw=stream.read(MAX_ARCHIVE+1)
        if len(raw)>MAX_ARCHIVE:
            raise ValueError('relationship archive too large')
        return raw
    finally:
        os.close(fd)


def _validated(raw):
    if len(raw)>MAX_ARCHIVE or hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError('relationship archive checksum or size mismatch')
    return _parse(raw)


@lru_cache(maxsize=1)
def _parse(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos=archive.infolist()
        if len(infos)!=1 or infos[0].filename!='part_relationships.csv' or infos[0].file_size>MAX_CSV:
            raise ValueError('invalid relationship archive')
        text=archive.read(infos[0]).decode('utf-8-sig')
    reader=csv.DictReader(io.StringIO(text))
    if reader.fieldnames!=['rel_type','child_part_num','parent_part_num']:
        raise ValueError('invalid relationship fields')
    pairs={}
    for i,row in enumerate(reader):
        if i>=100000:raise ValueError('relationship row limit exceeded')
        kind=row['rel_type']; child=row['child_part_num']; parent=row['parent_part_num']
        if (kind not in PRIORITY or not PART.fullmatch(child or '') or not PART.fullmatch(parent or '')
                or child in ('.','..') or parent in ('.','..') or child==parent):
            continue
        pairs.setdefault(child,set()).add((kind,parent))
    return {key:tuple(sorted(values,key=lambda item:(PRIORITY[item[0]],item[1]))[:MAX_RESULTS])
            for key,values in pairs.items()}


def install(path=None):
    if path is None:
        import urllib.request
        request=urllib.request.Request(URL,headers={'Accept':'application/vnd.github.raw+json','User-Agent':'R2-practical-source-setup'})
        with urllib.request.urlopen(request,timeout=15) as stream:raw=stream.read(MAX_ARCHIVE+1)
    else:
        raw=_read_archive(path)
    _validated(raw)
    dest=archive_path()
    dest.parent.mkdir(parents=True,exist_ok=True)
    # Publish without replacing anything already present, including an entry
    # concurrently created after validation. Identical concurrent installs are
    # idempotent. Temp and target are in the same directory/filesystem.
    fd,temporary=tempfile.mkstemp(prefix='.relationships-',dir=dest.parent)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        try:
            os.link(temporary,dest,follow_symlinks=False)
        except FileExistsError:
            try:
                same=_read_archive(dest)==raw
            except (OSError,ValueError):
                same=False
            if not same:raise ValueError('relationship destination exists and differs')
    finally:
        try:os.unlink(temporary)
        except FileNotFoundError:pass
    return dest


def alternatives(identifier):
    if not isinstance(identifier,str) or not PART.fullmatch(identifier) or identifier in ('.','..'):
        raise ValueError('invalid requested part')
    try:
        raw=_read_archive(archive_path())
        return _validated(raw).get(identifier,())
    except (OSError,ValueError,zipfile.BadZipFile,UnicodeError,csv.Error,KeyError):
        # An optional absent or damaged relationship file must not turn a
        # missing hobby part into a failure of the rest of the job.
        return ()


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--archive',help='previously obtained pinned relationship ZIP')
    group.add_argument('--download',action='store_true',help='fetch the fixed public archive at setup time')
    args=parser.parse_args()
    print('Installed checked relationship data:',install(args.archive))
