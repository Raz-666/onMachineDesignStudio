"""Crash-recoverable publication of final durable generator output groups.

The private spool belongs to a single queue id. Its manifest is persisted before
any public hard link, so replay can complete a partially linked group without
re-running a generator or overwriting an unrelated file.
"""
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile


def _fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
    try:os.fsync(fd)
    finally:os.close(fd)


def _paths(root,jid,create=False):
    if not re.fullmatch(r'[0-9a-f]{32}',str(jid)):raise ValueError('invalid output job id')
    root=os.path.abspath(root);base=os.path.join(root,'.r2-output-jobs');job=os.path.join(base,jid)
    if create:
        if os.path.islink(base):raise ValueError('unsafe output spool')
        os.makedirs(base,mode=0o700,exist_ok=True)
        if not os.path.isdir(base):raise ValueError('invalid output spool')
        if os.path.islink(job):raise ValueError('unsafe output spool')
        try:
            os.mkdir(job,0o700)
            fd=os.open(os.path.join(job,'.r2-owned-output'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600)
            with os.fdopen(fd,'w') as marker:marker.write(jid+'\n');marker.flush();os.fsync(marker.fileno())
            _fsync_dir(job)
        except FileExistsError:
            pass
        _fsync_dir(root);_fsync_dir(base)
    for path in (base,job):
        if os.path.islink(path):raise ValueError('unsafe output spool')
    if os.path.isdir(job):
        marker=os.path.join(job,'.r2-owned-output')
        if os.path.islink(marker):raise ValueError('unsafe output marker')
        if not os.path.isfile(marker):
            # Power loss may occur between mkdir and writing the marker. An
            # empty directory has no outputs or user data to preserve.
            if not os.listdir(job):
                os.rmdir(job)
                if create:return _paths(root,jid,create=True)
                return root,base,job
            raise ValueError('unmarked output spool')
        with open(marker,encoding='ascii') as stream:
            if stream.read(40)!=jid+'\n':raise ValueError('invalid output spool marker')
    return root,base,job


def _target(root,rel):
    if not isinstance(rel,str) or not rel or os.path.isabs(rel):raise ValueError('invalid output path')
    parts=rel.split('/')
    if any(p in ('','.','..') for p in parts) or parts[0]=='.r2-output-jobs':raise ValueError('invalid output path')
    path=os.path.join(root,*parts)
    for i in range(1,len(parts)):
        p=os.path.join(root,*parts[:i])
        if os.path.islink(p) or not os.path.isdir(p):raise ValueError('unsafe output directory')
    return path


def _save(job,doc):
    fd,tmp=tempfile.mkstemp(prefix='.receipt-',dir=job)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as stream:
            json.dump(doc,stream,ensure_ascii=True,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,os.path.join(job,'receipt.json'));_fsync_dir(job)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def _read(root,jid):
    root,base,job=_paths(root,jid)
    receipt=os.path.join(job,'receipt.json')
    if not os.path.lexists(receipt):return None
    if not os.path.isdir(job) or os.path.islink(receipt):raise ValueError('unsafe output receipt')
    # Nonblocking open lets fstat reject FIFOs before any read can wait.
    fd=os.open(receipt,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>1024*1024:
            raise ValueError('unsafe output receipt')
        raw=stream.read(1024*1024+1)
        after=os.fstat(stream.fileno())
        identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        if (len(raw)!=before.st_size or identity(before)!=identity(after) or
                identity(os.stat(receipt,follow_symlinks=False))!=identity(before)):
            raise ValueError('output receipt changed while reading')
    doc=json.loads(raw)
    if not isinstance(doc,dict) or doc.get('schema')!='r2-durable-output/1' or doc.get('job_id')!=jid:raise ValueError('invalid output receipt')
    rows=doc.get('files')
    if not isinstance(rows,list) or not 1<=len(rows)<=512:raise ValueError('invalid output group')
    seen=set()
    for i,row in enumerate(rows):
        if not isinstance(row,dict) or row.get('spool')!='%04d.dat'%i or not re.fullmatch(r'[0-9a-f]{64}',str(row.get('sha256'))):raise ValueError('invalid output spool record')
        path=os.path.join(job,row['spool']);st=os.lstat(path)
        if not stat.S_ISREG(st.st_mode):raise ValueError('unsafe output spool file')
        target=_target(root,row.get('target'))
        if target in seen:raise ValueError('duplicate output target')
        seen.add(target)
    return root,job,doc


def publish(root,jid,pairs,tick=None):
    root,base,job=_paths(root,jid,create=True)
    existing=_read(root,jid)
    if existing is not None:return recover(root,jid,tick)
    # Validate the whole proposed group before creating an immutable receipt.
    # A duplicate target otherwise commits a receipt that can never replay.
    from itertools import islice
    pairs=list(islice(pairs,513))
    if not 1<=len(pairs)<=512:raise ValueError('invalid output group size')
    seen=set()
    for src,target in pairs:
        rel=os.path.relpath(os.path.abspath(target),root).replace(os.sep,'/')
        canonical=_target(root,rel)
        if canonical in seen:raise ValueError('duplicate output target')
        seen.add(canonical)
    # A crash before the receipt was committed left no public links.
    for name in os.listdir(job):
        if name=='.r2-owned-output':continue
        path=os.path.join(job,name)
        if os.path.islink(path) or not os.path.isfile(path):raise ValueError('unsafe incomplete output spool')
        os.unlink(path)
    rows=[]
    for i,(src,target) in enumerate(pairs):
        if i>=512:raise ValueError('output group too large')
        if tick:tick()
        rel=os.path.relpath(os.path.abspath(target),root).replace(os.sep,'/')
        _target(root,rel)
        path=os.path.join(job,'%04d.dat'%i);h=hashlib.sha256()
        fd=os.open(src,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
        with os.fdopen(fd,'rb') as inp,open(path,'xb') as out:
            before=os.fstat(inp.fileno())
            if not stat.S_ISREG(before.st_mode):raise ValueError('invalid staged output')
            remaining=before.st_size
            while remaining:
                block=inp.read(min(1024*1024,remaining))
                if not block:break
                if tick:tick()
                out.write(block);h.update(block);remaining-=len(block)
            after=os.fstat(inp.fileno())
            identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
            if (remaining or identity(after)!=identity(before) or
                    identity(os.stat(src,follow_symlinks=False))!=identity(before)):
                raise ValueError('staged output changed while copying')
            out.flush();os.fsync(out.fileno())
        rows.append(dict(spool='%04d.dat'%i,target=rel,sha256=h.hexdigest()))
    if not rows:raise ValueError('empty output group')
    _save(job,dict(schema='r2-durable-output/1',job_id=jid,files=rows))
    return recover(root,jid,tick)


def _next_group_targets(root, rows):
    """Advance a whole collision group, keeping PNG sidecars beside their owner.

    The sidecar is recognised only when its exact owner is in this receipt and
    its private spool carries our PNG marker. An unrelated .png.gcode output is
    treated as an ordinary G-code filename, never adopted by name alone.
    """
    from r2_output_names import b_suffix
    targets = {row['target'] for row in rows}
    def bump(target):
        name = os.path.basename(target)
        if name.lower().endswith('.obj.gcode'):
            stem = name[:-len('.obj.gcode')]
            name = b_suffix(stem + '.gcode')[:-6] + '.obj.gcode'
        elif name.lower().endswith('.gcode'):
            name = b_suffix(name)
        else:
            raise ValueError('unsupported durable output suffix')
        return os.path.join(os.path.dirname(target), name).replace(os.sep, '/')
    # is_preview_at checks a suffix, so inspect the receipt's original target
    # while reading the owned spool's bytes without trusting a user filename.
    from r2_preview_data import PNG_SIGNATURE, png_marker
    for row in rows:
        target = row['target']
        owner = target[:-len('.png.gcode')] if target.lower().endswith('.png.gcode') else ''
        is_sidecar = False
        if owner in targets:
            spool = os.path.join(root, row['spool'])
            fd=os.open(spool,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
            with os.fdopen(fd,'rb') as stream:
                before=os.fstat(stream.fileno())
                if not stat.S_ISREG(before.st_mode):raise ValueError('unsafe output spool file')
                head=stream.read(33 + len(png_marker()))
                after=os.fstat(stream.fileno())
                identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
                if (identity(before)!=identity(after) or
                        identity(os.stat(spool,follow_symlinks=False))!=identity(before)):
                    raise ValueError('output spool changed while reading preview marker')
            is_sidecar = head.startswith(PNG_SIGNATURE) and head[12:16] == b'IHDR' and head[33:] == png_marker()
        row['target'] = bump(owner) + '.png.gcode' if is_sidecar else bump(target)
    if len({row['target'] for row in rows}) != len(rows):
        raise ValueError('duplicate collision targets')


def recover(root,jid,tick=None):
    record=_read(root,jid)
    if record is None:return None
    root,job,doc=record
    from r2_output_names import b_suffix
    # The worker's metadata and segment correction are applied before the
    # receipt is written, so even already-linked files must retain this hash.
    for row in doc['files']:
        source=os.path.join(job,row['spool']);h=hashlib.sha256()
        fd=os.open(source,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):raise ValueError('unsafe output spool file')
            remaining=before.st_size
            while remaining:
                block=stream.read(min(1024*1024,remaining))
                if not block:break
                if tick:tick()
                h.update(block);remaining-=len(block)
            after=os.fstat(stream.fileno())
            identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
            if (remaining or identity(before)!=identity(after) or
                    identity(os.stat(source,follow_symlinks=False))!=identity(before)):
                raise ValueError('saved output changed before publication')
        if h.hexdigest()!=row['sha256']:raise ValueError('saved output changed before publication')
    for _ in range(10000):
        collision=False
        for row in doc['files']:
            if tick:tick()
            source=os.path.join(job,row['spool']);target=_target(root,row['target'])
            try:os.link(source,target,follow_symlinks=False)
            except FileExistsError:
                try:ours=os.path.samestat(os.stat(source,follow_symlinks=False),os.stat(target,follow_symlinks=False))
                except FileNotFoundError:raise OSError('output changed during publication')
                if not ours:collision=True;break
        if not collision:
            for folder in {os.path.dirname(_target(root,row['target'])) for row in doc['files']}:_fsync_dir(folder)
            return [_target(root,row['target']) for row in doc['files']]
        # Do not remove or overwrite competitors. Roll back only our own links;
        # after a crash this same check makes rollback safely repeatable.
        for row in doc['files']:
            source=os.path.join(job,row['spool']);target=_target(root,row['target'])
            try:
                if os.path.samestat(os.stat(source,follow_symlinks=False),os.stat(target,follow_symlinks=False)):os.unlink(target)
            except FileNotFoundError:pass
        _next_group_targets(job, doc['files'])
        _save(job,doc)
    raise FileExistsError('output variants exhausted')
