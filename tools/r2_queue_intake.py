# SPDX-License-Identifier: GPL-3.0-or-later
"""Klipper-side asynchronous, acknowledged intake for Range/Blocks/Texture and Scale/Twist/Mirror/Cake.

The gcode handler takes a small immutable snapshot only. A single bounded
background thread validates file revisions and commits to SQLite; only its
post-commit callback says SAVED. It never invokes printer objects off-reactor.
"""
import json
import hashlib
import fcntl
from contextlib import contextmanager
import logging
import math
import os
import importlib.util as _preview_import
_preview_spec = _preview_import.spec_from_file_location(
    '_r2_preview_data', os.path.join(os.path.dirname(os.path.realpath(__file__)), 'r2_preview_data.py'))
_preview_data = _preview_import.module_from_spec(_preview_spec)
_preview_spec.loader.exec_module(_preview_data)
import queue
import re
import sqlite3
import shutil
import stat
import threading
import tempfile
import time
import uuid

MAX_PENDING = 1000


def normal_pending_count(db):
    """Count ordinary work separately from bounded, internally generated feeders."""
    count=0
    for kind,text in db.execute("SELECT kind,payload FROM jobs WHERE state IN ('queued','running')"):
        if kind=='catalogplan':
            try:
                data=json.loads(text)['data']
                if (data.get('action') in ('strictfeed','practicalfeed') or
                    (data.get('action') in ('gcode','practical') and data.get('feed_chunk') is True)):
                    continue
            except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
                pass
        count+=1
    return count
MAX_PAYLOAD = 65536
MAX_CATALOG_REPORT_BYTES = 48 * 1024 * 1024
MAX_CATALOG_SNAPSHOT_BYTES = 16 * 1024 * 1024
PLOT_SETTING_KEYS = ('plot_speckle_area', 'plot_grow_mm', 'plot_algorithm', 'plot_autocontrast', 'plot_bed_max_x', 'plot_bed_max_y',
    'plot_bed_min_x', 'plot_bed_min_y', 'plot_dot_gap', 'plot_extrude', 'plot_fil_z',
    'plot_invert', 'plot_mode', 'plot_off_x', 'plot_off_y', 'plot_off_z', 'plot_scale_x',
    'plot_scale_y', 'plot_size', 'plot_speed', 'plot_text_font', 'plot_text_size',
    'plot_travel', 'plot_z_down', 'plot_z_up')


STATUS_FIELDS = {
    'gcode_macro _STATE': ('mode', 'layer', 'file_material', 'version'),
    'extruder': ('temperature', 'target', 'pressure_advance', 'smooth_time'),
    'heater_bed': ('temperature', 'target'),
    'gcode_move': ('extrude_factor', 'speed_factor'),
    'toolhead': ('max_accel', 'max_velocity'),
    'input_shaper': ('shaper_type_x', 'shaper_freq_x', 'shaper_type_y', 'shaper_freq_y'),
    'print_stats': ('state',),
}
STATUS_VARIABLES = ('material', 'mesh_last_profile', 'mesh_mode', 'ov_pa', 'ov_pa_on',
    'ov_fan', 'ov_fan_on', 'ov_flow', 'ov_flow_on', 'ov_accel', 'ov_accel_on',
    'ov_bed', 'ov_bed_on', 'ov_hotend_first', 'ov_hotend_first_on')


def snapshot_plot_status(printer, now, variables):
    """Copy only bounded scalar readings on Klipper's reactor thread."""
    def scalar(value):
        if isinstance(value, bool) or value is None: return value
        if isinstance(value, (int, float)):
            return value if math.isfinite(value) else None
        if isinstance(value, str):
            return ''.join(c if 32 <= ord(c) < 127 else '?' for c in value)[:120]
        return None
    status = {}
    for name, fields in STATUS_FIELDS.items():
        try:
            obj = printer.lookup_object(name, None)
            data = obj.get_status(now) if obj else {}
            row = {key: scalar(data[key]) for key in fields if key in data}
            if row: status[name] = row
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    settings = {key: scalar(variables[key]) for key in PLOT_SETTING_KEYS + STATUS_VARIABLES if key in variables}
    snapshot = {'status': status, 'values': settings,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'version': status.get('gcode_macro _STATE', {}).get('version') or '?'}
    return json.dumps(snapshot, ensure_ascii=True, sort_keys=True, allow_nan=False)


def snapshot_material_temperatures(printer, now, variables):
    """Capture the chosen material's saved temperatures on the reactor thread.

    Return None for legacy/test environments without the material database;
    never invent values. Invalid existing values are rejected by the caller.
    """
    try:
        obj = printer.lookup_object('gcode_macro _MATERIALS', None)
        db = obj.get_status(now).get('presets') if obj else None
    except (AttributeError, TypeError, KeyError):
        return None
    if not isinstance(db, dict):
        return None
    material = str(variables.get('material', 'PLA') or 'PLA').upper()
    if material not in db or not isinstance(db[material], dict):
        raise ValueError('selected material has no temperature preset')
    # Respect configured heater limits when available, in addition to a hard
    # sanity ceiling. Klipper still performs its own heater safety checks.
    limits = {}
    try:
        settings = printer.lookup_object('configfile').get_status(now)['settings']
        for kind, heater in (('bed', 'heater_bed'), ('hot', 'extruder')):
            if 'max_temp' in settings.get(heater, {}):
                value = float(settings[heater]['max_temp'])
                if not math.isfinite(value) or value <= 0:
                    raise ValueError('invalid configured heater limit')
                limits[kind] = value
    except (AttributeError, TypeError, KeyError):
        pass
    result = {}
    for key in ('bed1', 'bed2', 'hot1', 'hot2'):
        raw = variables.get('mat_' + material.lower() + '_' + key, db[material].get(key))
        if isinstance(raw, bool):
            raise ValueError('invalid material temperature ' + key)
        try:
            value = float(raw)
        except (TypeError, ValueError, OverflowError):
            raise ValueError('invalid material temperature ' + key)
        limit = 150 if key.startswith('bed') else 350
        if not math.isfinite(value) or not 0 < value <= min(limit, limits.get(key[:3], limit)):
            raise ValueError('invalid material temperature ' + key)
        result[key] = value
    return json.dumps(result, sort_keys=True, allow_nan=False)


def snapshot_machine(printer, now):
    """Copy the machine configuration while the operator submits a job.

    Klipper reads these status objects on its reactor thread; no file I/O or
    third-party watcher imports are performed here. Older test rigs and older
    Klipper installations without the objects retain the legacy behaviour.
    """
    try:
        config=printer.lookup_object('configfile').get_status(now)['settings']
        nozzle=float(config['extruder']['nozzle_diameter'])
        hw=printer.lookup_object('gcode_macro _R2_CONFIG',None)
        hw=hw.get_status(now) if hw else {}
        bed=[float(hw.get('bed_min_x',0)),float(hw.get('bed_min_y',-3)),
             float(hw.get('bed_max_x',220)),float(hw.get('bed_max_y',217))]
        if not math.isfinite(nozzle) or not .2<=nozzle<=1.2 or any(not math.isfinite(v) for v in bed):return None
        if bed[2]<=bed[0] or bed[3]<=bed[1]:return None
        snapshot={'nozzle':nozzle,'bed':bed}
        # Freeze Klipper's actual arc chord resolution when the module exists.
        if isinstance(config.get('gcode_arcs'),dict):
            resolution=float(config['gcode_arcs'].get('resolution',1.0))
            if math.isfinite(resolution) and resolution>0:snapshot['arc_resolution']=resolution
        return json.dumps(snapshot,sort_keys=True,separators=(',',':'),allow_nan=False)
    except (AttributeError,KeyError,TypeError,ValueError,OverflowError):
        return None


def _valid_image_revision(text):
    return bool(re.fullmatch(r'[0-9]{1,24}(?::[0-9]{1,24}){4}', str(text)))


def _confirmed_browser_selection(variables):
    """Return acknowledged (root image, stat revision, digest), or empties.

    Legacy img_pick_file cannot distinguish an uncompleted or failed copy.
    Explicit texture_map and explicit MAP parameters are unaffected.
    """
    request = str(variables.get('img_pick_request') or '')
    result = str(variables.get('img_pick_result') or '')
    seq, sep, source = request.partition('|')
    fields = result.split('|', 3)
    if len(fields) != 4:
        return '', '', ''
    result_seq, revision, digest, name = fields
    if (not sep or not source or not name or not _valid_image_revision(revision) or
            not re.fullmatch(r'[0-9a-f]{64}', digest) or
            not re.fullmatch(r'[1-9][0-9]{0,14}', seq) or seq != result_seq or
            name != name.strip() or '/' in name or '\\' in name or
            any(ord(c) < 32 or ord(c) == 127 or c in '\"\'\x23;' for c in name) or
            os.path.splitext(name)[1].lower() not in ('.png', '.jpg', '.jpeg')):
        return '', '', ''
    return name, revision, digest


def _confirmed_browser_image(variables):
    return _confirmed_browser_selection(variables)[0]


def _check_image_revision(expected, actual):
    if expected:
        if not _valid_image_revision(expected):
            raise ValueError('invalid confirmed image revision')
        if expected != ':'.join(str(v) for v in actual[2:]):
            raise ValueError('confirmed MAP image changed; select it again')


def _revision(root, relative):
    if not isinstance(relative, str) or not relative or os.path.isabs(relative):
        raise ValueError('invalid source path')
    if any(part == '..' for part in relative.replace('\\', '/').split('/')):
        raise ValueError('source outside gcodes')
    root = os.path.realpath(root)
    path = os.path.realpath(os.path.join(root, relative))
    if os.path.commonpath((root, path)) != root or path == root:
        raise ValueError('source outside gcodes')
    if _preview_data.is_preview(path):
        raise ValueError('generated preview is not a print source')
    st = os.stat(path)
    if not stat.S_ISREG(st.st_mode):
        raise ValueError('source is not a regular file')
    return ['', path, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def _snapshot_base(root):
    return os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')), '.r2-queue-inputs')


def resolve_snapshot(root, relative):
    """Resolve only a private, non-symlink snapshot belonging to a request."""
    parts = str(relative).split('/')
    if (len(parts) != 3 or not re.fullmatch(r'[0-9a-f]{32}', parts[0])
            or parts[1] not in ('source', 'map', 'preset')
            or parts[2] in ('', '.', '..') or '\\' in parts[2]):
        raise ValueError('invalid queue snapshot reference')
    base = _snapshot_base(root)
    path = os.path.join(base, *parts)
    for item in (base, os.path.join(base, parts[0]), os.path.join(base, parts[0], parts[1]), path):
        if os.path.islink(item): raise ValueError('queue snapshot is a symlink')
    st = os.stat(path)
    if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
        raise ValueError('queue snapshot is not a private regular file')
    return path


def discard_snapshot(data_dir, request_id):
    """Remove only our request directory, never a user path or a symlink."""
    if not re.fullmatch(r'[0-9a-f]{32}', str(request_id)):
        return
    base = os.path.join(os.path.abspath(data_dir), '.r2-queue-inputs')
    path = os.path.join(base, request_id)
    if os.path.islink(base) or os.path.islink(path): return
    if os.path.isdir(path): shutil.rmtree(path)


def _snapshot_chunks(stream, size):
    """Read no more than the initially observed revision of a source file."""
    remaining=size
    while remaining:
        block=stream.read(min(1024*1024,remaining))
        if not block:raise ValueError('source shortened during queue acceptance')
        remaining-=len(block)
        yield block


def _stable_snapshot_digest(path):
    digest=hashlib.sha256()
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):raise ValueError('invalid queue snapshot')
        for block in _snapshot_chunks(stream,before.st_size):digest.update(block)
        after=os.fstat(stream.fileno())
        identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if identity(before)!=identity(after) or identity(os.stat(path,follow_symlinks=False))!=identity(before):
            raise ValueError('file changed during queue retry')
    return digest.digest()


