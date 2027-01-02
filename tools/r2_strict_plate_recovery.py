"""Recover a strict plate atomically published inside its own durable job folder."""
import hashlib
import errno
import json
import os
import re
import shutil
import stat


def owned_root(root, payload):
    plan=payload.get('plan'); number=payload.get('number'); jid=payload.get('job_id')
    if (not re.fullmatch(r'Teileplan-[0-9a-f]{32}',str(plan)) or
        not re.fullmatch(r'[0-9a-f]{32}',str(jid)) or type(number) is not int or number<1):
        raise ValueError('invalid owned strict plate identity')
    parts=[os.path.join(root,'Bricks'),os.path.join(root,'Bricks',plan)]
    for part in parts:
        if os.path.islink(part) or not os.path.isdir(part):raise ValueError('unsafe strict plan directory')
    path=os.path.join(parts[-1],'Platte-%05d'%number)
    if os.path.islink(path):raise ValueError('unsafe strict plate directory')
    os.makedirs(path,exist_ok=True)
    if not os.path.isdir(path):raise ValueError('invalid strict plate directory')
    return path


def recover(root, payload, tick=lambda:None):
    """Return completed paths only from the exclusive, atomically renamed output.

    An invalid or ambiguous published directory is never replaced or silently
    regenerated. Private incomplete build directories do not count as output.
    """
    owned=owned_root(root,payload)
    # R30: the flat layout (owned/OriginalGcode-Vnnnn) is read first; the older nested
    # layout (owned/Bricks/OriginalGcode-Vnnnn) is still recovered so an interrupted
    # job from before this change is neither lost nor generated twice.
    choices=[]
    for base in (owned,os.path.join(owned,'Bricks')):
        if not os.path.lexists(base):continue
        if os.path.islink(base) or not os.path.isdir(base):raise ValueError('unsafe strict output root')
        choices+=_scan_strict_bases(base)
    if not choices:return None
    if len(choices)!=1:raise ValueError('ambiguous strict plate outputs')
    return _read_strict_receipt(choices[0],root,payload,tick)


def _scan_strict_bases(base):
    choices=[]
    for entry in os.scandir(base):
        # These are exclusively private staging directories in this one job's
        # root. A crashed producer could not run its normal finally cleanup.
        if re.fullmatch(r'\.original-gcode-[A-Za-z0-9_-]+',entry.name) and entry.is_dir(follow_symlinks=False):
            try:shutil.rmtree(entry.path)
            except OSError as exc:print('[Bricks] leftover staging retained: %s'%exc,flush=True)
            continue
        if re.fullmatch(r'OriginalGcode-V[0-9]+',entry.name):
            if entry.is_symlink() or not entry.is_dir(follow_symlinks=False):
                raise ValueError('unsafe strict output')
            choices.append(entry.path)
    return choices


def _read_strict_receipt(folder, root, payload, tick):
    manifest=os.path.join(folder,'manifest.json')
    try:
        fd=os.open(manifest,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    except OSError as exc:
        if exc.errno in (errno.ENOENT,errno.ELOOP):raise ValueError('invalid strict plate receipt') from exc
        raise
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>16*1024*1024:
            raise ValueError('invalid strict plate receipt')
        raw=stream.read(16*1024*1024+1)
        after=os.fstat(stream.fileno())
        identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        if (len(raw)!=before.st_size or len(raw)>16*1024*1024 or identity(before)!=identity(after) or
                identity(os.stat(manifest,follow_symlinks=False))!=identity(before)):
            raise ValueError('strict plate receipt changed during recovery')
    doc=json.loads(raw)
    if not isinstance(doc,dict):raise ValueError('invalid strict plate receipt')
    records=doc.get('plates')
    if not isinstance(records,list) or not 1<=len(records)<=10000:raise ValueError('strict plate receipt has no plates')
    result=[];seen=set()
    from r2_job_service import validate_job_output
    for record in records:
        tick()
        if not isinstance(record,dict):raise ValueError('invalid strict plate output record')
        name=record.get('file');expected=record.get('gcode_sha256')
        if not isinstance(name,str) or not re.fullmatch(r'V[0-9]+_Bricks_C[0-9]+_P[0-9]+\.gcode',name) or not re.fullmatch(r'[0-9a-f]{64}',str(expected)):
            raise ValueError('invalid strict plate output record')
        if name in seen:raise ValueError('duplicate strict plate output')
        seen.add(name)
        path=os.path.join(folder,name)
        try:
            fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
        except OSError as exc:
            if exc.errno in (errno.ENOENT,errno.ELOOP):
                raise ValueError('strict plate output missing or unsafe') from exc
            raise
        digest=hashlib.sha256()
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):raise ValueError('strict plate output missing')
            remaining=before.st_size
            while remaining:
                block=stream.read(min(1024*1024,remaining))
                if not block:break
                tick();digest.update(block);remaining-=len(block)
            after=os.fstat(stream.fileno())
            identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
            if (remaining or identity(before)!=identity(after) or
                    identity(os.stat(path,follow_symlinks=False))!=identity(before)):
                raise ValueError('strict plate output changed during recovery')
        if digest.hexdigest()!=expected or not validate_job_output(path,root_dir=root)['ok']:
            raise ValueError('strict plate output differs from receipt')
        preview=record.get('preview_file');preview_hash=record.get('preview_sha256')
        if preview is not None or preview_hash is not None:
            if preview != name+'.png.gcode' or not re.fullmatch(r'[0-9a-f]{64}',str(preview_hash)):
                raise ValueError('invalid strict plate preview receipt')
            preview_path=os.path.join(folder,preview)
            from r2_preview_data import is_preview
            if not is_preview(preview_path):raise ValueError('strict plate preview missing or unsafe')
            pd=hashlib.sha256()
            fd=os.open(preview_path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
            with os.fdopen(fd,'rb') as stream:
                before=os.fstat(stream.fileno())
                if not stat.S_ISREG(before.st_mode):raise ValueError('strict plate preview missing or unsafe')
                for block in iter(lambda:stream.read(1024*1024),b''):
                    tick();pd.update(block)
                after=os.fstat(stream.fileno())
                identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
                if identity(before)!=identity(after) or identity(os.stat(preview_path,follow_symlinks=False))!=identity(before):
                    raise ValueError('strict plate preview changed during recovery')
            if pd.hexdigest()!=preview_hash:raise ValueError('strict plate preview differs from receipt')
        result.append(path)
    return result+[manifest]
