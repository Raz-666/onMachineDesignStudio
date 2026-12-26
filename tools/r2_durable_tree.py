"""Atomic durable publication for generators producing a directory tree."""
import hashlib
import json
import os
import re
import shutil
import stat


def _fsync(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
    try:os.fsync(fd)
    finally:os.close(fd)


def _rename_noreplace(src,dst):
    # Linux renameat2 avoids the check-then-rename race that could otherwise
    # replace an empty directory created by another process.
    import ctypes,errno
    libc=ctypes.CDLL(None,use_errno=True)
    fn=getattr(libc,'renameat2',None)
    if fn is None:raise OSError(errno.ENOSYS,'atomic no-replace rename unavailable')
    fn.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    fn.restype=ctypes.c_int
    if fn(-100,os.fsencode(src),-100,os.fsencode(dst),1):
        code=ctypes.get_errno()
        if code==errno.EEXIST:raise ValueError('directory job output already exists')
        raise OSError(code,os.strerror(code),dst)


def _paths(root,jid,kind):
    root=os.path.abspath(root)
    if not re.fullmatch(r'[0-9a-f]{32}',str(jid)) or kind not in ('blocks','botanicals'):
        raise ValueError('invalid directory job identity')
    base=os.path.join(root,'.r2-tree-jobs');job=os.path.join(base,jid)
    parent=os.path.join(root,'Blocks') if kind=='blocks' else os.path.join(root,'Bricks','Botanicals')
    for path in (base,job,os.path.join(root,'Bricks') if kind=='botanicals' else parent,parent):
        if os.path.islink(path):raise ValueError('unsafe directory job path')
    return root,base,job,parent,os.path.join(parent,'Auftrag-'+jid)


def _marker(job,jid):
    marker=os.path.join(job,'.r2-owned-tree')
    if os.path.islink(marker) or not os.path.isfile(marker):raise ValueError('unmarked directory job')
    with open(marker,encoding='ascii') as stream:
        if stream.read(40)!=jid+'\n':raise ValueError('invalid directory job marker')


def prepare(root,jid,kind):
    root,base,job,parent,dest=_paths(root,jid,kind)
    os.makedirs(base,mode=0o700,exist_ok=True)
    try:
        os.mkdir(job,0o700)
        fd=os.open(os.path.join(job,'.r2-owned-tree'),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
        with os.fdopen(fd,'w') as stream:stream.write(jid+'\n');stream.flush();os.fsync(stream.fileno())
        _fsync(job);_fsync(base)
    except FileExistsError:
        if os.path.isdir(job) and not os.path.islink(job) and not os.listdir(job):
            os.rmdir(job);return prepare(root,jid,kind)
    _marker(job,jid)
    kind_file=os.path.join(job,'.r2-kind')
    if not os.path.lexists(kind_file):
        fd=os.open(kind_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
        with os.fdopen(fd,'w') as stream:stream.write(kind+'\n');stream.flush();os.fsync(stream.fileno())
        _fsync(job)
    if os.path.islink(kind_file) or not os.path.isfile(kind_file):raise ValueError('invalid directory job kind')
    with open(kind_file,encoding='ascii') as stream:
        if stream.read(32)!=kind+'\n':raise ValueError('directory job kind mismatch')
    work=os.path.join(job,'work')
    if os.path.islink(work):raise ValueError('unsafe directory job work')
    if os.path.isdir(work):shutil.rmtree(work)
    elif os.path.lexists(work):raise ValueError('invalid directory job work')
    os.mkdir(work,0o700);_fsync(job)
    return work


def _relative(base,path):
    rel=os.path.relpath(os.path.abspath(path),base).replace(os.sep,'/')
    parts=rel.split('/')
    if any(p in ('','.','..') for p in parts):raise ValueError('directory output escapes job')
    for i in range(1,len(parts)+1):
        if os.path.islink(os.path.join(base,*parts[:i])):raise ValueError('symlink in directory output')
    return rel


def _digest(path,tick):
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0));h=hashlib.sha256()
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):raise ValueError('not a regular directory output')
        remaining=before.st_size
        while remaining:
            block=stream.read(min(1024*1024,remaining))
            if not block:break
            if tick:tick()
            h.update(block);remaining-=len(block)
        after=os.fstat(stream.fileno())
        identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
        if (remaining or identity(before)!=identity(after) or
                identity(os.stat(path,follow_symlinks=False))!=identity(before)):
            raise ValueError('directory output changed while hashing')
        os.fsync(stream.fileno())
    return h.hexdigest()