def _copy_snapshot(root, relative, request_id, role, source_root=None, expected_revision=None, max_bytes=None, expected_sha256=None):
    """Copy a stable source before acknowledgment; never hard-link user data."""
    if expected_sha256 and not re.fullmatch(r'[0-9a-f]{64}', expected_sha256):
        raise ValueError('invalid confirmed image hash')
    origin = source_root if source_root is not None else root
    before = _revision(origin, relative)
    if expected_revision is not None and before != expected_revision:
        raise ValueError('source changed during queue acceptance')
    if max_bytes is not None and before[4] > max_bytes:
        raise ValueError('source exceeds queue size limit')
    original = before[1]
    name = os.path.basename(original)
    ref = '/'.join((request_id, role, name))
    base = _snapshot_base(root)
    request_dir = os.path.join(base, request_id)
    for folder in (base, request_dir, os.path.join(request_dir, role)):
        created = False
        try:
            os.mkdir(folder, mode=0o700)
            created = True
        except FileExistsError:
            pass
        if os.path.islink(folder) or not os.path.isdir(folder):
            raise ValueError('unsafe queue snapshot directory')
        if folder == request_dir and created:
            # Never mark older directories: an earlier intake version does not
            # participate in snapshot_lock and may still be copying into one.
            marker = os.path.join(folder, '.r2-managed-v1')
            markfd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0), 0o600)
            try: os.fsync(markfd)
            finally: os.close(markfd)
            dirfd = os.open(folder, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
            try: os.fsync(dirfd)
            finally: os.close(dirfd)
        # Persist each newly-created directory entry before acknowledging the
        # SQLite record, including the root of the private snapshot tree.
        parentfd = os.open(os.path.dirname(folder), os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try: os.fsync(parentfd)
        finally: os.close(parentfd)
    dest = os.path.join(base, request_id, role, name)
    if os.path.lexists(dest):
        # A crash may leave a complete copy without a database record. Never
        # silently associate that copy with a different retry's file contents.
        # Check both files while the selected source remains at its revision.
        saved = resolve_snapshot(root, ref)
        st = os.stat(saved)
        saved_digest = _stable_snapshot_digest(saved)
        if (st.st_size != before[4] or saved_digest != _stable_snapshot_digest(original)
                or _revision(origin, relative) != before):
            raise ValueError('request id already has different source data')
        if expected_sha256 and saved_digest.hex() != expected_sha256:
            raise ValueError('confirmed MAP image content changed; select it again')
        st = os.stat(resolve_snapshot(root, ref))
        return ref, ['', dest, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns], False
    pending = None
    try:
        fd = os.open(original, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
        with os.fdopen(fd, 'rb') as inp:
            opened = os.fstat(inp.fileno())
            if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns) != tuple(before[2:]):
                raise ValueError('source changed during queue acceptance')
            outfd, pending = tempfile.mkstemp(prefix='.pending-', dir=os.path.dirname(dest))
            digest = hashlib.sha256() if expected_sha256 else None
            with os.fdopen(outfd, 'wb') as out:
                for block in _snapshot_chunks(inp,opened.st_size):
                    out.write(block)
                    if digest is not None: digest.update(block)
                out.flush(); os.fsync(out.fileno())
            if digest is not None and digest.hexdigest() != expected_sha256:
                raise ValueError('confirmed MAP image content changed; select it again')
            end = os.fstat(inp.fileno())
            if ((end.st_dev, end.st_ino, end.st_size, end.st_mtime_ns, end.st_ctime_ns) != tuple(before[2:])
                    or _revision(origin, relative) != before):
                raise ValueError('source changed during queue acceptance')
        os.link(pending, dest, follow_symlinks=False)
        os.unlink(pending); pending = None
        folderfd = os.open(os.path.dirname(dest), os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
        try: os.fsync(folderfd)
        finally: os.close(folderfd)
        st = os.stat(dest)
        return ref, ['', dest, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns], True
    except BaseException:
        if pending:
            try: os.unlink(pending)
            except OSError: pass
        raise


@contextmanager
def snapshot_lock(data_dir, blocking=True):
    """Serialize copy/commit with orphan cleanup across Klipper and watcher.

    The lock file is permanent: unlinking it could create a second lock inode.
    """
    lockpath = os.path.join(os.path.abspath(data_dir), '.r2-queue-inputs.lock')
    fd = os.open(lockpath, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError('unsafe queue snapshot lock')
        fcntl.flock(fd, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        yield
    finally:
        os.close(fd)


def _persist_cake_pair(root, values, request_id):
    """Commit the two independent cake halves together, with private inputs."""
    if not re.fullmatch(r'[0-9a-f]{32}', request_id):
        raise ValueError('invalid request id')
    child = hashlib.sha256(('cake-lower:'+request_id).encode()).hexdigest()[:32]
    ids = (request_id, child)
    data_dir = os.path.dirname(os.path.abspath(root).rstrip('/'))
    path = os.path.join(data_dir, '.r2-generator-queue.sqlite3')
    created = []
    with snapshot_lock(data_dir):
        # Both halves are committed in one transaction. If the acknowledgement
        # was lost, return the existing pair without requiring the old source.
        if os.path.lexists(path):
            if os.path.islink(path):raise OSError('unsafe queue database symlink')
            if not os.path.isfile(path) or os.stat(path).st_nlink!=1:raise ValueError('unsafe queue database')
            from pathlib import Path
            db=sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True,timeout=5)
            try:
                table=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
                rows=[db.execute('SELECT kind,payload FROM jobs WHERE id=?',(jid,)).fetchone() for jid in ids] if table else [None,None]
            finally:db.close()
            if any(rows):
                if not all(row and row[0]=='intake:cake' for row in rows):
                    raise ValueError('request id already used or pair no longer in intake')
                for row,part in zip(rows,('UPPER','LOWER')):
                    old=json.loads(row[1])['data']['values']
                    desired=dict(values,part=part)
                    if json.dumps(old,sort_keys=True,allow_nan=False)!=json.dumps(desired,sort_keys=True,allow_nan=False):
                        raise ValueError('request id already used')
                return request_id
        try:
            sources=[]
            source_name=str(values.get('cake_file') or '')
            source_revision=_revision(root,source_name)
            for jid, part in zip(ids, ('UPPER', 'LOWER')):
                existed=os.path.lexists(os.path.join(_snapshot_base(root),jid))
                if not existed: created.append(jid)
                ref,revision,_=_copy_snapshot(root,source_name,jid,'source',expected_revision=source_revision)
                local=resolve_snapshot(root,ref)
                digest=_stable_snapshot_digest(local)
                item=dict(values,part=part)
                body={'schema':1,'data':{'values':item,'source':str(values['cake_file']),
                      'revision':revision,'map_revision':None,'preset_revision':None,
                      'source_copy':ref,'map_copy':None,'preset_copy':None}}
                text=json.dumps(body,ensure_ascii=True,sort_keys=True,allow_nan=False)
                if len(text.encode())>MAX_PAYLOAD:raise ValueError('request too large')
                sources.append((jid,text,digest))
            if sources[0][2] != sources[1][2]:
                raise ValueError('source changed while accepting cake halves')
            fd=os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
            try:
                st=os.fstat(fd)
                if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1: raise ValueError('unsafe queue database')
                os.fchmod(fd,0o600)
            finally: os.close(fd)
            db=sqlite3.connect(path,timeout=5)
            try:
                db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE')
                db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, detail TEXT NOT NULL DEFAULT "")')
                db.execute('BEGIN IMMEDIATE')
                existing=[db.execute('SELECT kind,payload FROM jobs WHERE id=?',(jid,)).fetchone() for jid,_,_ in sources]
                for previous,(_,text,_) in zip(existing,sources):
                    if previous and previous != ('intake:cake',text): raise ValueError('request id already used')
                missing=sum(row is None for row in existing)
                count=normal_pending_count(db)
                if count+missing>MAX_PENDING:raise ValueError('queue full')
                now=time.time()
                for previous,(jid,text,_) in zip(existing,sources):
                    if previous is None:
                        db.execute('INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,?,?,?)',
                                   (jid,'intake:cake',text,'queued',now,now))
                db.commit()
            except BaseException:
                db.rollback();raise
            finally:db.close()
        except BaseException:
            # Only discard a newly created copy when the database proves that
            # the matching record is absent; uncertain commits keep their data.
            for jid in created:
                try:
                    if not os.path.exists(path): absent=True
                    else:
                        from pathlib import Path
                        db=sqlite3.connect(Path(path).as_uri()+'?mode=ro',uri=True,timeout=5)
                        try: absent=db.execute('SELECT 1 FROM jobs WHERE id=?',(jid,)).fetchone() is None
                        finally:db.close()
                    if absent:discard_snapshot(data_dir,jid)
                except (OSError,sqlite3.Error,ValueError):
                    logging.exception('cake snapshot cleanup deferred')
            raise
    return request_id


def _persist_color_plates(root, kind, values, request_id):
    """Commit source-free, colour-separated Bricks/Figures plates atomically."""
    if not re.fullmatch(r'[0-9a-f]{32}', request_id): raise ValueError('invalid request id')
    if kind == 'bricks':
        if str(values.get('brick_mode','BY_LAYER')).upper().replace('-','_') != 'BY_LAYER': return False
        colors=int(values.get('brick_colors',1) or 1)
        raw=values.get('brick_jobs','')
        if isinstance(raw,list):raw='|'.join(str(v) for v in raw)
        segments=str(raw).replace('[','').replace(']','').replace("'",'').replace('"','').replace(', ','|').split('|')
        codes=[];total=0
        for seg in segments:
            match=re.fullmatch(r'([A-Za-z0-9]+):([0-9]{1,3})',seg.strip().strip(',').strip())
            if not match:return False
            quantity=int(match.group(2));total+=quantity
            if not 1<=quantity<=120 or total>120:return False
            code=re.sub(r'(\d)X',r'\1x',match.group(1).upper())
            if code not in codes:codes.append(code)
        count=min(max(1,colors),len(codes))
    else:
        if str(values.get('figures_mode','PARTS')).upper()!='PARTS' or str(values.get('figures_colormode','BY_LAYER')).upper().replace('-','_')!='BY_LAYER':return False
        count=int(values.get('figures_colors',1) or 1)
        if not 1<=count<=4:return False
    if count<=1:return False
    if count>8:return False
    path=os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')),'.r2-generator-queue.sqlite3')
    fd=os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('unsafe queue database')
        os.fchmod(fd,0o600)
    finally:os.close(fd)
    rows=[]
    for i in range(count):
        jid=request_id if i==0 else hashlib.sha256((kind+'-plate-%d:'%i+request_id).encode()).hexdigest()[:32]
        item=dict(values, r2_plate_index=i, r2_plate_total=count)
        body={'schema':1,'data':{'values':item,'source':'','revision':None,'map_revision':None,'preset_revision':None,'source_copy':None,'map_copy':None,'preset_copy':None}}
        text=json.dumps(body,ensure_ascii=True,sort_keys=True,allow_nan=False)
        if len(text.encode())>MAX_PAYLOAD:raise ValueError('request too large')
        rows.append((jid,text))
    db=sqlite3.connect(path,timeout=5)
    try:
        db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE')
        db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, detail TEXT NOT NULL DEFAULT "")')
        db.execute('BEGIN IMMEDIATE')
        existing=[db.execute('SELECT kind,payload FROM jobs WHERE id=?',(jid,)).fetchone() for jid,_ in rows]
        for previous,(_,text) in zip(existing,rows):
            if previous and previous!=('intake:'+kind,text):raise ValueError('request id already used')
        pending=normal_pending_count(db)
        if pending+sum(row is None for row in existing)>MAX_PENDING:raise ValueError('queue full')
        now=time.time()
        for previous,(jid,text) in zip(existing,rows):
            if previous is None:db.execute('INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,?,?,?)',(jid,'intake:'+kind,text,'queued',now,now))
        db.commit()
    except BaseException:
        db.rollback();raise
    finally:db.close()
    return True


def _store_catalog_snapshot(root, request_id, raw):
    """Fsync a basket directly inside its marked, private request directory."""
    base=_snapshot_base(root);request=os.path.join(base,request_id);role=os.path.join(request,'source')
    for folder in (base,request,role):
        try:
            os.mkdir(folder,0o700);created=True
        except FileExistsError:
            created=False
        if os.path.islink(folder) or not os.path.isdir(folder):raise ValueError('unsafe catalog snapshot directory')
        if folder==request and created:
            fd=os.open(os.path.join(folder,'.r2-managed-v1'),os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,'O_NOFOLLOW',0),0o600)
            try:os.fsync(fd)
            finally:os.close(fd)
            dirfd=os.open(folder,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
            try:os.fsync(dirfd)
            finally:os.close(dirfd)
        parentfd=os.open(os.path.dirname(folder),os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
        try:os.fsync(parentfd)
        finally:os.close(parentfd)
    ref=request_id+'/source/basket.json';dest=os.path.join(role,'basket.json')
    if os.path.lexists(dest):
        saved=resolve_snapshot(root,ref)
        fd=os.open(saved,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
        with os.fdopen(fd,'rb') as stream:
            st=os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>MAX_CATALOG_SNAPSHOT_BYTES:
                raise ValueError('unsafe saved catalog basket')
            old=stream.read(MAX_CATALOG_SNAPSHOT_BYTES+1)
        if old!=raw:raise ValueError('request id already has different catalog basket')
        return ref
    fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=role)
    try:
        with os.fdopen(fd,'wb') as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.link(tmp,dest,follow_symlinks=False)
        os.unlink(tmp);tmp=None
        dirfd=os.open(role,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
        try:os.fsync(dirfd)
        finally:os.close(dirfd)
    finally:
        if tmp:
            try:os.unlink(tmp)
            except FileNotFoundError:pass
    return ref


def _persist_catalog_preparation_record(root, values, request_id, bundle=None):
    """Persist a preparation, never claim its remote geometry is frozen yet."""
    if not re.fullmatch(r'[0-9a-f]{32}', request_id):raise ValueError('invalid request id')
    action=str(values.get('action',''))
    if action not in ('practical','minifig','gcode','empty','set'):raise ValueError('unsupported catalog preparation')
    settings=json.loads(values['settings'])
    if not isinstance(settings,dict):raise ValueError('invalid catalog settings')
    count=int(values.get('count',1))
    if not 1<=count<=24:raise ValueError('invalid minifig count')
    rows=[]
    set_number=None
    if action=='set':
        # Only the format is checked here; the watcher resolves the catalogue.
        set_number=str(values.get('set',''))
        if count!=1 or not re.fullmatch(r'[0-9]{3,6}(-[0-9]{1,2})?',set_number):raise ValueError('invalid set number')
    if action in ('practical','gcode','empty'):
        token=str(values.get('snapshot',''))
        if not re.fullmatch(r'[0-9a-f]{64}',token):raise ValueError('catalog snapshot missing')
        catalog_home=os.environ.get('R2_CATALOG_HOME',os.path.expanduser('~/.local/share/r2-catalog'))
        path=os.path.join(catalog_home,'snapshots',token+'.json')
        fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
        with os.fdopen(fd,'rb') as f:
            st=os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_size>MAX_CATALOG_SNAPSHOT_BYTES:
                raise ValueError('catalog snapshot invalid or too large')
            raw=f.read(MAX_CATALOG_SNAPSHOT_BYTES+1)
        if len(raw)>MAX_CATALOG_SNAPSHOT_BYTES or hashlib.sha256(raw).hexdigest()!=token:raise ValueError('catalog snapshot invalid or too large')
        snapshot=json.loads(raw)
        if snapshot.get('domain')!='bricks' or not isinstance(snapshot.get('parts'),list):raise ValueError('invalid catalog basket')
        rows=snapshot['parts']
        if action == 'empty' and rows:raise ValueError('catalog basket is not empty')
        if action != 'empty' and not rows:raise ValueError('catalog basket is empty')
    ram_mb=int(values.get('ram_mb',256))
    if not 160<=ram_mb<=1000:raise ValueError('invalid practical RAM preference')
    body={'schema':1,'data':{'action':action,'settings':settings,'count':count,'rows':rows,'ram_mb':ram_mb}}
    if set_number is not None:body['data']['set']=set_number
    if bundle is not None:body['data']['minifig_bundle']=bundle
    text=json.dumps(body,ensure_ascii=True,sort_keys=True,allow_nan=False)
    if len(text.encode())>MAX_PAYLOAD and action in ('practical','gcode'):
        # Keep the database record bounded, but own the complete basket before
        # acknowledging it. A private copy survives changes/deletion of the
        # catalogue's shared snapshot and is cleaned with this queue job.
        ref=_store_catalog_snapshot(root,request_id,raw)
        body['data'].pop('rows')
        body['data']['rows_source']={'ref':ref,'sha256':token}
        text=json.dumps(body,ensure_ascii=True,sort_keys=True,allow_nan=False)
    if len(text.encode())>MAX_PAYLOAD:raise ValueError('catalog preparation exceeds queue size')
    data_dir=os.path.dirname(os.path.abspath(root).rstrip('/'))
    path=os.path.join(data_dir,'.r2-generator-queue.sqlite3')
    fd=os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('unsafe queue database')
        os.fchmod(fd,0o600)
    finally:os.close(fd)
    db=sqlite3.connect(path,timeout=5)
    try:
        db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA journal_mode=DELETE')
        db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, detail TEXT NOT NULL DEFAULT "")')
        db.execute('BEGIN IMMEDIATE')
        previous=db.execute('SELECT kind,payload FROM jobs WHERE id=?',(request_id,)).fetchone()
        if previous and previous!=('catalogplan',text):raise ValueError('request id already used')
        if previous is None:
            pending=normal_pending_count(db)
            if pending>=MAX_PENDING:raise ValueError('queue full')
            now=time.time();db.execute('INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,?,?,?)',
                (request_id,'catalogplan',text,'queued',now,now))
        db.commit()
    except BaseException:db.rollback();raise
    finally:db.close()
    return request_id



def _persist_catalog_preparation(root, values, request_id):
    if str(values.get('action','')) != 'minifig':
        data_dir=os.path.dirname(os.path.abspath(root).rstrip('/'))
        with snapshot_lock(data_dir):
            valid=isinstance(request_id,str) and bool(re.fullmatch(r'[0-9a-f]{32}',request_id))
            existed=valid and os.path.lexists(os.path.join(_snapshot_base(root),request_id))
            try:
                return _persist_catalog_preparation_record(root, values, request_id)
            except BaseException:
                if valid and not existed:
                    dbpath=os.path.join(data_dir,'.r2-generator-queue.sqlite3')
                    try:
                        if not os.path.lexists(dbpath):absent=True
                        elif os.path.islink(dbpath) or not os.path.isfile(dbpath):absent=False
                        else:
                            from pathlib import Path
                            db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=5)
                            try:absent=db.execute('SELECT 1 FROM jobs WHERE id=?',(request_id,)).fetchone() is None
                            finally:db.close()
                        if absent:discard_snapshot(data_dir,request_id)
                    except (OSError,sqlite3.Error,ValueError):
                        logging.exception('catalog snapshot cleanup deferred')
                raise
    if not re.fullmatch(r'[0-9a-f]{32}', request_id):
        raise ValueError('invalid request id')
    # Snapshot the complete local import before acknowledging the preparation.
    # Import manifest hashes bind every member to one verified import version.
    import zipfile
    # This file is loaded by Klippy through a symlink, in Klipper's own
    # Python environment. Do not import watcher-side tools or dependencies.
    from pathlib import Path
    minifig=('3626a_fixed.stl','973_fixed.stl','970_fixed.stl','971_lp_fixed.stl',
             '972_lp_fixed.stl','981_lp_fixed.stl','982_lp_fixed.stl','983_lp_fixed.stl')
    max_bytes=32*1024*1024
    catalog=Path(os.environ.get('R2_CATALOG_HOME',Path.home()/'.local/share/r2-catalog'))
    source=Path(os.environ.get('R2_PRACTICAL_HOME',catalog/'practical'))/'minifig'
    manifest_path=source/'source.json'
    raw_manifest=manifest_path.read_bytes()
    if len(raw_manifest)>65536:raise ValueError('minifig manifest too large')
    manifest=json.loads(raw_manifest)
    data_dir=os.path.dirname(os.path.abspath(root).rstrip('/'))
    dbpath=os.path.join(data_dir,'.r2-generator-queue.sqlite3')
    with snapshot_lock(data_dir):
        temporary=None
        tempdir=None
        created=not os.path.lexists(os.path.join(_snapshot_base(root),request_id))
        try:
            tempdir=tempfile.mkdtemp(prefix='.r2-minifig-',dir=root)
            temporary=os.path.join(tempdir,'minifig.zip')
            fd=os.open(temporary,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600)
            with os.fdopen(fd,'w+b') as stream:
                with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED) as archive:
                    def put(name,raw):
                        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
                        info.external_attr=0o600 << 16
                        archive.writestr(info,raw)
                    put('source.json',raw_manifest)
                    for name in minifig:
                        path=source/name
                        with open(path,'rb') as part:
                            raw=part.read(max_bytes+1)
                        if len(raw)>max_bytes or hashlib.sha256(raw).hexdigest()!=manifest['files'][name]:
                            raise ValueError('minifig source changed or invalid: '+name)
                        put(name,raw)
                stream.flush();os.fsync(stream.fileno())
            if manifest_path.read_bytes()!=raw_manifest:
                raise ValueError('minifig import changed during acceptance')
            ref,_,_=_copy_snapshot(root,os.path.relpath(temporary,root),request_id,'source')
            digest=hashlib.sha256()
            with open(resolve_snapshot(root,ref),'rb') as saved:
                for block in iter(lambda:saved.read(1024*1024),b''):digest.update(block)
            result=_persist_catalog_preparation_record(root,values,request_id,{'ref':ref,'sha256':digest.hexdigest()})
            return result
        except BaseException:
            if created:
                try:
                    if not os.path.exists(dbpath):absent=True
                    else:
                        from pathlib import Path
                        db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=5)
                        try:absent=db.execute('SELECT 1 FROM jobs WHERE id=?',(request_id,)).fetchone() is None
                        finally:db.close()
                    if absent:discard_snapshot(data_dir,request_id)
                except (OSError,sqlite3.Error,ValueError):
                    logging.exception('minifig snapshot cleanup deferred')
            raise
        finally:
            if temporary:
                try:os.unlink(temporary)
                except FileNotFoundError:pass
            if tempdir:
                try:os.rmdir(tempdir)
                except FileNotFoundError:pass


