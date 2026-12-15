"""Recover a strict plate atomically published inside its own durable job folder."""
import hashlib
import json
import os
import re
import shutil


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
    base=os.path.join(owned,'Bricks')
    if not os.path.lexists(base):return None
    if os.path.islink(base) or not os.path.isdir(base):raise ValueError('unsafe strict output root')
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
    if not choices:return None
    if len(choices)!=1:raise ValueError('ambiguous strict plate outputs')
    folder=choices[0]; manifest=os.path.join(folder,'manifest.json')
    if os.path.islink(manifest) or not os.path.isfile(manifest) or os.path.getsize(manifest)>16*1024*1024:
        raise ValueError('invalid strict plate receipt')
    with open(manifest,encoding='utf8') as stream:doc=json.load(stream)
    records=doc.get('plates')
    if not isinstance(records,list) or not records:raise ValueError('strict plate receipt has no plates')
    result=[]
    from r2_job_service import validate_job_output
    for record in records:
        tick(); name=record.get('file');expected=record.get('gcode_sha256')
        if not isinstance(name,str) or not re.fullmatch(r'V[0-9]+_Bricks_C[0-9]+_P[0-9]+\.gcode',name) or not re.fullmatch(r'[0-9a-f]{64}',str(expected)):
            raise ValueError('invalid strict plate output record')
        path=os.path.join(folder,name)
        if os.path.islink(path) or not os.path.isfile(path):raise ValueError('strict plate output missing')
        digest=hashlib.sha256()
        with open(path,'rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''):
                tick();digest.update(block)
        if digest.hexdigest()!=expected or not validate_job_output(path,root_dir=root)['ok']:
            raise ValueError('strict plate output differs from receipt')
        result.append(path)
    return result+[manifest]