def commit(root,jid,kind,outputs,tick=None):
    root,base,job,parent,dest=_paths(root,jid,kind);_marker(job,jid)
    work=os.path.join(job,'work')
    if os.path.islink(work) or not os.path.isdir(work):raise ValueError('missing private output tree')
    if not 1<=len(outputs)<=10000:raise ValueError('invalid directory output count')
    records=[];seen=set()
    for path in outputs:
        rel=_relative(work,path)
        if rel in seen:raise ValueError('duplicate directory output')
        seen.add(rel);records.append({'path':rel,'sha256':_digest(path,tick)})
    # Extra assets (such as assembly SVGs) must travel with the reported files.
    assets=[]
    for folder,dirs,files in os.walk(work,topdown=False,followlinks=False):
        if any(os.path.islink(os.path.join(folder,p)) for p in dirs+files):raise ValueError('symlink in output tree')
        for name in files:
            path=os.path.join(folder,name)
            rel=os.path.relpath(path,work).replace(os.sep,'/')
            if rel not in seen:
                if len(assets)>=10000:raise ValueError('too many directory output assets')
                assets.append({'path':rel,'sha256':_digest(path,tick)})
        _fsync(folder)
    receipt=os.path.join(work,'.r2-tree-result.json')
    if os.path.lexists(receipt):raise ValueError('tree receipt already exists')
    fd=os.open(receipt,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
    with os.fdopen(fd,'w',encoding='utf8') as stream:
        json.dump({'schema':'r2-durable-tree/1','job_id':jid,'kind':kind,'files':records,'assets':assets},stream,sort_keys=True)
        stream.write('\n');stream.flush();os.fsync(stream.fileno())
    _fsync(work)
    return recover(root,jid,kind,tick)


def recover(root,jid,kind,tick=None):
    root,base,job,parent,dest=_paths(root,jid,kind)
    if os.path.lexists(dest):candidate=dest
    else:
        if not os.path.lexists(job):return None
        if not os.path.isdir(job) or os.path.islink(job):raise ValueError('unsafe directory job')
        if not os.path.exists(os.path.join(job,'.r2-owned-tree')) and not os.listdir(job):
            os.rmdir(job);return None
        _marker(job,jid);candidate=os.path.join(job,'work')
        if not os.path.exists(os.path.join(candidate,'.r2-tree-result.json')):return None
    if os.path.islink(candidate) or not os.path.isdir(candidate):raise ValueError('unsafe directory output')
    receipt=os.path.join(candidate,'.r2-tree-result.json')
    if os.path.islink(receipt) or not os.path.isfile(receipt) or os.path.getsize(receipt)>4*1024*1024:
        raise ValueError('invalid directory receipt')
    with open(receipt,encoding='utf8') as stream:doc=json.load(stream)
    if not isinstance(doc,dict) or doc.get('schema')!='r2-durable-tree/1' or doc.get('job_id')!=jid or doc.get('kind')!=kind:
        raise ValueError('directory output identity mismatch')
    records=doc.get('files')
    if not isinstance(records,list) or not 1<=len(records)<=10000:raise ValueError('invalid directory output list')
    assets=doc.get('assets',[])
    if not isinstance(assets,list) or len(assets)>10000:raise ValueError('invalid directory asset list')
    seen=set()
    for item in records+assets:
        if not isinstance(item,dict):raise ValueError('invalid directory output receipt')
        rel=item.get('path');sha=item.get('sha256')
        if not isinstance(rel,str) or not re.fullmatch(r'[0-9a-f]{64}',str(sha)):
            raise ValueError('invalid directory output receipt')
        if rel in seen or rel=='.r2-tree-result.json':raise ValueError('duplicate directory output receipt')
        seen.add(rel)
        path=os.path.join(candidate,*rel.split('/'))
        if _relative(candidate,path)!=rel or _digest(path,tick)!=sha:raise ValueError('directory output changed')
    if candidate!=dest:
        # The receipt describes the entire private tree, not just the files
        # returned to the caller. A crash/restart or an external writer may
        # have introduced extra files since the receipt was sealed. Never
        # silently publish unreceipted content as part of this job. Once the
        # directory is public, users may add their own files; do not treat
        # those additions as private spool corruption on replay.
        actual=set()
        def _walk_error(error):
            raise error
        for folder, dirs, files in os.walk(candidate, topdown=True, followlinks=False, onerror=_walk_error):
            for name in dirs + files:
                path=os.path.join(folder,name)
                st=os.lstat(path)
                if stat.S_ISLNK(st.st_mode):
                    raise ValueError('symlink in private directory output')
                if name in dirs:
                    if not stat.S_ISDIR(st.st_mode):
                        raise ValueError('invalid private directory output')
                else:
                    if not stat.S_ISREG(st.st_mode):
                        raise ValueError('invalid private directory output')
                    actual.add(os.path.relpath(path,candidate).replace(os.sep,'/'))
        if actual != seen | {'.r2-tree-result.json'}:
            raise ValueError('private directory output differs from receipt')
        os.makedirs(parent,exist_ok=True)
        # Rename cannot replace an existing non-empty output folder; never
        # deliberately take ownership of any pre-existing directory.
        if os.path.lexists(dest):raise FileExistsError('directory job output already exists')
        _rename_noreplace(candidate,dest);_fsync(parent);_fsync(job)
    return [os.path.join(dest,*item['path'].split('/')) for item in records]