def persist(root, kind, values, request_id):
    """Protect a complete intake against concurrent snapshot reconciliation."""
    if kind == 'catalogplan':
        return _persist_catalog_preparation(root,values,request_id)
    if kind == 'cake' and str(values.get('part','')).upper() == 'BOTH':
        return _persist_cake_pair(root, values, request_id)
    if kind in ('bricks','figures') and _persist_color_plates(root,kind,values,request_id):
        return request_id
    data_dir = os.path.dirname(os.path.abspath(root).rstrip('/'))
    with snapshot_lock(data_dir):
        valid_id = isinstance(request_id, str) and re.fullmatch(r'[0-9a-f]{32}', request_id)
        existed = bool(valid_id and os.path.lexists(os.path.join(_snapshot_base(root), request_id)))
        try:
            return _persist_locked(root, kind, values, request_id)
        except BaseException:
            # Remove only a directory made by this invocation and only when a
            # fresh database read proves no record was committed. If commit or
            # database inspection is uncertain, keep the copy for reconciliation.
            if valid_id and not existed:
                dbpath = os.path.join(data_dir, '.r2-generator-queue.sqlite3')
                try:
                    if not os.path.lexists(dbpath):
                        absent = True
                    elif os.path.islink(dbpath) or not os.path.isfile(dbpath):
                        absent = False
                    else:
                        from pathlib import Path
                        uri = Path(dbpath).as_uri() + '?mode=ro'
                        db = sqlite3.connect(uri, uri=True, timeout=5)
                        try:
                            absent = db.execute('SELECT 1 FROM jobs WHERE id=?', (request_id,)).fetchone() is None
                        finally:
                            db.close()
                    if absent:
                        discard_snapshot(data_dir, request_id)
                except (OSError, sqlite3.Error, ValueError):
                    logging.exception('could not establish safe snapshot cleanup after intake failure')
            raise


def _freeze_botanical_bom(values):
    """Freeze the selected catalogue-draft inventory in Klipper's stdlib worker."""
    path=os.path.join(os.path.dirname(os.path.realpath(__file__)),'r2_botanical_catalog_data.json')
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        st=os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>2*1024*1024:raise ValueError('unsafe botanical catalogue')
        raw=stream.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError('botanical catalogue too large')
    doc=json.loads(raw)
    if doc.get('schema')!='r2-botanical-draft-bom/1':raise ValueError('invalid botanical catalogue')
    plant=str(values.get('botanical_plant','rose')).lower()
    posture=str(values.get('botanical_posture','gerade')).lower()
    quantity=int(values.get('botanical_quantity',1))
    if not 1<=quantity<=12:raise ValueError('invalid botanical quantity')
    original=doc.get('variants',{}).get(plant+'/'+posture)
    if not isinstance(original,list) or not original:raise ValueError('unknown botanical variant')
    rows=[]
    for item in original:
        if (not isinstance(item,dict) or not re.fullmatch(r'[A-Za-z0-9_-]+',str(item.get('id',''))) or
            not re.fullmatch(r'[0-9]{1,6}',str(item.get('color',''))) or
            type(item.get('quantity')) is not int or item['quantity']<1 or
            not isinstance(item.get('data'),dict) or item['data'].get('part_num')!=item['id']):
            raise ValueError('invalid botanical part')
        row=dict(item);row['quantity']*=quantity;rows.append(row)
    if sum(x['quantity'] for x in rows)>100000:raise ValueError('botanical quantity budget')
    frozen=dict(schema='r2-botanical-bom-snapshot/1',plant=plant,posture=posture,quantity=quantity,
                catalogue_sha256=hashlib.sha256(raw).hexdigest(),provenance=doc.get('provenance'),rows=rows)
    return json.dumps(frozen,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)


def load_frame_list(root):
    """Read a bounded, stable list without imports outside Klipper's stdlib."""
    path=os.path.join(root,'.r2-frame-jobs.json')
    try:fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    except FileNotFoundError:return []
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>65536:
            raise ValueError('Unsafe or oversized frame list')
        raw=stream.read(65537);after=os.fstat(stream.fileno())
        identity=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if len(raw)>65536 or identity(before)!=identity(after) or identity(os.stat(path,follow_symlinks=False))!=identity(before):
            raise ValueError('Frame list changed while reading')
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get('schema')!='r2-frame-jobs/1' or not isinstance(data.get('jobs'),list) or len(data['jobs'])>8 or any(not isinstance(j,dict) for j in data['jobs']):
        raise ValueError('Invalid frame job list')
    return data['jobs']


_RESO_CSV = re.compile(r'^(calibration_data|calibrated|resonances)[_\-]([xy])[_\-].*\.csv$', re.I)
RESONANCE_MAX_BYTES = 8 * 1024 * 1024


def _find_resonance_source(axis, dirs):
    """Match the existing newest-with-shaper-table selection in bounded directories."""
    candidates=[]
    for folder in dirs:
        try:
            with os.scandir(folder) as entries:
                for i,entry in enumerate(entries):
                    if i >= 20000: raise ValueError('too many resonance directory entries')
                    match=_RESO_CSV.fullmatch(entry.name)
                    if not match or match.group(2).lower()!=axis: continue
                    try:
                        st=entry.stat(follow_symlinks=False)
                        if stat.S_ISREG(st.st_mode): candidates.append((st.st_mtime_ns,entry.path))
                    except OSError: continue
        except (FileNotFoundError,NotADirectoryError,PermissionError): continue
    fallback=None
    for _,path in sorted(candidates,reverse=True):
        try:
            fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
            with os.fdopen(fd,'rb') as f:
                st=os.fstat(f.fileno())
                if not stat.S_ISREG(st.st_mode) or st.st_size>RESONANCE_MAX_BYTES: continue
                head=f.readline(65537)
                if len(head)>65536: continue
        except OSError: continue
        if b'shapers:' in head: return path
        if fallback is None: fallback=path
    return fallback


def _freeze_resonance(root, values, request_id):
    axis=str(values.get('reso_axis','BOTH')).upper()
    mode=str(values.get('reso_mode','PRINT')).upper()
    if axis not in ('X','Y') or mode not in ('PRINT','PLOT'):
        raise ValueError('invalid resonance axis or mode')
    configured=str(values.get('reso_save_path') or '')
    if len(configured)>1024 or any(ord(c)<32 for c in configured):
        raise ValueError('invalid resonance save path')
    base=os.path.dirname(os.path.abspath(root).rstrip('/'))
    dirs=[]
    for item in (configured,'/tmp',os.path.join(base,'compressor'),os.path.join(base,'config')):
        if item:
            path=os.path.abspath(os.path.expanduser(item))
            if path not in dirs: dirs.append(path)
    axes=[axis.lower()]
    found={};missing=[]
    for ax in axes:
        source=_find_resonance_source(ax,dirs)
        if not source:
            missing.append(ax.upper());continue
        folder,name=os.path.split(source)
        before=_revision(folder,name)
        if before[4]>RESONANCE_MAX_BYTES: raise ValueError('resonance CSV exceeds 8 MiB')
        ref,rev,_=_copy_snapshot(root,name,request_id,'source',source_root=folder,
                                 expected_revision=before,max_bytes=RESONANCE_MAX_BYTES)
        found[ax]={'ref':ref,'revision':rev}
    if not found: raise ValueError('no '+axis+' resonance CSV - run CALIBRATE_SHAPER or DUMP_RESONANCES first')
    return json.dumps({'axes':found,'missing':missing},sort_keys=True,separators=(',',':'))


def _persist_locked(root, kind, values, request_id):
    """Write exactly one request; a returned id was committed with FULL sync.

    Repeating the same id before watcher conversion is idempotent. A request
    whose commit outcome is uncertain must be inspected rather than retried
    with another id. Source revision is captured at acceptance time.
    """
    if kind not in ('range', 'blocks', 'texture', 'scale', 'twist', 'mirror', 'cake', 'mold', 'toolchain', 'stencil', 'litho', 'colorpic', 'plot', 'stringart', 'giftbox', 'shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'framelist', 'bricks', 'figures', 'brickkit', 'labels', 'botanicals', 'filefix', 'obj', 'optimized', 'statusplot', 'plotcal', 'resonance', 'bridge') or not isinstance(values, dict):
        raise ValueError('invalid request')
    if len(request_id) != 32 or any(c not in '0123456789abcdef' for c in request_id):
        raise ValueError('invalid request id')
    # Acknowledgement can be lost after SQLite commits. An exact retry of an
    # unconverted intake must refer to its existing immutable copies, not
    # reopen a source that may have changed or disappeared in the meantime.
    dbpath=os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')),'.r2-generator-queue.sqlite3')
    if os.path.lexists(dbpath):
        if os.path.islink(dbpath):
            raise OSError('unsafe queue database symlink')
        if not os.path.isfile(dbpath) or os.stat(dbpath).st_nlink != 1:
            raise ValueError('unsafe queue database')
        from pathlib import Path
        db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=5)
        try:
            exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='jobs'").fetchone()
            row=db.execute('SELECT kind,payload FROM jobs WHERE id=?',(request_id,)).fetchone() if exists else None
        finally:db.close()
        if row and row[0].startswith('intake:'):
            if row[0]!='intake:'+kind:raise ValueError('request id already used')
            prior=json.loads(row[1])['data']['values']
            derived={'botanicals':('botanical_bom_json',), 'framelist':('framelist_jobs',),
                     'resonance':('reso_sources_json',)}.get(kind,())
            prior={k:v for k,v in prior.items() if k not in derived or k in values}
            canonical=lambda obj:json.dumps(obj,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(',',':'))
            if canonical(prior)!=canonical(values):raise ValueError('request id already used')
            return request_id
    if kind=='botanicals' and str(values.get('botanical_export_mode','AUDIT')).upper()=='PARTS':
        values=dict(values)
        # An acknowledgement may be lost while the installed catalogue is
        # updated. Reuse the committed snapshot only for the identical request.
        dbpath=os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')),'.r2-generator-queue.sqlite3')
        saved=None
        if os.path.isfile(dbpath) and not os.path.islink(dbpath):
            from pathlib import Path
            db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=5)
            try:
                row=db.execute('SELECT kind,payload FROM jobs WHERE id=?',(request_id,)).fetchone()
                if row and row[0]=='intake:botanicals':
                    prior=json.loads(row[1])['data']['values'];saved=prior.get('botanical_bom_json')
                    if {k:v for k,v in prior.items() if k!='botanical_bom_json'} != {k:v for k,v in values.items() if k!='botanical_bom_json'}:
                        raise ValueError('request id already used')
            finally:db.close()
        values['botanical_bom_json']=saved if saved is not None else _freeze_botanical_bom(values)
    if kind == 'framelist':
        values=dict(values)
        dbpath=os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')),'.r2-generator-queue.sqlite3')
        saved=None
        if os.path.isfile(dbpath) and not os.path.islink(dbpath):
            from pathlib import Path
            db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=5)
            try:
                row=db.execute('SELECT kind,payload FROM jobs WHERE id=?',(request_id,)).fetchone()
                if row and row[0]=='intake:framelist':
                    old=json.loads(row[1])['data']['values']
                    if {k:v for k,v in old.items() if k!='framelist_jobs'} != values:
                        raise ValueError('request id already used')
                    saved=old['framelist_jobs']
            finally:db.close()
        if saved is None:
            jobs=load_frame_list(root)
            if not jobs:raise ValueError('Frame list is empty')
            saved=json.dumps(jobs,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
        values['framelist_jobs']=saved
    if kind == 'resonance':
        values=dict(values)
        # An acknowledged id must keep its original copy even if measurement
        # files were deleted or replaced before a client retries.
        dbpath=os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')),'.r2-generator-queue.sqlite3')
        saved=None
        if os.path.isfile(dbpath) and not os.path.islink(dbpath):
            from pathlib import Path
            db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=5)
            try:
                row=db.execute('SELECT kind,payload FROM jobs WHERE id=?',(request_id,)).fetchone()
                if row and row[0]=='intake:resonance':
                    prior=json.loads(row[1])['data']['values']
                    if {k:v for k,v in prior.items() if k!='reso_sources_json'} != values:
                        raise ValueError('request id already used')
                    saved=prior['reso_sources_json']
            finally: db.close()
        values['reso_sources_json']=saved if saved is not None else _freeze_resonance(root,values,request_id)
    source_key = {'range': 'range_src', 'blocks': 'blocks_src', 'texture': 'texture_file',
                  'scale': 'scale_file', 'twist': 'twist_file', 'mirror': 'mirror_file', 'cake': 'cake_file', 'mold': 'mold_file', 'toolchain': 'toolchain_file', 'stencil': 'stencil_file', 'litho': 'litho_file', 'colorpic': 'litho_file', 'plot': 'plot_src', 'stringart': 'stringart_src', 'giftbox': 'giftbox_src', 'shape': 'shape_src', 'seal': 'seal_src', 'ties': 'tie_src', 'angles': 'angle_src', 'moldblank': 'mold_blank_src', 'frame': 'frame_src', 'framelist': 'framelist_src', 'bricks': 'brick_src', 'figures': 'figures_src', 'brickkit': 'brickkit_src', 'labels': 'label_src', 'botanicals': 'botanical_src', 'filefix': 'filefix_src', 'obj': 'obj_src', 'optimized': 'opt_src', 'statusplot': 'statusplot_src', 'plotcal': 'plotcal_src', 'resonance': 'reso_src', 'bridge': 'bridge_src'}[kind]
    source = str(values.get(source_key) or '')
    if kind == 'brickkit' and not source:
        # INDEX is resolved once by the asynchronous intake, before SAVED.
        # Its concrete path/revision, not the moving index, enters SQLite.
        index = int(values.get('brickkit_index', -1))
        if not 0 <= index <= 4:
            raise ValueError('select a brick kit source first')
        candidates = []
        for entry in os.scandir(root):
            name = entry.name
            if (not name.lower().endswith('.gcode')
                    or name.lower().endswith(('.stl.gcode', '.obj.gcode'))
                    or re.match(r'^(?:V\d+[a-z]?_|00_|(?:Range|Texture)-V\d+[a-z]+-)', name)):
                continue
            try:
                if not entry.is_file(): continue
                # Refuse outside aliases before reading candidate content.
                _revision(root, name)
                with open(entry.path, 'r', errors='replace') as f:
                    if 'R2-PLOT' in f.read(4096): continue
                candidates.append((entry.stat().st_mtime_ns, name))
            except (OSError, ValueError):
                continue
        candidates.sort(reverse=True)
        if not candidates:
            raise ValueError('no sliced G-code found for kit index')
        source = candidates[min(index, len(candidates)-1)][1]
    if kind == 'brickkit':
        if (not source or source.startswith('/') or source != source.strip()
                or not source.lower().endswith('.gcode')
                or source.lower().endswith(('.stl.gcode', '.obj.gcode'))
                or any(part in ('', '.', '..') for part in source.split('/'))
                or any(ord(c) < 32 or ord(c) == 127 or c in '\\";#' for c in source)):
            raise ValueError('invalid brick kit source')
    is_spiral = kind in ('bridge', 'resonance', 'plotcal', 'statusplot', 'giftbox', 'shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'framelist', 'bricks', 'figures', 'labels', 'botanicals') or (kind == 'stringart' and str(values.get('stringart_pattern', 0)).upper() in ('0', 'SPIRAL'))
    if is_spiral:
        source = ''
    if kind == 'plot' and (not source or source != source.strip() or source.startswith('/')
            or any(part in ('', '.', '..') for part in source.split('/'))
            or any(ord(c) < 32 or ord(c) == 127 or c in '\\"\';#' for c in source)):
        raise ValueError('unsafe plot source name')
    if (kind == 'plot' and values.get('plot_as_text') and source
            and not source.lower().endswith('.gcode')
            and not os.path.exists(os.path.join(root, source))
            and os.path.isfile(os.path.join(root, source + '.gcode'))):
        # Historic PLOT_TEXT FILE=x.txt also accepted x.txt.gcode. Never
        # rewrite that input: publish a separate result in Plot/ instead.
        source += '.gcode'
    if kind in ('stencil', 'litho', 'colorpic') or (kind == 'stringart' and not is_spiral):
        if (not source or source != os.path.basename(source) or source != source.strip()
                or any(ord(c) < 32 or ord(c) == 127 or c in '\\"\';#' for c in source)
                or not source.lower().endswith(('.png', '.jpg', '.jpeg'))):
            raise ValueError('unsafe image name')
        image = os.path.join(root, source)
        st = os.lstat(image)
        if not stat.S_ISREG(st.st_mode) or st.st_size > 16 * 1024 * 1024:
            raise ValueError('image must be a regular file up to 16 MiB')
    revision = [] if is_spiral else _revision(root, source)
    if kind == 'plot' and revision[4] > 16 * 1024 * 1024:
        raise ValueError('plot source exceeds 16 MiB')
    if kind in ('stencil', 'litho', 'colorpic') or (kind == 'stringart' and not is_spiral):
        identity = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        if tuple(revision[2:]) != identity:
            raise ValueError('image changed while accepting request')
        selected = str(values.get({'stencil':'stencil_file_rev','stringart':'stringart_src_rev'}.get(kind, 'litho_file_rev')) or '')
        if selected and selected != ':'.join(map(str, identity)):
            raise ValueError('image changed since confirmation; select it again')
    map_revision = None
    if kind == 'texture' and str(values.get('texture_mode', '')).upper() in ('BUMPS', 'DISPLACE') and str(values.get('texture_pattern', '')).upper() == 'MAP':
        map_revision = _revision(root, str(values.get('texture_map') or ''))
        _check_image_revision(str(values.get('texture_map_revision') or ''), map_revision)
        if map_revision[4] > 16 * 1024 * 1024:
            raise ValueError('Texture MAP image exceeds 16 MiB')
    preset_revision = None
    if kind == 'toolchain' and values.get('toolchain_preset'):
        preset = str(values['toolchain_preset'])
        if not preset.lower().endswith('.json'):
            raise ValueError('toolchain preset must be JSON')
        preset_revision = _revision(root, preset)
        if preset_revision[4] > MAX_PAYLOAD:
            raise ValueError('toolchain preset too large')
    source_copy = map_copy = preset_copy = None
    had_snapshot = os.path.lexists(os.path.join(_snapshot_base(root), request_id))
    try:
        if not is_spiral:
            limit = 16 * 1024 * 1024 if kind in ('stencil','litho','colorpic','plot') or (kind == 'stringart' and not is_spiral) else None
            source_copy, revision, _ = _copy_snapshot(root, source, request_id, 'source', expected_revision=revision, max_bytes=limit)
        if map_revision:
            map_copy, map_revision, _ = _copy_snapshot(root, str(values.get('texture_map') or ''), request_id, 'map', expected_revision=map_revision, max_bytes=16*1024*1024, expected_sha256=str(values.get('texture_map_hash') or ''))
        if preset_revision:
            preset_copy, preset_revision, _ = _copy_snapshot(root, str(values['toolchain_preset']), request_id, 'preset', expected_revision=preset_revision, max_bytes=MAX_PAYLOAD)
        if kind=='toolchain':
            # Presets contain settings, never filenames. Bind the selected MAP
            # image separately, from the exact saved chain or preset copy.
            if preset_copy:
                with open(resolve_snapshot(root,preset_copy),encoding='utf8') as stream:chain=json.load(stream).get('steps',[])
                needs_map=any(isinstance(step,dict) and str(step.get('tool','')).lower()=='texture' and
                    isinstance(step.get('params'),dict) and str(step['params'].get('pattern','')).upper()=='MAP' and
                    str(step['params'].get('mode','AUTO')).upper()!='FUZZY' for step in chain)
            else:
                needs_map=False
                for segment in str(values.get('toolchain_chain') or '').split('|'):
                    name,sep,args=segment.partition(':')
                    if sep and name.strip().lower()=='texture':
                        fields={k.strip().lower():v.strip().upper() for item in args.split(',') if '=' in item for k,v in [item.split('=',1)]}
                        if fields.get('pattern')=='MAP' and fields.get('mode','AUTO')!='FUZZY':needs_map=True
            if needs_map:
                name=str(values.get('toolchain_texture_map') or '')
                if not name:raise ValueError('Toolchain MAP: Bild im Dateimenue auswaehlen')
                before=_revision(root,name)
                _check_image_revision(str(values.get('toolchain_texture_map_revision') or ''), before)
                if before[4]>16*1024*1024:raise ValueError('Toolchain MAP image exceeds 16 MiB')
                map_copy,map_revision,_=_copy_snapshot(root,name,request_id,'map',expected_revision=before,max_bytes=16*1024*1024,expected_sha256=str(values.get('toolchain_texture_map_hash') or ''))
    except BaseException:
        if not had_snapshot:
            try: discard_snapshot(os.path.dirname(os.path.abspath(root).rstrip('/')), request_id)
            except OSError: logging.exception('could not remove incomplete queue snapshot')
        raise
    body = {'schema': 1, 'data': {'values': values, 'source': source,
                                 'revision': revision, 'map_revision': map_revision,
                                 'preset_revision': preset_revision, 'source_copy': source_copy,
                                 'map_copy': map_copy, 'preset_copy': preset_copy}}
    text = json.dumps(body, ensure_ascii=True, sort_keys=True, allow_nan=False)
    if len(text.encode('utf-8')) > MAX_PAYLOAD:
        raise ValueError('request too large')
    path = os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')), '.r2-generator-queue.sqlite3')
    fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError('unsafe queue database')
        os.fchmod(fd, 0o600)
    finally:
        os.close(fd)
    db = sqlite3.connect(path, timeout=5)
    try:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('CREATE TABLE IF NOT EXISTS jobs '
                   '(id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, '
                   'state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, '
                   'detail TEXT NOT NULL DEFAULT "")')
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT kind,payload FROM jobs WHERE id=?', (request_id,)).fetchone()
        if row:
            if row != ('intake:' + kind, text):
                raise ValueError('request id already used')
        else:
            count = normal_pending_count(db)
            if count >= MAX_PENDING:
                raise ValueError('queue full')
            now = time.time()
            db.execute('INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,?,?,?)',
                       (request_id, 'intake:' + kind, text, 'queued', now, now))
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()
    return request_id


def _catalog_fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
    try:os.fsync(fd)
    finally:os.close(fd)


def _read_catalog_report(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        st=os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>MAX_CATALOG_REPORT_BYTES:
            raise ValueError('unsafe catalog report')
        raw=stream.read(MAX_CATALOG_REPORT_BYTES+1)
        end=os.fstat(stream.fileno())
        identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if (len(raw)>MAX_CATALOG_REPORT_BYTES or len(raw)!=st.st_size or
                identity(st)!=identity(end) or identity(os.stat(path,follow_symlinks=False))!=identity(st)):
            raise ValueError('catalog report changed while reading')
    doc=json.loads(raw)
    if not isinstance(doc,dict):raise ValueError('invalid catalog report')
    return doc


def update_strict_reports(root, updates):
    """Update one plan's plate receipts under a cross-process lock."""
    if not updates: return
    plan = updates[0][0].get('plan', '')
    if not re.fullmatch(r'Teileplan-[0-9a-f]{32}', str(plan)):
        raise ValueError('invalid strict report plan')
    for payload, jid, state, result, reason in updates:
        if (payload.get('plan') != plan or not re.fullmatch(r'[0-9a-f]{32}', str(jid)) or
                state not in ('DONE', 'FAILED', 'CANCELLED', 'INTERRUPTED', 'QUEUED')):
            raise ValueError('invalid strict report update')
    folder = os.path.join(root, 'Bricks', plan)
    for path in (os.path.join(root, 'Bricks'), folder):
        if os.path.islink(path) or not os.path.isdir(path):
            raise ValueError('unsafe strict report directory')
    lock_path = os.path.join(folder, '.report.lock')
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError('unsafe strict report lock')
        fcntl.flock(fd, fcntl.LOCK_EX)
        report = os.path.join(folder, 'manifest.json')
        rfd = os.open(report, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0))
        with os.fdopen(rfd, 'r', encoding='utf8') as stream:
            st = os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > MAX_CATALOG_REPORT_BYTES:
                raise ValueError('unsafe strict report')
            document = json.load(stream)
        plates = document.get('plates')
        if document.get('schema') != 'r2-strict-source-plates/1' or not isinstance(plates, list):
            raise ValueError('invalid strict report contents')
        changed = False
        for payload, jid, state, result, reason in updates:
            number = payload.get('number')
            if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= len(plates):
                raise ValueError('invalid strict report number')
            item = plates[number-1]
            if item.get('job_id') != jid:
                raise ValueError('strict report job mismatch')
            if state == 'QUEUED' and item.get('status') == 'DONE':
                continue  # A completed receipt lets the resumed worker reuse its outputs.
            if item.get('status') != state: changed = True
            item['status'] = state
            if result is not None:
                files = [os.path.relpath(path, root).replace(os.sep, '/') for path in result]
                if item.get('files') != files: changed = True
                item['files'] = files
            if reason and item.get('reason') != str(reason)[:500]:
                item['reason'] = str(reason)[:500]; changed = True
            elif state in ('QUEUED','DONE') and 'reason' in item:
                del item['reason']; changed = True
            if state in ('FAILED','CANCELLED','INTERRUPTED') and document.get('complete_requested_bom') is not False:
                document['complete_requested_bom'] = False; changed = True
        if any(u[2] in ('QUEUED','DONE') for u in updates):
            complete = not document.get('missing_parts') and not any(
                p.get('status') in ('WAITING','FAILED','CANCELLED') or p.get('failed_plates') for p in document.get('pending_parts',[])) and not any(
                p.get('status') in ('FAILED','CANCELLED','INTERRUPTED') for p in plates)
            if document.get('complete_requested_bom') != complete:
                document['complete_requested_bom'] = complete; changed = True
        if not changed:
            _catalog_fsync_dir(folder)
            return
        raw = (json.dumps(document, ensure_ascii=True, indent=2) + '\n').encode()
        tmpfd, tmp = tempfile.mkstemp(prefix='.report-', dir=folder)
        try:
            with os.fdopen(tmpfd, 'wb') as stream:
                stream.write(raw); stream.flush(); os.fsync(stream.fileno())
            os.replace(tmp, report)
            _catalog_fsync_dir(folder)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
    finally:
        os.close(fd)


def update_strict_report(root, payload, jid, state, result=None, reason=None):
    """Update a receipt; queue state remains authoritative if storage fails."""
    update_strict_reports(root, [(payload,jid,state,result,reason)])


def sync_strict_states(root, records, state, reason):
    """Best-effort projections, one write per plan after a queue transition."""
    groups = {}
    for jid, kind, text in records:
        if kind != 'strictsource': continue
        try:
            payload = json.loads(text)['data']
            groups.setdefault(payload['plan'], []).append((payload,jid,state,None,reason))
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            logging.exception('invalid strict plate report reference')
    for updates in groups.values():
        try: update_strict_reports(root, updates)
        except FileNotFoundError:
            pass  # The user may have removed an old report deliberately.
        except (OSError, ValueError, TypeError, KeyError):
            logging.exception('strict plate report update deferred')


def sync_strict_cancels(root, records, reason):
    sync_strict_states(root, records, 'CANCELLED', reason)


def sync_strict_cancel(root, record, reason):
    sync_strict_cancels(root, [record], reason)


def cancel_saved(root):
    """Durably cancel saved waiting records. Running jobs are untouched."""
    path = os.path.join(os.path.dirname(os.path.abspath(root).rstrip('/')), '.r2-generator-queue.sqlite3')
    fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError('unsafe queue database')
        os.fchmod(fd, 0o600)
    finally:
        os.close(fd)
    db = sqlite3.connect(path, timeout=5)
    try:
        db.execute('PRAGMA synchronous=FULL')
        db.execute('PRAGMA journal_mode=DELETE')
        db.execute('CREATE TABLE IF NOT EXISTS jobs '
                   '(id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, '
                   'state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, '
                   'detail TEXT NOT NULL DEFAULT "")')
        db.execute('BEGIN IMMEDIATE')
        cutoff = db.execute('SELECT coalesce(max(rowid),0) FROM jobs').fetchone()[0]
        records = list(db.execute("SELECT id,kind,payload FROM jobs WHERE state='queued' AND rowid<=?", (cutoff,)))
        ids = [r[0] for r in records]
        cur = db.execute("UPDATE jobs SET state='cancelled',updated=?,detail=? "
                         "WHERE state='queued' AND rowid<=?",
                         (time.time(), 'cancelled by intake barrier', cutoff))
        count = cur.rowcount
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='job_retries'").fetchone():
            db.executemany('DELETE FROM job_retries WHERE job_id=?', [(jid,) for jid in ids])
        db.commit()
        sync_strict_cancels(root, records, 'cancelled by intake barrier')
        sync_catalog_terminal(root, records, 'CANCELLED', 'cancelled by intake barrier')
        for jid in ids:
            try: discard_snapshot(os.path.dirname(os.path.abspath(root).rstrip('/')), jid)
            except OSError: logging.exception('could not remove cancelled queue snapshot')
            try: discard_output_stage(root,jid)
            except (OSError,ValueError): logging.exception('could not remove cancelled output spool')
            try: discard_tree_stage(root,jid)
            except (OSError,ValueError): logging.exception('could not remove cancelled tree spool')
        return count, cutoff
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def load_catalog_rows(root, descriptor, job_id, tick=None):
    """Read one job-owned basket and verify its accepted content hash."""
    if not isinstance(descriptor,dict) or not re.fullmatch(r'[0-9a-f]{64}',str(descriptor.get('sha256',''))):
        raise ValueError('invalid saved catalog basket')
    ref=descriptor.get('ref')
    if not isinstance(ref,str) or ref.split('/')[0]!=job_id:
        raise ValueError('catalog basket belongs to another job')
    path=resolve_snapshot(root,ref)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'rb') as stream:
        st=os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size>MAX_CATALOG_SNAPSHOT_BYTES:
            raise ValueError('saved catalog basket is unsafe or too large')
        digest=hashlib.sha256();chunks=[];size=0
        while True:
            block=stream.read(1024*1024)
            if not block:break
            if tick:tick()
            size+=len(block)
            if size>MAX_CATALOG_SNAPSHOT_BYTES:raise ValueError('saved catalog basket too large')
            digest.update(block);chunks.append(block)
        end=os.fstat(stream.fileno())
        identity=lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
        if identity(st)!=identity(end) or digest.hexdigest()!=descriptor['sha256']:
            raise ValueError('saved catalog basket changed after acceptance')
    basket=json.loads(b''.join(chunks))
    if basket.get('domain')!='bricks' or not isinstance(basket.get('parts'),list) or not basket['parts']:
        raise ValueError('invalid saved catalog basket')
    return basket['parts']



# On-demand, per-folder LCD browsing. No full-tree mirror, filesystem watcher
# or root alias is required; each request enumerates only the current folder.
_BROWSE_CHARS = frozenset('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _-.()[]+')
_BROWSE_LIMIT = 100000


def _browse_component(name):
    return (isinstance(name,str) and 0 < len(name) <= 255 and not name.startswith('.')
            and all(c in _BROWSE_CHARS for c in name))


def _browse_path(path):
    if not isinstance(path,str) or len(path)>512 or path.startswith('/'):
        raise ValueError('invalid browser path')
    if path and not all(_browse_component(p) for p in path.split('/')):
        raise ValueError('invalid browser path')
    return path


def output_browser_page(root, path='', cursor='', direction='next'):
    """Read at most eight file/folder rows, without following symlinks.

    Keyset navigation bounds memory even for large folders. Concurrent changes
    can move rows between pages, but a displayed row always names its actual
    path. Files are not opened or selected by this reader.
    """
    import heapq
    path = _browse_path(path)
    if direction not in ('next','prev'):
        raise ValueError('invalid browser direction')
    if cursor:
        if len(cursor)<3 or cursor[:2] not in ('D:','F:') or not _browse_component(cursor[2:]):
            raise ValueError('invalid browser cursor')
    elif direction=='prev':
        raise ValueError('missing browser cursor')
    def key(kind,name):return (0 if kind=='D' else 1,name.casefold(),name)
    bound=key(cursor[0],cursor[2:]) if cursor else None
    # Walk relative to directory descriptors.  A path-based lstat followed by
    # scandir lets a concurrent rename substitute a symlink between the two.
    # The configured SD root itself may intentionally be a symlink.
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    folder_fd = os.open(os.path.abspath(root), os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in path.split('/') if path else ():
            next_fd = os.open(part, flags, dir_fd=folder_fd)
            os.close(folder_fd)
            folder_fd = next_fd
    except BaseException:
        os.close(folder_fd)
        raise
    lowest=highest=None
    count=0
    def candidates():
        nonlocal count,lowest,highest
        with os.scandir(folder_fd) as entries:
            for entry in entries:
                count+=1
                if count>_BROWSE_LIMIT:raise ValueError('browser folder entry limit exceeded')
                name=entry.name
                if not _browse_component(name) or len(path)+len(name)+1>512:
                    continue
                try:
                    if entry.is_dir(follow_symlinks=False):
                        kind='D'
                    elif (entry.is_file(follow_symlinks=False) and name.endswith(('.gcode','.gco','.g'))
                          and not name.lower().endswith(('.obj.gcode','.stl.gcode'))
                          and not _preview_data.is_preview_at(name, dir_fd=folder_fd)):
                        kind='F'
                    else:continue
                except FileNotFoundError:
                    continue
                k=key(kind,name)
                lowest=k if lowest is None or k<lowest else lowest
                highest=k if highest is None or k>highest else highest
                if bound is None or (k>bound if direction=='next' else k<bound):
                    yield (k,kind,name)
    try:
        selected=(heapq.nsmallest(8,candidates()) if direction=='next' else
                  sorted(heapq.nlargest(8,candidates())))
        rows=[[kind,name] for _,kind,name in selected]
        has_prev=bool(selected and lowest is not None and lowest<selected[0][0])
        has_next=bool(selected and highest is not None and highest>selected[-1][0])
        return rows,has_prev,has_next
    finally:
        os.close(folder_fd)

def catalog_page(root, key, kind, offset):
    """Read one small, sanitized page from the currently displayed plan.

    This runs on the intake worker, never in Klipper's reactor. The report is
    data, and neither paths nor strings in it become executable G-code.
    """
    if (kind not in ('missing','pending') or type(offset) is not int or offset < 0 or
        not re.fullmatch(r'(?:Teileplan|Batch)-[0-9a-f]{32}',str(key))):
        raise ValueError('invalid catalog page request')
    root=os.path.abspath(root)
    pointer=os.path.join(os.path.dirname(root.rstrip('/')),'.r2-catalog-current.json')
    fd=os.open(pointer,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'r',encoding='utf8') as stream:
        pointer_st=os.fstat(stream.fileno())
        if not stat.S_ISREG(pointer_st.st_mode) or pointer_st.st_size>4096:raise ValueError('unsafe catalog pointer')
        current=json.load(stream)
    rel=current.get('plan','')
    if (current.get('root')!=os.path.basename(root) or
        not re.fullmatch(r'(?:Bricks/Teileplan|BricksPractical/Batch)-[0-9a-f]{32}/manifest\.json',str(rel)) or
        rel.split('/')[1]!=key):raise ValueError('catalog plan is no longer selected')
    parts=rel.split('/')
    for i in range(1,len(parts)):
        path=os.path.join(root,*parts[:i])
        if os.path.islink(path) or not os.path.isdir(path):raise ValueError('unsafe catalog directory')
    path=os.path.join(root,*parts)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
    with os.fdopen(fd,'r',encoding='utf8') as stream:
        st=os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size>MAX_CATALOG_REPORT_BYTES:
            raise ValueError('unsafe or oversized catalog report')
        doc=json.load(stream)
    def entries():
        if kind=='missing':
            yield from doc.get('missing_parts',[])
        else:
            for item in doc.get('pending_parts',[]):
                if item.get('status') in ('WAITING','FAILED','CANCELLED') or item.get('failed_plates'):
                    yield item
            for plate in doc.get('plates',[]):
                if plate.get('status') in ('FAILED','CANCELLED'):
                    yield dict(job_id=plate.get('job_id'),part='Platte'+str(plate.get('number','')),
                               color='0',quantity=len(plate.get('instances',[])) or 1,status=plate['status'])
    total=sum(1 for _ in entries())
    offset=min((offset//8)*8,((max(0,total-1))//8)*8)
    # The journal, not the report projection, is authoritative for retries.
    # Read only this page off the Klipper reactor, so a large plan remains
    # bounded and the wait time survives both a restart and report failures.
    page=[]
    for index,item in enumerate(entries()):
        if index<offset:continue
        if index>=offset+8:break
        page.append(item)
    retries={}
    if kind=='pending':
        ids=[str(x.get('job_id','')) for x in page if re.fullmatch(r'[0-9a-f]{32}',str(x.get('job_id','')))]
        dbpath=os.path.join(os.path.dirname(root.rstrip('/')),'.r2-generator-queue.sqlite3')
        if ids and os.path.isfile(dbpath) and not os.path.islink(dbpath):
            try:
                from pathlib import Path
                db=sqlite3.connect(Path(dbpath).as_uri()+'?mode=ro',uri=True,timeout=1)
                try:
                    query=('SELECT j.id,j.state,j.detail,r.attempts,r.due FROM jobs j '
                           'LEFT JOIN job_retries r ON r.job_id=j.id WHERE j.id IN ('+','.join('?' for _ in ids)+')')
                    retries={row[0]:row[1:] for row in db.execute(query,ids)}
                finally:db.close()
            except (OSError,sqlite3.Error):
                logging.exception('catalog retry page unavailable')
    rows=[]
    for item in page:
        part=re.sub(r'[^A-Za-z0-9._-]','',str(item.get('part','')))[:24] or 'Teil'
        color=re.sub(r'[^0-9]','',str(item.get('color','')))[:6] or '0'
        qty=max(0,min(int(item.get('quantity',0)),100000))
        if kind=='missing':rows.append('%sx %s C%s'%(qty,part,color))
        else:
            jid=str(item.get('job_id',''))
            if not re.fullmatch(r'[0-9a-f]{32}',jid):
                rows.append(['','Ungültiger Eintrag']);continue
            status=item.get('status','WAITING')
            prefix='Abbr ' if status=='CANCELLED' else ('Fehl ' if status=='FAILED' or item.get('failed_plates') else '')
            suffix=''
            info=retries.get(jid)
            if status=='WAITING' and info and (info[2] or info[1]):
                state,reason,attempts,due=info
                if state=='queued':
                    reason=str(reason or '')
                    if reason.startswith(('Catalogue network failed','Catalogue HTTP')):prefix='Netz '
                    else:prefix='Erneut '
                    remaining=max(0,int(float(due or 0)-time.time()+0.999))
                    suffix=' %ds'%remaining if remaining else ' jetzt'
                elif state=='running':prefix='Arbeitet '
            rows.append([jid,'%s%sx %s C%s%s'%(prefix,qty,part,color,suffix)])
    return offset,total,rows


class QueueIntake:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.reactor = self.printer.get_reactor()
        self.gcode = self.printer.lookup_object('gcode')
        self.pending = queue.Queue(maxsize=128)
        self.root = None
        self.printer.register_event_handler('klippy:connect', self.connect)
        self.gcode.register_command('_GEN_QUEUE_INTAKE', self.cmd_submit)
        self.gcode.register_command('_GEN_QUEUE_BARRIER', self.cmd_barrier)
        self.gcode.register_command('_GEN_CATALOG_PAGE', self.cmd_catalog_page)
        self.gcode.register_command('_GEN_BROWSE_PAGE', self.cmd_browse_page)
        threading.Thread(target=self.worker, name='r2-intake', daemon=True).start()

    def connect(self):
        sd = self.printer.lookup_object('virtual_sdcard', None)
        if sd is None or not getattr(sd, 'sdcard_dirname', None):
            raise self.printer.config_error('R2 queue requires virtual_sdcard')
        self.root = os.path.abspath(sd.sdcard_dirname)

    def cmd_submit(self, gcmd):
        kind = gcmd.get('KIND', '').lower()
        if kind not in ('range', 'blocks', 'texture', 'scale', 'twist', 'mirror', 'cake', 'mold', 'toolchain', 'stencil', 'litho', 'colorpic', 'plot', 'stringart', 'giftbox', 'shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'framelist', 'bricks', 'figures', 'brickkit', 'labels', 'botanicals', 'filefix', 'obj', 'optimized', 'catalogplan', 'statusplot', 'plotcal', 'resonance', 'bridge') or not self.root:
            raise gcmd.error('R2 queue unavailable or unsupported request')
        # Copy only bounded primitives, never hold Klipper status objects in the
        # worker. SAVE_VARIABLE commands before this call have already executed.
        variables = self.printer.lookup_object('save_variables').get_status(self.reactor.monotonic())['variables']
        if kind == 'catalogplan':
            settings=variables.get('catalog_gcode_request')
            if not isinstance(settings,dict):raise gcmd.error('Praxis settings missing')
            values={'action':gcmd.get('ACTION','').lower(), 'snapshot':gcmd.get('SNAPSHOT',''),
                    'set':gcmd.get('SET',''),
                    'count':gcmd.get_int('COUNT',1,minval=1,maxval=24),
                    'settings':json.dumps(settings,ensure_ascii=True,sort_keys=True,allow_nan=False),
                    'ram_mb':max(160,min(1000,int(variables.get('catalog_gcode_ram',256))))}
            jid=uuid.uuid4().hex
            try:self.pending.put_nowait((self.root,kind,values,jid))
            except queue.Full:raise gcmd.error('R2 intake full - preparation NOT saved')
            gcmd.respond_info('[queue] Praxis preparation pending storage - source not yet accepted')
            return
        prefix = {'range': 'range_', 'blocks': 'blocks_', 'texture': 'texture_',
                  'scale': 'scale_', 'twist': 'twist_', 'mirror': 'mirror_', 'cake': 'cake_', 'mold': 'mold_', 'toolchain': 'toolchain_', 'stencil': 'stencil_', 'litho': 'litho_', 'colorpic': 'colorpic_', 'plot': 'plot_', 'stringart': 'stringart_', 'giftbox': 'giftbox_', 'shape': 'shape_', 'seal': 'seal_', 'ties': 'tie_', 'angles': 'angle_', 'moldblank': 'mold_', 'frame': 'frame_', 'framelist': 'framelist_', 'bricks': 'brick_', 'figures': 'figures_', 'brickkit': 'brickkit_', 'labels': 'label_', 'botanicals': 'botanical_', 'filefix': 'filefix_', 'obj': 'obj_', 'optimized': 'opt_', 'statusplot': 'statusplot_', 'plotcal': 'plotcal_', 'resonance': 'reso_', 'bridge': 'bridge_'}[kind]
        values = {str(k): v for k, v in variables.items()
                  if str(k).startswith(prefix) or k in ('material', 'gen_version')}
        if kind == 'bridge':
            values={str(k):v for k,v in variables.items() if str(k).startswith('bridge_') or k=='material'}
        elif kind == 'resonance':
            axis=gcmd.get('AXIS','BOTH').upper();mode=gcmd.get('MODE','PRINT').upper()
            if axis not in ('X','Y') or mode not in ('PRINT','PLOT'):
                raise gcmd.error('invalid resonance axis or mode')
            try:
                config=self.printer.lookup_object('configfile').get_status(self.reactor.monotonic())['settings']
                save_path=str(config.get('resonance_tester',{}).get('save_path','') or '')
                scv=float(config.get('printer',{}).get('square_corner_velocity',5))
                if not math.isfinite(scv) or not 0 <= scv <= 100: raise ValueError('invalid square corner velocity')
            except (AttributeError,KeyError,TypeError,ValueError):
                raise gcmd.error('Resonance NOT saved - machine configuration unavailable')
            values={key:variables[key] for key in PLOT_SETTING_KEYS if key in variables}
            values.update(reso_axis=axis,reso_mode=mode,reso_save_path=save_path,reso_scv=scv,material=variables.get('material','PLA'))
        elif kind == 'statusplot':
            values = {'statusplot_snapshot': snapshot_plot_status(self.printer, self.reactor.monotonic(), variables)}
        elif kind == 'range':
            values = {'range_src': gcmd.get('SOURCE'),
                      'range_start': gcmd.get_int('START', minval=1),
                      'range_end': gcmd.get_int('END', minval=1),
                      'range_floor': gcmd.get_int('FLOOR', 0, minval=0),
                      'range_top': gcmd.get_int('TOP', 0, minval=0),
                      'range_brim': gcmd.get_int('BRIM', 0, minval=0),
                      'range_floor_shape': gcmd.get_int('FLOOR_SHAPE', 0),
                      'range_floor_fill': gcmd.get_int('FLOOR_FILL', 0),
                      'range_top_shape': gcmd.get_int('TOP_SHAPE', 0),
                      'range_top_fill': gcmd.get_int('TOP_FILL', 1),
                      'range_floor_hole': gcmd.get_float('FLOOR_HOLE', 0., minval=0.),
                      'range_top_hole': gcmd.get_float('TOP_HOLE', 0., minval=0.),
                      'range_floor_hole_kind': gcmd.get('FLOOR_HOLE_KIND','ROUND').upper(),
                      'range_top_hole_kind': gcmd.get('TOP_HOLE_KIND','ROUND').upper(),
                      'range_floor_hole_sides': gcmd.get_int('FLOOR_HOLE_SIDES',6,minval=3,maxval=64),
                      'range_top_hole_sides': gcmd.get_int('TOP_HOLE_SIDES',6,minval=3,maxval=64),
                      'range_coin3d_on': gcmd.get_int('COIN3D',0,minval=0,maxval=1),
                      'range_coin3d_bead': gcmd.get_float('COIN3D_BEAD',.45),
                      'range_coin3d_depth': gcmd.get_float('COIN3D_DEPTH',2.),
                      'range_coin3d_clear': gcmd.get_float('COIN3D_CLEAR',.2),
                      'range_coin3d_layer': gcmd.get_float('COIN3D_LAYER',.2),
                      'range_coin3d_hopmode': gcmd.get_int('COIN3D_HOPMODE',0,minval=0,maxval=2),
                      'range_coin3d_hop': gcmd.get_float('COIN3D_HOP',.4),
                      'range_coin3d_zmax': gcmd.get_float('COIN3D_ZMAX',0.)}
            if values['range_coin3d_on']:
                nums=[values['range_coin3d_'+x] for x in ('bead','depth','clear','layer','hop','zmax')]
                bead,depth,gap,layer,hop,zmax=nums
                mode=values['range_coin3d_hopmode']
                if (values['range_top_hole_kind']!='COIN' or not all(math.isfinite(x) for x in nums)
                    or not 0<bead<=5 or not 0<depth<=100 or not 0<=gap<=5 or not 0<layer<=5
                    or mode not in (1,2) or (mode==2 and (not 0<hop<=3 or not 0<zmax<=10000))):
                    raise gcmd.error('invalid Range 3D COIN assumptions or missing COIN top')
            if any(values[k] not in ('OFF','ROUND','POLYGON','COIN') for k in ('range_floor_hole_kind','range_top_hole_kind')):
                raise gcmd.error('invalid Range hole type')
            if values['range_end'] < values['range_start']:
                raise gcmd.error('R2 range end precedes start')
        elif kind == 'blocks':
            values = {'blocks_src': gcmd.get('SOURCE'),
                      'blocks_x': gcmd.get_float('X', minval=1., maxval=8.),
                      'blocks_y': gcmd.get_float('Y', minval=1., maxval=8.),
                      'blocks_z': gcmd.get_float('Z', minval=1., maxval=8.),
                      'blocks_include_all': gcmd.get_int('ALL', 0, minval=0, maxval=1),
                      'blocks_output': gcmd.get('OUTPUT', 'PRINT').upper(),
                      'material': variables.get('material', 'PLA')}
        elif kind == 'scale':
            values = {'scale_file': gcmd.get('SOURCE'),
                      'x': gcmd.get_float('X', minval=25., maxval=300.),
                      'y': gcmd.get_float('Y', minval=25., maxval=300.),
                      'top_x': gcmd.get_float('TOP_X', 0.),
                      'top_y': gcmd.get_float('TOP_Y', 0.),
                      'mid_x': gcmd.get_float('MID_X', 0.),
                      'mid_y': gcmd.get_float('MID_Y', 0.),
                      'mid_pos': gcmd.get_float('MID_POS', 50.),
                      'curve': gcmd.get('CURVE', 'bezier')}
            for i in (2,3,4):
                for suffix,default in (('on',0),('x',100),('y',100),('pos',{2:25,3:50,4:75}[i]),('curve','bezier')):
                    values['point%d_%s'%(i,suffix)] = variables.get('scale_xy_point%d_%s'%(i,suffix),default)
            values['top_curve']=variables.get('scale_xy_top_curve')
        elif kind == 'twist':
            values = {'twist_file': gcmd.get('SOURCE'), 'deg': gcmd.get_float('DEG', minval=-720., maxval=720.)}
        elif kind == 'mirror':
            values = {'mirror_file': gcmd.get('SOURCE'), 'axis': gcmd.get('AXIS'), 'obj': gcmd.get('OBJ', '')}
        elif kind in ('shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'labels'):
            values = {str(k): v for k, v in variables.items()
                      if str(k).startswith(prefix) or k in ('material', 'gen_version')}
        elif kind == 'framelist':
            values = {}
        elif kind == 'optimized':
            snap = variables.get('opt_snap')
            if not isinstance(snap, dict):
                raise gcmd.error('optimized copy has no tuning snapshot')
            values = {'opt_src': gcmd.get('SOURCE'),
                      'opt_snap_json': json.dumps(snap, ensure_ascii=True, sort_keys=True, allow_nan=False)}
        elif kind == 'obj':
            values = {'obj_src': gcmd.get('SOURCE')}
        elif kind == 'filefix':
            what = gcmd.get('WHAT', '').upper()
            if what not in ('RETRACT', 'VOL', 'FLOWCAP', 'TRAVEL', 'TRAVELACC', 'SEGMENTS', 'QUALITY', 'SPEED'):
                raise gcmd.error('unsupported file fix')
            values = {'filefix_src': gcmd.get('SOURCE'), 'filefix_what': what,
                      'flowcap_limit': variables.get('flowcap_limit', 12.0),
                      'travelaccel_value': variables.get('travelaccel_value', 8000),
                      'travel_speed': variables.get('travel_speed', 0)}
        elif kind == 'botanicals':
            values = {str(k): v for k, v in variables.items()
                      if str(k).startswith('botanical_') or k == 'bricks_layer_h'}
        elif kind == 'brickkit':
            values = {str(k): v for k, v in variables.items()
                      if str(k).startswith('brickkit_') or k in ('bricks_layer_h', 'material', 'gen_version')}
        elif kind in ('bricks', 'figures'):
            values = {str(k): v for k, v in variables.items()
                      if str(k).startswith(prefix) or k in ('bricks_layer_h', 'material', 'gen_version')}
        elif kind == 'giftbox':
            values = {str(k): v for k, v in variables.items()
                      if str(k).startswith('giftbox_') or k == 'material'}
        elif kind == 'stringart':
            keys = ('stringart_pattern', 'stringart_diameter', 'stringart_anchors', 'stringart_lines',
                    'stringart_shape', 'stringart_w', 'stringart_h', 'stringart_ringh', 'stringart_arc')
            values = {key: variables[key] for key in keys if key in variables}
            values.update(stringart_pattern=gcmd.get_int('PATTERN', 0, minval=0, maxval=1),
                          stringart_src=gcmd.get('SOURCE', ''), stringart_src_rev=gcmd.get('SOURCE_REV', ''),
                          material=variables.get('material', 'PLA'))
        elif kind == 'plotcal':
            values = {key: variables[key] for key in PLOT_SETTING_KEYS if key in variables}
        elif kind == 'plot':
            values = {key: variables[key] for key in PLOT_SETTING_KEYS if key in variables}
            values['plot_src'] = gcmd.get('SOURCE')
            values['plot_as_text'] = gcmd.get_int('TEXT', 0, minval=0, maxval=1)
        elif kind in ('litho', 'colorpic'):
            # Every image setting is independently snapshotted at this command.
            values = {str(k): v for k, v in variables.items()
                      if str(k).startswith('litho_' if kind == 'litho' else 'colorpic_')
                      or k in ('material', 'gen_version', 'stamp_algorithm', 'stamp_speckle_area', 'stamp_grow_mm')}
            values.update(litho_file=gcmd.get('SOURCE'), litho_file_rev=gcmd.get('SOURCE_REV', ''))
        elif kind == 'stencil':
            defaults = {'stencil_mode': 'SPRAY', 'stencil_algorithm': 'LINEAR',
                'stencil_steps': 3, 'stencil_size': 100., 'stencil_layer_h': .2,
                'stencil_thick': .8, 'stencil_frame': 8., 'stencil_hole': 4.2,
                'stencil_speckle_area': 0., 'stencil_negative': False,
                'material': 'PLA', 'gen_version': 1}
            values = {key: variables.get(key, default) for key, default in defaults.items()}
            values.update(stencil_file=gcmd.get('SOURCE'), stencil_file_rev=gcmd.get('SOURCE_REV', ''))
        elif kind == 'toolchain':
            picked_map, picked_revision, picked_hash = _confirmed_browser_selection(variables)
            explicit_map = str(variables.get('texture_map') or '')
            values = {'toolchain_file': gcmd.get('SOURCE'),
                      'toolchain_preset': gcmd.get('PRESET', ''),
                      'toolchain_chain': str(variables.get('toolchain_chain', '')),
                      'toolchain_texture_map': explicit_map or picked_map,
                      'toolchain_texture_map_revision': '' if explicit_map else picked_revision,
                      'toolchain_texture_map_hash': '' if explicit_map else picked_hash,
                      'gen_out': variables.get('gen_out', 0)}
        elif kind == 'mold':
            # Snapshot only the values the mold engine actually consumes.
            defaults = {'mold_wall': 5., 'mold_gap': .15, 'mold_pour': 8.,
                        'mold_funnel': 'CONICAL', 'mold_vent': 2.5,
                        'mold_pin': 3., 'mold_draft': 0., 'mold_surface': 'STANDARD',
                        'mold_layout': 'AUTO', 'mold_part': 'BOTH', 'mold_plane': 'AUTO',
                        'mold_zoff': 0., 'mold_sectors': 0, 'mold_sec_half': 'AUTO',
                        'mold_master': False, 'material': 'PLA', 'gen_version': 1}
            values = {key: variables.get(key, default) for key, default in defaults.items()}
            values['mold_file'] = gcmd.get('SOURCE')
        elif kind == 'cake':
            values = {'cake_file': gcmd.get('SOURCE'),
                      'pitch': gcmd.get_float('PITCH', minval=-90., maxval=90.),
                      'roll': gcmd.get_float('ROLL', minval=-90., maxval=90.),
                      'z_offset': gcmd.get_float('Z'), 'part': gcmd.get('PART'),
                      'reorient': gcmd.get_int('REORIENT', 0, minval=0, maxval=1)}
        else:
            from r2_output_names import tex_marker
            name_preset = str(gcmd.get('NAMEPRESET', 'NONE') or 'NONE')
            name_saved = gcmd.get_int('NAMESAVED', 1, minval=0, maxval=1)
            hint = (str(variables.get('texture_preset_name') or '') if name_saved else
                    (name_preset if name_preset != 'NONE' else ''))
            hint = tex_marker(hint)[3:][:48] if hint else ''
            values = {'texture_file': gcmd.get('SOURCE'),
                      'texture_preset_name': hint,
                      'texture_mode': gcmd.get('MODE'),
                      'texture_pattern': gcmd.get('PATTERN'),
                      'texture_fuzzy_thick': gcmd.get_float('THICK'),
                      'texture_fuzzy_density': gcmd.get_float('DENSITY'),
                      'texture_scale': gcmd.get_float('SCALE'),
                      'texture_amp': gcmd.get_float('AMP'),
                      'texture_delta': gcmd.get_float('DELTA', 0.0),
                      'texture_zsize': gcmd.get_float('ZSIZE'),
                      'texture_seed': gcmd.get_int('SEED'),
                      'texture_map': gcmd.get('MAP', ''),
                      'texture_map_revision': gcmd.get('MAPREV', ''),
                      'texture_map_hash': gcmd.get('MAPHASH', ''),
                      'texture_map_mode': gcmd.get('MAPMODE', 'TILE'),
                      'texture_map_pos': gcmd.get('MAPPOS', 'CENTER'),
                      'texture_tilt': gcmd.get_int('TILT', 0, minval=0, maxval=1),
                      'texture_blur': gcmd.get_float('BLUR', 0.),
                      'texture_top': gcmd.get_int('TOP', 0, minval=0, maxval=1),
                      'texture_dir': gcmd.get('DIR', 'OUT'),
                      'gen_version': gcmd.get_int('VERSION', 1, minval=1, maxval=99)}
        # Preset shelves are UI state, not generator parameters. Prefix-based
        # snapshots otherwise include their dictionaries (e.g. figures_user_presets)
        # and reject every later request as an unsupported value. Do not remove
        # or coerce any other unexpected value: the validation below must fail it.
        values.pop(prefix + 'user_presets', None)
        if kind in ('shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'bricks', 'figures', 'giftbox', 'labels', 'litho', 'colorpic', 'stencil', 'mold', 'brickkit'):
            try:
                temp_snapshot = snapshot_material_temperatures(self.printer, self.reactor.monotonic(), variables)
            except ValueError as exc:
                raise gcmd.error(str(exc))
            if temp_snapshot is not None:
                values['r2_material_temperatures'] = temp_snapshot
        machine=snapshot_machine(self.printer,self.reactor.monotonic())
        if kind == 'bridge' and machine is None:
            raise gcmd.error('Bridge NOT saved - bed/nozzle settings unavailable')
        if kind == 'resonance' and machine is None:
            raise gcmd.error('Resonance NOT saved - bed/nozzle settings unavailable')
        if kind == 'framelist' and machine is None:
            raise gcmd.error('Frame plate NOT saved - machine bed/nozzle settings unavailable')
        if machine is not None:values['r2_machine_snapshot']=machine
        if any(not isinstance(v, (str, int, float, bool, type(None))) for v in values.values()):
            raise gcmd.error('R2 queue request contains unsupported value')
        if len(json.dumps(values, ensure_ascii=True, allow_nan=False)) > MAX_PAYLOAD:
            raise gcmd.error('R2 queue request too large')
        jid = uuid.uuid4().hex
        try:
            self.pending.put_nowait((self.root, kind, values, jid))
        except queue.Full:
            raise gcmd.error('R2 intake full - request NOT saved')
        if kind == 'framelist':
            self.gcode.run_script_from_command('SET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=pending VALUE=True')
        gcmd.respond_info('[queue] %s %s pending storage - wait for saved confirmation' % (kind, jid))

    def cmd_barrier(self, gcmd):
        mode = gcmd.get('MODE', '').upper()
        if mode not in ('CLEAR', 'STOP') or not self.root:
            raise gcmd.error('R2 queue cancellation unavailable')
        try:
            self.pending.put_nowait((self.root, 'barrier', mode, uuid.uuid4().hex))
        except queue.Full:
            raise gcmd.error('R2 intake full - cancellation NOT saved')
        gcmd.respond_info('[queue] %s requested - waiting for storage' % mode)

    def cmd_catalog_page(self,gcmd):
        key=gcmd.get('KEY','')
        kind=gcmd.get('KIND','').lower()
        offset=gcmd.get_int('OFFSET',0,minval=0,maxval=1000000)
        revision=gcmd.get_int('REV',0,minval=0,maxval=2147483647)
        if not self.root or kind not in ('missing','pending') or not re.fullmatch(r'(?:Teileplan|Batch)-[0-9a-f]{32}',key):
            raise gcmd.error('Teileliste nicht verfuegbar')
        try:self.pending.put_nowait((self.root,'catalog_page',dict(key=key,kind=kind,offset=offset,revision=revision),uuid.uuid4().hex))
        except queue.Full:
            gcmd.respond_info('[Teileliste] Beschaeftigt - Seite erneut waehlen')
            return
        gcmd.respond_info('[Teileliste] Seite wird geladen')

    def cmd_browse_page(self,gcmd):
        path=gcmd.get('PATH','');cursor=gcmd.get('CURSOR','')
        direction=gcmd.get('DIR','next').lower()
        rev=gcmd.get_int('REV',0,minval=0,maxval=2147483647)
        try:
            _browse_path(path)
            if direction not in ('next','prev') or (cursor and (cursor[:2] not in ('D:','F:') or not _browse_component(cursor[2:]))):
                raise ValueError('invalid page cursor')
            if not self.root:raise ValueError('browser unavailable')
            self.pending.put_nowait((self.root,'browse_page',dict(path=path,cursor=cursor,direction=direction,revision=rev),uuid.uuid4().hex))
        except (ValueError,queue.Full):
            self.gcode.run_script_from_command('_GEN_BROWSE_ERROR REV=%d'%rev)
            gcmd.respond_info('[Dateien] Seite nicht geladen - erneut waehlen')
            return
        gcmd.respond_info('[Dateien] Seite wird geladen')

    def worker(self):
        try:
            os.nice(10)
        except OSError:
            pass
        while True:
            root, kind, values, jid = self.pending.get()
            try:
                if kind == 'browse_page':
                    import shlex
                    rows,prev,nxt=output_browser_page(root,values['path'],values['cursor'],values['direction'])
                    script=('_GEN_BROWSE_APPLY REV=%d PATH=%s PREV=%d NEXT=%d ROWS=%s' %
                            (values['revision'],shlex.quote(values['path']),prev,nxt,
                             shlex.quote(json.dumps(rows,ensure_ascii=True,separators=(',',':')))))
                    def apply_browser(eventtime,script=script):
                        try:self.gcode.run_script(script)
                        except Exception:logging.exception('browser page callback failed')
                    self.reactor.register_async_callback(apply_browser)
                elif kind == 'catalog_page':
                    import shlex
                    offset,total,rows=catalog_page(root,values['key'],values['kind'],values['offset'])
                    script=('CATALOG_PAGE_APPLY KEY=%s REV=%d KIND=%s OFFSET=%d TOTAL=%d ROWS=%s' %
                            (values['key'],values['revision'],values['kind'],offset,total,
                             shlex.quote(json.dumps(rows,ensure_ascii=True,separators=(',',':')))))
                    def apply_page(eventtime,script=script):
                        try:self.gcode.run_script(script)
                        except Exception:logging.exception('catalog page callback failed')
                    self.reactor.register_async_callback(apply_page)
                elif kind == 'barrier':
                    count, cutoff = cancel_saved(root)
                    def finish(eventtime, mode=values, count=count, cutoff=cutoff):
                        try:
                            self.gcode.run_script('_GEN_QUEUE_BARRIER_DONE MODE=%s CUTOFF=%d' % (mode, cutoff))
                            self.gcode.respond_info('[queue] %s saved - %d waiting records cancelled' % (mode, count))
                        except Exception:
                            logging.exception('R2 queue barrier callback failed')
                            self.gcode.respond_info('[queue] cancellation saved but watcher notification failed')
                    self.reactor.register_async_callback(finish)
                else:
                    persist(root, kind, values, jid)
                    if kind == 'catalogplan':
                        def prepared(eventtime, action=values.get('action')):
                            try:self.gcode.run_script('SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=pending VALUE=False')
                            except Exception:logging.exception('could not clear catalog pending')
                            message=('[queue] Set-Platten gespeichert - Start wartet auf sicheren Leerlauf' if action == 'set' else
                                     '[queue] Minifig preparation saved with frozen imported source' if action == 'minifig' else
                                     '[queue] Bricks preparation saved; remote source is not frozen until plate jobs are accepted')
                            self.gcode.respond_info(message)
                        self.reactor.register_async_callback(prepared)
                    elif kind == 'framelist':
                        def frame_saved(eventtime):
                            try:self.gcode.run_script('SET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=pending VALUE=False')
                            except Exception:logging.exception('could not clear frame pending')
                            self.gcode.respond_info('[queue] Frame plate saved with frozen list - waits for safe idle')
                        self.reactor.register_async_callback(frame_saved)
                    else:
                        message = ('[queue] Cake: 2 independent halves saved - wait for safe idle' if kind == 'cake' and str(values.get('part','')).upper() == 'BOTH' else '[queue] %s %s saved - waits for safe idle' % (kind, jid))
                        self.reactor.register_async_callback(lambda eventtime, msg=message: self.gcode.respond_info(msg))
            except Exception as exc:
                logging.exception('R2 queue intake operation failed for %s', jid)
                message = (('[Dateien] Ordner hat mehr als 100000 Eintraege' if str(exc) == 'browser folder entry limit exceeded' else
                            '[Dateien] Ordner nicht lesbar oder nicht mehr vorhanden') if kind=='browse_page' else
                           '[Teileliste] Seite nicht geladen - erneut waehlen' if kind=='catalog_page' else
                           ('[queue] Resonanz NICHT gespeichert: ' + ''.join(c if 32 <= ord(c) < 127 else ' ' for c in str(exc))[:180]) if kind=='resonance' else
                           '[queue] %s %s NOT confirmed - inspect queue before retry' % (kind, jid))
                try:
                    def failed(eventtime,msg=message,request_kind=kind,request_values=values):
                        if request_kind == 'browse_page':
                            try:self.gcode.run_script('_GEN_BROWSE_ERROR REV=%d'%request_values['revision'])
                            except Exception:logging.exception('browser error callback failed')
                        if request_kind == 'framelist':
                            try:self.gcode.run_script('SET_GCODE_VARIABLE MACRO=_FRAME_PLATE_UI VARIABLE=pending VALUE=False')
                            except Exception:logging.exception('could not clear frame pending')
                        if request_kind == 'catalogplan':
                            try:self.gcode.run_script('SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=pending VALUE=False')
                            except Exception:logging.exception('could not clear catalog pending')
                        self.gcode.respond_info(msg)
                    self.reactor.register_async_callback(failed)
                except Exception:
                    logging.exception('R2 queue confirmation unavailable for %s', jid)
            finally:
                self.pending.task_done()


def load_config(config):
    return QueueIntake(config)


def _finish_empty_catalog_plan(folder, doc):
    """Publish one non-overwriting empty file only after the whole plan is missing.

    Called under the receipt lock. A crash after linking but before the receipt
    update can safely replay the exact same bytes; unrelated files are untouched.
    """
    pending=doc.get('pending_parts') or []
    missing=doc.get('missing_parts') or []
    if (not doc.get('enable_empty_if_all_missing') or doc.get('empty_job') or
            not pending or not all(x.get('status')=='MISSING' for x in pending) or
            doc.get('plates') or doc.get('failed_parts') or not missing or
            any(type(x.get('quantity')) is not int or x['quantity']<1 for x in missing) or
            sum(x['quantity'] for x in missing)!=doc.get('requested_instances')):
        return
    from r2_bricks_job import write_empty_gcode
    fd,tmp=tempfile.mkstemp(prefix='.empty-',suffix='.r2tmp',dir=folder)
    os.close(fd)
    target=os.path.join(folder,'Bricks-Empty.gcode')
    try:
        write_empty_gcode(tmp,doc['settings'])
        with open(tmp,'rb') as stream:expected=stream.read(16385)
        if len(expected)>16384:raise ValueError('empty job size limit')
        try:
            os.link(tmp,target,follow_symlinks=False)
        except FileExistsError:
            flags=os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)
            existing=os.open(target,flags)
            try:
                info=os.fstat(existing)
                if not stat.S_ISREG(info.st_mode) or info.st_size!=len(expected):
                    raise ValueError('existing empty job differs; refusing overwrite')
                with os.fdopen(existing,'rb',closefd=False) as stream:actual=stream.read(16385)
                if actual!=expected:raise ValueError('existing empty job differs; refusing overwrite')
            finally:os.close(existing)
        _catalog_fsync_dir(folder)
        doc.update(status='NO_PARTS',empty_job=True,empty_gcode='Bricks-Empty.gcode',autostart=False)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


def complete_pending_part(root, parent, outputs):
    """Record that one deferred source was resolved and its child plan saved."""
    folder_name=parent.get('folder');plan=parent.get('plan');jid=parent.get('job_id')
    if (folder_name not in ('Bricks','BricksPractical') or
        not re.fullmatch(r'(?:Teileplan|Batch)-[0-9a-f]{32}',str(plan)) or
        not re.fullmatch(r'[0-9a-f]{32}',str(jid))):raise ValueError('invalid deferred part receipt')
    folder=os.path.join(root,folder_name,plan)
    for path in (os.path.join(root,folder_name),folder):
        if os.path.islink(path) or not os.path.isdir(path):raise ValueError('unsafe deferred receipt folder')
    if len(outputs)!=1:raise ValueError('invalid deferred plan output')
    child=os.path.abspath(outputs[0]);base=os.path.abspath(root)
    if os.path.commonpath((base,child))!=base or child==base:raise ValueError('invalid deferred plan path')
    rel=os.path.relpath(child,base)
    check=base
    for part in rel.split(os.sep):
        check=os.path.join(check,part)
        if os.path.islink(check):raise ValueError('unsafe deferred plan path')
    child_doc=_read_catalog_report(child)
    child_missing=child_doc.get('missing_parts') or []
    child_plates=child_doc.get('plates') or []
    child_failed=child_doc.get('failed_parts') or [x for x in child_doc.get('pending_parts',[]) if x.get('status')=='FAILED']
    fd=os.open(os.path.join(folder,'.report.lock'),os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('unsafe receipt lock')
        fcntl.flock(fd,fcntl.LOCK_EX)
        path=os.path.join(folder,'manifest.json')
        doc=_read_catalog_report(path)
        pending=next((x for x in doc.get('pending_parts',[]) if x.get('job_id')==jid),None)
        if not pending:raise ValueError('deferred part not in plan')
        if pending.get('status')!='WAITING':
            _catalog_fsync_dir(folder)
            return pending.get('status')
        pending['status']='FAILED' if child_failed else ('MISSING' if child_missing and not child_plates else 'PLANNED')
        if child_failed:pending['reason']=str(child_failed[0].get('reason','Verarbeitung fehlgeschlagen'))[:500]
        pending['result']=os.path.relpath(child,root).replace(os.sep,'/')
        if child_missing:
            doc.setdefault('missing_parts',[]).extend(child_missing)
        doc['unknown_inventory_sets']=(sum(x['quantity'] for x in doc.get('missing_parts',[])
                                           if x.get('quantity_unit')=='sets') +
                                       sum(x['quantity'] for x in doc.get('pending_parts',[])
                                           if x.get('quantity_unit')=='sets' and x.get('status')!='MISSING'))
        doc['requested_count_is_mixed_units']=bool(doc['unknown_inventory_sets'])
        _finish_empty_catalog_plan(folder,doc)
        doc['complete_requested_bom']=not doc.get('missing_parts') and not any(
            x.get('status') in ('WAITING','FAILED','CANCELLED') or x.get('failed_plates') for x in doc.get('pending_parts',[])) and not any(
            p.get('status') in ('FAILED','CANCELLED','INTERRUPTED') for p in doc.get('plates',[]))
        raw=(json.dumps(doc,ensure_ascii=True,indent=2)+'\n').encode()
        tmpfd,tmp=tempfile.mkstemp(prefix='.report-',dir=folder)
        try:
            with os.fdopen(tmpfd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            os.replace(tmp,path)
            _catalog_fsync_dir(folder)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return pending['status']
    finally:os.close(fd)


def mark_catalog_plate(root, plan_info, plate_id, quantity, outputs=None):
    """Idempotently count a finished plate on the original set's manifest."""
    folder=plan_info.get('folder');plan=plan_info.get('plan');parent_id=plan_info.get('job_id')
    if (folder not in ('Bricks','BricksPractical') or
        not re.fullmatch(r'(?:Teileplan|Batch)-[0-9a-f]{32}',str(plan)) or
        not re.fullmatch(r'[0-9a-f]{32}',str(plate_id)) or
        (parent_id and not re.fullmatch(r'[0-9a-f]{32}',str(parent_id))) or
        type(quantity) is not int or quantity<1):raise ValueError('invalid catalog plate receipt')
    output_refs=[]
    if outputs is not None:
        if not isinstance(outputs,(list,tuple)) or not outputs:raise ValueError('invalid catalog output list')
        root_abs=os.path.abspath(root)
        for output in outputs:
            absolute=os.path.abspath(os.fspath(output))
            if os.path.commonpath((root_abs,absolute))!=root_abs or absolute==root_abs:
                raise ValueError('catalog output outside gcodes')
            rel=os.path.relpath(absolute,root_abs).replace(os.sep,'/')
            if any(part in ('','.','..') for part in rel.split('/')) or not rel.lower().endswith('.gcode'):
                raise ValueError('invalid catalog output path')
            parts=rel.split('/')
            if (folder!='BricksPractical' or len(parts)!=3 or parts[0]!='BricksPractical' or
                    not re.fullmatch(r'Batch-[0-9a-f]{32}',parts[1]) or
                    not re.fullmatch(r'Plate-[0-9]+-Color-[0-9]+B*\.gcode',parts[2]) or
                    (not parent_id and parts[1]!=plan)):
                raise ValueError('catalog output does not belong to batch')
            current=root_abs
            for index,part in enumerate(parts):
                current=os.path.join(current,part)
                mode=os.lstat(current).st_mode
                if (not stat.S_ISREG(mode) if index==len(parts)-1 else not stat.S_ISDIR(mode)):
                    raise ValueError('unsafe catalog output path')
            output_refs.append(rel)
    path=os.path.join(root,folder,plan)
    for part in (os.path.join(root,folder),path):
        if os.path.islink(part) or not os.path.isdir(part):raise ValueError('unsafe catalog plan directory')
    fd=os.open(os.path.join(path,'.report.lock'),os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('unsafe catalog plan lock')
        fcntl.flock(fd,fcntl.LOCK_EX)
        manifest=os.path.join(path,'manifest.json');doc=_read_catalog_report(manifest)
        if parent_id:
            item=next((p for p in doc.get('pending_parts',[]) if p.get('job_id')==parent_id),None)
            if item is None:raise ValueError('missing deferred position')
            done=item.setdefault('finished_plates',[])
            finished=next((p for p in done if p.get('job_id')==plate_id),None)
            if finished is None:
                finished=dict(job_id=plate_id,quantity=quantity);done.append(finished)
            if output_refs:finished['files']=output_refs
        else:
            item=next((p for p in doc.get('plates',[]) if p.get('job_id')==plate_id),None)
            if item is None:raise ValueError('missing plate in catalog plan')
            item['status']='DONE';item['finished_quantity']=quantity
            if output_refs:
                item['files']=output_refs
                if folder=='BricksPractical' and len(output_refs)==1:
                    # The output may have acquired a B collision marker.
                    item['file']=os.path.basename(output_refs[0])
        ready=sum(int(p.get('finished_quantity',1)) for p in doc.get('plates',[]) if p.get('status')=='DONE')
        ready+=sum(int(p.get('quantity',0)) for x in doc.get('pending_parts',[]) for p in x.get('finished_plates',[]))
        total=int(doc.get('requested_instances',0))
        raw=(json.dumps(doc,ensure_ascii=True,indent=2)+'\n').encode()
        tmpfd,tmp=tempfile.mkstemp(prefix='.report-',dir=path)
        try:
            with os.fdopen(tmpfd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
            os.replace(tmp,manifest)
            _catalog_fsync_dir(path)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return ready,total
    finally:os.close(fd)


def sync_catalog_terminal(root, records, state, reason):
    """Project terminal queue states to catalog manifests without inventing missing parts."""
    if state not in ('FAILED', 'CANCELLED'):
        raise ValueError('invalid catalog terminal state')
    groups = {}
    for jid, kind, text in records:
        try:
            payload = json.loads(text)['data']
            parent = payload.get('progress_parent')
            if kind == 'catalogplan' and payload.get('action') in ('strictfeed','practicalfeed'):
                cursor=payload.get('cursor')
                if type(cursor) is not int or cursor<0:raise ValueError('invalid feeder cursor')
                folder='BricksPractical' if payload['action']=='practicalfeed' else 'Bricks'
                ref,target={'folder':folder,'plan':payload['plan'],'cursor':cursor},('feed',jid)
            elif kind == 'catalogplan' and parent:
                ref, target = parent, ('pending', jid)
            elif kind in ('strictsource', 'bricksplate'):
                if parent:
                    ref, target = parent, ('childplate', jid)
                elif kind == 'strictsource':
                    ref, target = {'folder':'Bricks', 'plan':payload['plan']}, ('plate', jid)
                else:
                    ref, target = {'folder':'BricksPractical', 'plan':'Batch-'+payload['batch']}, ('plate', jid)
            else:
                continue
            folder, plan = ref.get('folder'), ref.get('plan')
            if (folder not in ('Bricks','BricksPractical') or
                not re.fullmatch(r'(?:Teileplan|Batch)-[0-9a-f]{32}',str(plan)) or
                not re.fullmatch(r'[0-9a-f]{32}',str(jid))):
                raise ValueError('invalid catalog terminal reference')
            groups.setdefault((folder,plan), []).append((ref,target))
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
            logging.exception('invalid catalog terminal reference')
    for (folder, plan), updates in groups.items():
        path=os.path.join(root,folder,plan)
        try:
            if not os.path.lexists(path):
                continue  # a user may remove an older plan intentionally
            if any(os.path.islink(p) or not os.path.isdir(p) for p in (os.path.join(root,folder),path)):
                raise ValueError('unsafe catalog report directory')
            fd=os.open(os.path.join(path,'.report.lock'),os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
            try:
                st=os.fstat(fd)
                if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('unsafe catalog report lock')
                fcntl.flock(fd,fcntl.LOCK_EX)
                report=os.path.join(path,'manifest.json')
                doc=_read_catalog_report(report)
                changed=False
                for ref,(kind,jid) in updates:
                    if kind=='feed':
                        for item in doc.get('pending_parts',[]):
                            if item.get('status')=='WAITING' and item.get('feed_index',-1)>=ref['cursor']:
                                item['status']=state;item['reason']=str(reason)[:500];changed=True
                    elif kind=='pending':
                        item=next((x for x in doc.get('pending_parts',[]) if x.get('job_id')==jid),None)
                        if item and item.get('status')=='WAITING':
                            item['status']=state;item['reason']=str(reason)[:500];changed=True
                    elif kind=='plate':
                        item=next((x for x in doc.get('plates',[]) if x.get('job_id')==jid),None)
                        if item and (item.get('status')!=state or item.get('reason')!=str(reason)[:500]):
                            item['status']=state;item['reason']=str(reason)[:500];item.pop('finished_quantity',None);changed=True
                    else:
                        item=next((x for x in doc.get('pending_parts',[]) if x.get('job_id')==ref.get('job_id')),None)
                        if item:
                            done=item.get('finished_plates',[])
                            remaining=[x for x in done if x.get('job_id')!=jid]
                            if len(remaining)!=len(done):item['finished_plates']=remaining;changed=True
                            failures=item.setdefault('failed_plates',[])
                            if not any(x.get('job_id')==jid for x in failures):
                                failures.append(dict(job_id=jid,status=state,reason=str(reason)[:500]));changed=True
                if changed:
                    doc['complete_requested_bom']=False
                    raw=(json.dumps(doc,ensure_ascii=True,indent=2)+'\n').encode()
                    tmpfd,tmp=tempfile.mkstemp(prefix='.report-',dir=path)
                    try:
                        with os.fdopen(tmpfd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
                        os.replace(tmp,report)
                        _catalog_fsync_dir(path)
                    finally:
                        if os.path.exists(tmp):os.unlink(tmp)
                if any(target[0]=='feed' for _,target in updates):
                    feed=os.path.join(path,'.feed.json')
                    if os.path.isfile(feed) and not os.path.islink(feed):os.unlink(feed)
            finally:os.close(fd)
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, KeyError):
            logging.exception('catalog terminal report update deferred')


def sync_catalog_completed(root, records):
    """Repair counts after the job committed but its display receipt did not."""
    groups={}
    for jid,kind,text in records:
        if kind not in ('strictsource','bricksplate'):continue
        try:
            p=json.loads(text)['data'];ref=p.get('progress_parent')
            if not ref:
                ref=({'folder':'Bricks','plan':p['plan']} if kind=='strictsource' else
                     {'folder':'BricksPractical','plan':'Batch-'+p['batch']})
            folder,plan=ref.get('folder'),ref.get('plan')
            quantity=1 if kind=='strictsource' else len(p['instances'])
            if (folder not in ('Bricks','BricksPractical') or
                not re.fullmatch(r'(?:Teileplan|Batch)-[0-9a-f]{32}',str(plan)) or
                not re.fullmatch(r'[0-9a-f]{32}',str(jid)) or not 1<=quantity<=100000):
                raise ValueError('invalid completed catalog record')
            groups.setdefault((folder,plan),[]).append((jid,ref.get('job_id'),quantity))
        except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
            logging.exception('invalid completed catalog record')
    for (folder,plan),items in groups.items():
        path=os.path.join(root,folder,plan)
        try:
            if not os.path.lexists(path):
                continue  # a user may remove an older plan intentionally
            if any(os.path.islink(p) or not os.path.isdir(p) for p in (os.path.join(root,folder),path)):
                raise ValueError('unsafe catalog report directory')
            fd=os.open(os.path.join(path,'.report.lock'),os.O_CREAT|os.O_RDWR|getattr(os,'O_NOFOLLOW',0),0o600)
            try:
                st=os.fstat(fd)
                if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError('unsafe catalog lock')
                fcntl.flock(fd,fcntl.LOCK_EX)
                report=os.path.join(path,'manifest.json');doc=_read_catalog_report(report)
                plates={x.get('job_id'):x for x in doc.get('plates',[])}
                pending={x.get('job_id'):x for x in doc.get('pending_parts',[])};changed=False
                for jid,parent,quantity in items:
                    item=pending.get(parent) if parent else plates.get(jid)
                    if item is None:continue
                    if parent:
                        failures=item.get('failed_plates',[])
                        remaining=[x for x in failures if x.get('job_id')!=jid]
                        if len(remaining)!=len(failures):item['failed_plates']=remaining;changed=True
                        done=item.setdefault('finished_plates',[])
                        if not any(x.get('job_id')==jid for x in done):
                            done.append(dict(job_id=jid,quantity=quantity));changed=True
                    elif item.get('status')!='DONE' or item.get('finished_quantity')!=quantity:
                        item['status']='DONE';item['finished_quantity']=quantity;item.pop('reason',None);changed=True
                if changed:
                    raw=(json.dumps(doc,ensure_ascii=True,indent=2)+'\n').encode()
                    tmpfd,tmp=tempfile.mkstemp(prefix='.report-',dir=path)
                    try:
                        with os.fdopen(tmpfd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
                        os.replace(tmp,report)
                        _catalog_fsync_dir(path)
                    finally:
                        if os.path.exists(tmp):os.unlink(tmp)
            finally:os.close(fd)
        except FileNotFoundError:
            pass
        except (OSError,ValueError,TypeError,KeyError):
            logging.exception('completed catalog progress reconciliation deferred')


def discard_output_stage(root, jid):
    """Remove only a terminal job's marked private spool; public links survive."""
    if not re.fullmatch(r'[0-9a-f]{32}',str(jid)):raise ValueError('invalid output job id')
    base=os.path.join(os.path.abspath(root),'.r2-output-jobs');job=os.path.join(base,jid)
    if not os.path.lexists(job):return
    if os.path.islink(base) or os.path.islink(job) or not os.path.isdir(job):
        raise ValueError('unsafe output spool')
    marker=os.path.join(job,'.r2-owned-output')
    if os.path.islink(marker) or not os.path.isfile(marker):return
    with open(marker,encoding='ascii') as stream:
        if stream.read(40)!=jid+'\n':raise ValueError('invalid output spool marker')
    shutil.rmtree(job)


def discard_tree_stage(root, jid):
    """Remove a terminal job's marked tree staging, not published outputs."""
    if not re.fullmatch(r'[0-9a-f]{32}',str(jid)):raise ValueError('invalid directory job id')
    base=os.path.join(os.path.abspath(root),'.r2-tree-jobs');job=os.path.join(base,jid)
    if not os.path.lexists(job):return
    if os.path.islink(base) or os.path.islink(job) or not os.path.isdir(job):raise ValueError('unsafe tree spool')
    marker=os.path.join(job,'.r2-owned-tree')
    if os.path.islink(marker) or not os.path.isfile(marker):return
    with open(marker,encoding='ascii') as stream:
        if stream.read(40)!=jid+'\n':raise ValueError('invalid tree spool marker')
    kindfile=os.path.join(job,'.r2-kind')
    if not os.path.islink(kindfile) and os.path.isfile(kindfile):
        with open(kindfile,encoding='ascii') as stream:kind=stream.read(32).strip()
        parts={'blocks':('Blocks',),'botanicals':('Bricks','Botanicals')}.get(kind)
        if parts:
            path=os.path.join(os.path.abspath(root),*parts,'Auftrag-'+jid)
            components=[os.path.join(os.path.abspath(root),*parts[:n]) for n in range(1,len(parts)+1)]+[path]
            receipt=os.path.join(path,'.r2-tree-result.json')
            if (not any(os.path.islink(p) for p in components) and
                    not os.path.islink(receipt) and os.path.isfile(receipt) and os.path.getsize(receipt)<=4*1024*1024):
                with open(receipt,encoding='utf8') as stream:doc=json.load(stream)
                if doc.get('job_id')==jid and doc.get('kind')==kind and doc.get('schema')=='r2-durable-tree/1':os.unlink(receipt)
    shutil.rmtree(job)
