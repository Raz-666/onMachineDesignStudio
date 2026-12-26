#!/usr/bin/env python3
"""Persistent, single-owner journal for explicitly supported generator jobs.

Saved generation jobs resume after a watcher restart. A planner whose child
batch was committed is completed rather than planned twice. The journal is not
a lock on the source file or a mechanism for resuming a physical print.
"""
import fcntl
from contextlib import contextmanager
import json
import os
import sqlite3
import stat
import time
import uuid


class DurableQueue:
    SCHEMA = 1
    MAX_PENDING = 1000
    MAX_PAYLOAD = 65536

    def __init__(self, data_dir, output_root=None):
        self.output_root = os.path.abspath(output_root or os.path.join(data_dir, 'gcodes'))
        self.path = os.path.join(os.path.abspath(data_dir), '.r2-generator-queue.sqlite3')
        lock_path = self.path + '.lock'
        self._fd = os.open(lock_path, os.O_RDWR | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        try:
            if not stat.S_ISREG(os.fstat(self._fd).st_mode) or os.fstat(self._fd).st_nlink != 1:
                raise ValueError('queue lock is not a unique regular file')
            fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if os.path.islink(self.path):
                raise ValueError('queue database is a symlink')
            with self._connect() as db:
                db.execute('CREATE TABLE IF NOT EXISTS jobs '
                           '(id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL, '
                           'state TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL, '
                           'detail TEXT NOT NULL DEFAULT "")')
                db.execute('CREATE TABLE IF NOT EXISTS plate_batches '
                           '(parent_id TEXT PRIMARY KEY, created REAL NOT NULL)')
                db.execute('CREATE TABLE IF NOT EXISTS job_retries '
                           '(job_id TEXT PRIMARY KEY, attempts INTEGER NOT NULL, due REAL NOT NULL)')
                if 'receipt' not in {row[1] for row in db.execute('PRAGMA table_info(plate_batches)')}:
                    db.execute("ALTER TABLE plate_batches ADD COLUMN receipt TEXT NOT NULL DEFAULT ''")
                recovering = list(db.execute("SELECT id,kind,payload FROM jobs "
                                             "WHERE kind='strictsource' AND state IN ('running','interrupted')"))
                # The batch marker and its children are committed together.
                # If power was lost after that commit, do not plan them again.
                db.execute("UPDATE jobs SET state='completed', updated=?, "
                           "detail='child plate batch recovered after restart' "
                           "WHERE state IN ('running','interrupted') AND id IN "
                           "(SELECT parent_id FROM plate_batches)", (time.time(),))
                db.execute("UPDATE jobs SET state='queued', updated=?, "
                           "detail='automatically resumed after watcher restart' "
                           "WHERE state IN ('running','interrupted')", (time.time(),))
            os.chmod(self.path, 0o600)
            # An inaccessible or damaged area must not prevent independent
            # cleanup and progress reports from being reconciled on restart.
            for label, operation in (
                ('snapshot cleanup', self.collect_snapshots),
                ('output cleanup', self.collect_output_stages),
                ('tree cleanup', self.collect_tree_stages),
                ('strict resumed', lambda: self._sync_strict_resumed(recovering)),
                ('strict reports', self.reconcile_strict_reports),
                ('deferred plans', self.reconcile_deferred_plans),
                ('catalog terminal', self.reconcile_catalog_terminal),
                ('catalog completed', self.reconcile_catalog_completed),
            ):
                try: operation()
                except (OSError, ValueError, sqlite3.Error) as exc:
                    print('[queue] %s reconciliation deferred: %s' % (label, exc), flush=True)
        except BaseException:
            os.close(self._fd)
            self._fd = None
            raise

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        try:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('PRAGMA journal_mode=DELETE')
            with db:
                yield db
        finally:
            db.close()

    def close(self):
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None

    def collect_snapshots(self):
        """Collect only unowned/terminal snapshots, without racing intake.

        Queued/running inputs remain for retry. Unknown states, symlinks and
        anything not shaped like our private request directory are left alone.
        The nonblocking lock leaves a slow in-flight copy undisturbed.
        """
        from r2_queue_intake import snapshot_lock, discard_snapshot
        import re
        data_dir = os.path.dirname(self.path)
        base = os.path.join(data_dir, '.r2-queue-inputs')
        if not os.path.lexists(base): return 0
        if os.path.islink(base) or not os.path.isdir(base):
            raise ValueError('unsafe queue snapshot directory')
        try:
            with snapshot_lock(data_dir, blocking=False):
                # Read states only AFTER the intake lock. No new compliant
                # intake may create a snapshot until the scan finishes.
                with self._connect() as db:
                    states = dict(db.execute('SELECT id,state FROM jobs'))
                removed = 0
                for entry in os.scandir(base):
                    if not re.fullmatch(r'[0-9a-f]{32}', entry.name): continue
                    if entry.is_symlink() or not entry.is_dir(follow_symlinks=False): continue
                    marker = os.path.join(entry.path, '.r2-managed-v1')
                    try:
                        marker_st = os.lstat(marker)
                    except FileNotFoundError:
                        continue  # may belong to a running older, unlocked intake
                    if not stat.S_ISREG(marker_st.st_mode) or marker_st.st_nlink != 1:
                        continue
                    state = states.get(entry.name)
                    if state is None or state in ('completed', 'failed', 'cancelled'):
                        try:
                            discard_snapshot(data_dir, entry.name)
                            removed += 1
                        except (OSError, ValueError) as exc:
                            print('[queue] snapshot cleanup deferred for %s: %s' % (entry.name,exc),flush=True)
                return removed
        except BlockingIOError:
            return 0

    def collect_output_stages(self):
        """Clean marked terminal spools after a shutdown during cleanup."""
        from r2_queue_intake import discard_output_stage
        import re
        base=os.path.join(self.output_root,'.r2-output-jobs')
        if not os.path.lexists(base):return 0
        if os.path.islink(base) or not os.path.isdir(base):raise ValueError('unsafe output spool root')
        with self._connect() as db:
            states=dict(db.execute('SELECT id,state FROM jobs'))
        count=0
        for entry in os.scandir(base):
            if (re.fullmatch(r'[0-9a-f]{32}',entry.name) and entry.is_dir(follow_symlinks=False)
                    and states.get(entry.name) in ('completed','failed','cancelled')):
                try:
                    discard_output_stage(self.output_root,entry.name);count+=1
                except (OSError,ValueError) as exc:
                    print('[queue] output cleanup deferred for %s: %s' % (entry.name,exc),flush=True)
        return count

    def collect_tree_stages(self):
        from r2_queue_intake import discard_tree_stage
        import re
        base=os.path.join(self.output_root,'.r2-tree-jobs')
        if not os.path.lexists(base):return 0
        if os.path.islink(base) or not os.path.isdir(base):raise ValueError('unsafe tree spool root')
        with self._connect() as db:states=dict(db.execute('SELECT id,state FROM jobs'))
        count=0
        for entry in os.scandir(base):
            if (re.fullmatch(r'[0-9a-f]{32}',entry.name) and entry.is_dir(follow_symlinks=False)
                    and states.get(entry.name) in ('completed','failed','cancelled')):
                try:
                    discard_tree_stage(self.output_root,entry.name);count+=1
                except (OSError,ValueError) as exc:
                    print('[queue] tree cleanup deferred for %s: %s' % (entry.name,exc),flush=True)
        return count

    def _discard_output_stage(self, jid):
        try:
            from r2_queue_intake import discard_output_stage
            discard_output_stage(self.output_root,jid)
            from r2_queue_intake import discard_tree_stage
            discard_tree_stage(self.output_root,jid)
        except (OSError,ValueError) as exc:
            print('[queue] output spool cleanup deferred: %s'%exc,flush=True)

    def enqueue(self, kind, payload):
        if kind not in ('range', 'blocks', 'texture', 'scale', 'twist', 'mirror', 'cake', 'mold', 'toolchain', 'stencil', 'litho', 'colorpic', 'plot', 'stringart', 'giftbox', 'shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'framelist', 'bricks', 'figures', 'brickkit', 'labels', 'botanicals', 'filefix', 'obj', 'optimized', 'statusplot', 'plotcal', 'resonance', 'bridge') or not isinstance(payload, dict):
            raise ValueError('unsupported durable generator job')
        text = json.dumps({'schema': self.SCHEMA, 'data': payload},
                          ensure_ascii=True, sort_keys=True, allow_nan=False)
        if len(text.encode('utf-8')) > self.MAX_PAYLOAD:
            raise ValueError('generator request too large')
        jid, now = uuid.uuid4().hex, time.time()
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            from r2_queue_intake import normal_pending_count
            n = normal_pending_count(db)
            if n >= self.MAX_PENDING:
                raise ValueError('persistent generator queue full')
            db.execute('INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,?,?,?)',
                       (jid, kind, text, 'queued', now, now))
        return jid

    def enqueue_plate_batch(self, records, kind='bricksplate', parent_id=None, deferred=None, receipt=None, feed_mode=False):
        """Atomically publish a planned set of independently owned plate jobs.

        Files referenced by each payload must already be private snapshots; the
        caller holds snapshot_lock until this transaction has committed.
        """
        if kind not in ('bricksplate','brickkit','frame','stencil','labels','litho','mold','moldblank','strictplate','strictsource','toolchain'):
            raise ValueError('unsupported plate batch kind')
        if parent_id is not None and (not isinstance(parent_id,str) or len(parent_id)!=32 or
                                      any(c not in '0123456789abcdef' for c in parent_id)):
            raise ValueError('invalid plate batch parent')
        deferred = list(deferred or [])
        if feed_mode:
            allowed={'strictsource':('strictfeed','gcode'),
                     'bricksplate':('practicalfeed','practical')}
            if kind not in allowed or any(p.get('action') not in allowed[kind] for _,p in deferred):
                raise ValueError('invalid large catalog feed batch')
        if (not records and not deferred and not (parent_id and receipt)) or len(records)+len(deferred) > self.MAX_PENDING:
            raise ValueError('invalid plate batch size')
        rows = []
        seen = set()
        for jid, payload in records:
            if (not isinstance(jid, str) or len(jid) != 32 or
                    any(c not in '0123456789abcdef' for c in jid) or jid in seen or
                    not isinstance(payload, dict)):
                raise ValueError('invalid plate record')
            seen.add(jid)
            text = json.dumps({'schema': self.SCHEMA, 'data': payload},
                              ensure_ascii=True, sort_keys=True, allow_nan=False)
            if len(text.encode('utf-8')) > self.MAX_PAYLOAD:
                raise ValueError('plate request too large')
            rows.append((jid, kind, text))
        deferred_ids=[]
        for jid, payload in deferred:
            if (not isinstance(jid,str) or len(jid)!=32 or any(c not in '0123456789abcdef' for c in jid)
                    or jid in seen or not isinstance(payload,dict)):
                raise ValueError('invalid deferred part record')
            seen.add(jid)
            text=json.dumps({'schema':self.SCHEMA,'data':payload},ensure_ascii=True,sort_keys=True,allow_nan=False)
            if len(text.encode('utf-8'))>self.MAX_PAYLOAD:raise ValueError('deferred request too large')
            rows.append((jid,'catalogplan',text));deferred_ids.append(jid)
        now = time.time()
        rel_receipt=''
        if receipt:
            base=os.path.dirname(self.path);absolute=os.path.abspath(receipt)
            if os.path.commonpath((base,absolute))!=base or os.path.basename(absolute)!='manifest.json':
                raise ValueError('invalid batch receipt path')
            rel_receipt=os.path.relpath(absolute,base)
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if parent_id is not None:
                parent = db.execute("SELECT state FROM jobs WHERE id=?", (parent_id,)).fetchone()
                if not parent or parent[0] != 'running':
                    raise ValueError('plate batch parent is not running')
                db.execute('INSERT INTO plate_batches(parent_id,created,receipt) VALUES(?,?,?)', (parent_id,now,rel_receipt))
            if feed_mode:
                pending=db.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running') AND kind!='catalogplan'").fetchone()[0]
                planning=db.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running') AND kind='catalogplan'").fetchone()[0]
                if pending+len(records)>self.MAX_PENDING or planning+len(deferred)>4096:
                    raise ValueError('persistent generator queue full')
            else:
                from r2_queue_intake import normal_pending_count
                pending = normal_pending_count(db)
                if pending + len(rows) > self.MAX_PENDING:
                    raise ValueError('persistent generator queue full')
            db.executemany("INSERT INTO jobs(id,kind,payload,state,created,updated) VALUES(?,?,?,'queued',?,?)",
                           [(jid,kind,text,now,now) for jid,kind,text in rows])
            db.executemany('INSERT INTO job_retries(job_id,attempts,due) VALUES(?,?,?)',
                           [(jid,0,now+(0 if feed_mode else 30)) for jid in deferred_ids])
            # Preserve why a position was deferred even before its first retry.
            for jid,payload in deferred:
                reason=str(payload.get('retry_reason',''))[:500]
                if reason:db.execute('UPDATE jobs SET detail=? WHERE id=?',(reason,jid))
        return [row[0] for row in rows]

    def queued(self):
        with self._connect() as db:
            rows = db.execute("SELECT j.id,j.kind,j.payload FROM jobs j LEFT JOIN job_retries r ON r.job_id=j.id "
                              "WHERE j.state='queued' AND (r.due IS NULL OR r.due<=?) "
                              "ORDER BY coalesce(r.due,j.created), j.rowid", (time.time(),)).fetchall()
        result = []
        invalid = set()
        previously_invalid = getattr(self, '_invalid_ready_ids', set())
        for jid, kind, text in rows:
            try:
                if not isinstance(text,str) or len(text.encode('utf8'))>self.MAX_PAYLOAD:
                    raise ValueError('invalid payload size or type')
                payload = json.loads(text)
                if not isinstance(payload,dict) or payload.get('schema') != self.SCHEMA or not isinstance(payload.get('data'), dict):
                    raise ValueError('invalid record envelope')
            except (ValueError, TypeError, RecursionError):
                # Preserve the record and private inputs for inspection. A bad
                # row must not prevent other saved jobs from being restored.
                invalid.add(jid)
                if jid not in previously_invalid:
                    print('[queue] invalid saved record %r retained; other jobs can continue' % str(jid)[:64],flush=True)
                continue
            result.append((jid, kind, payload['data']))
        self._invalid_ready_ids = invalid
        return result

    def invalid_ready_count(self):
        """Invalid due records found by the latest successful queued() scan."""
        return len(getattr(self, '_invalid_ready_ids', ()))

    def unfed_parts(self):
        """Return not-yet-imported part quantities, separately from plate jobs.

        A running feeder that already committed its batch is superseded by its
        successor, even if acknowledging the old job was interrupted. Old feed
        records have no count; report them as unknown until advanced.
        """
        with self._connect() as db:
            rows=db.execute("SELECT j.payload FROM jobs j WHERE j.kind='catalogplan' "
                "AND j.state IN ('queued','running') AND NOT EXISTS "
                "(SELECT 1 FROM plate_batches b WHERE b.parent_id=j.id)").fetchall()
        parts=unknown=0
        for (text,) in rows:
            try:
                payload=json.loads(text)['data']
                if payload.get('action') not in ('strictfeed','practicalfeed'):continue
                value=payload.get('remaining_parts')
                if type(value) is not int or not 0<=value<=100000:
                    unknown+=1
                else:parts+=value
            except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
                continue
        return parts,unknown

    def retry_waiting(self):
        """Count saved jobs in backoff; they remain cancellable and capacity-bound."""
        with self._connect() as db:
            return db.execute("SELECT count(*) FROM jobs j JOIN job_retries r ON r.job_id=j.id "
                              "WHERE j.state='queued' AND r.due>?",(time.time(),)).fetchone()[0]

    def defer(self, jid, detail='', source='running'):
        """Keep a failed attempt's inputs and retry with bounded exponential delay.

        If the parent already committed its child batch, recovery completes the
        parent instead of submitting a duplicate batch.
        """
        if source not in ('running','queued'): raise ValueError('invalid retry source')
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            record=db.execute("SELECT id,kind,payload FROM jobs WHERE id=? AND state=?",(jid,source)).fetchone()
            if not record: raise ValueError('durable job is no longer '+source)
            if db.execute('SELECT 1 FROM plate_batches WHERE parent_id=?',(jid,)).fetchone():
                db.execute("UPDATE jobs SET state='completed',updated=?,detail=? WHERE id=?",
                           (time.time(),'child plate batch already committed',jid))
                db.execute('DELETE FROM job_retries WHERE job_id=?',(jid,))
                status='completed';delay=0
            else:
                old=db.execute('SELECT attempts FROM job_retries WHERE job_id=?',(jid,)).fetchone()
                attempts=(old[0] if old else 0)+1
                delay=min(1800,30*(2**min(attempts-1,6)))
                db.execute('INSERT OR REPLACE INTO job_retries(job_id,attempts,due) VALUES(?,?,?)',
                           (jid,attempts,time.time()+delay))
                db.execute("UPDATE jobs SET state='queued',updated=?,detail=? WHERE id=?",
                           (time.time(),str(detail)[:2000],jid))
                status='retry'
        if status=='completed':
            self._discard_snapshot(jid)
            self._discard_output_stage(jid)
        else:self._sync_strict_resumed([record])
        return status,delay

    def transition(self, jid, source, target, detail=''):
        allowed = {('queued', 'running'), ('queued', 'cancelled'),
                   ('queued', 'failed'), ('running', 'completed'),
                   ('running', 'failed'), ('running', 'cancelled')}
        if (source, target) not in allowed:
            raise ValueError('invalid durable queue transition')
        with self._connect() as db:
            record = db.execute('SELECT id,kind,payload FROM jobs WHERE id=?', (jid,)).fetchone()
            cur = db.execute('UPDATE jobs SET state=?,updated=?,detail=? WHERE id=? AND state=?',
                             (target, time.time(), str(detail)[:2000], jid, source))
            if cur.rowcount != 1:
                # A Klipper intake barrier may already have cancelled this
                # queued record before the watcher consumed its clear nonce.
                row = db.execute('SELECT state FROM jobs WHERE id=?', (jid,)).fetchone()
                if not (source == 'queued' and target == 'cancelled' and row and row[0] == target):
                    raise ValueError('durable job is no longer %s' % source)
            if target in ('completed','failed','cancelled'):
                db.execute('DELETE FROM job_retries WHERE job_id=?',(jid,))
        if target == 'cancelled' and record:
            self._sync_cancelled_report(record, detail or 'cancelled in queue')
        if target in ('cancelled','failed') and record:
            self._sync_catalog_terminal([record],target.upper(),detail or target)
        if target == 'completed' and record:
            self._sync_catalog_completed([record])
        if target in ('completed', 'failed', 'cancelled'):
            self._discard_snapshot(jid)
            self._discard_output_stage(jid)

    def claim_for_worker(self, jid, uncertain=False):
        """Claim a queued job; recover an unacknowledged previous claim.

        The caller owns the single worker and must pass uncertain only after
        that worker's own claim raised before any generator was launched.
        """
        if uncertain:
            with self._connect() as db:
                row=db.execute('SELECT state FROM jobs WHERE id=?',(jid,)).fetchone()
            if row is None:raise ValueError('claimed job disappeared')
            if row[0]=='running':return True
            if row[0] in ('cancelled','completed','failed'):return False
            if row[0]!='queued':raise ValueError('unexpected claim state '+str(row[0]))
        self.transition(jid,'queued','running')
        return True

    def settle_finished(self, jid, outcome, detail=''):
        """Idempotently finish a worker whose journal commit was uncertain.

        An exception may occur either before or after the transaction commits.
        A retry must never change an already terminal job or re-create an
        explicitly cancelled retry. Public output receipts remain owned until
        the durable state is known.
        """
        if outcome not in ('completed','failed','cancelled','retry'):
            raise ValueError('invalid finished job outcome')
        with self._connect() as db:
            row=db.execute('SELECT state,kind,payload,detail FROM jobs WHERE id=?',(jid,)).fetchone()
        if row is None:raise ValueError('finished job disappeared from queue')
        state=row[0]
        if state=='running':
            if outcome=='retry':
                state,_=self.defer(jid,detail)
                return 'queued' if state=='retry' else state
            self.transition(jid,'running',outcome,detail)
            return outcome
        if state=='queued' and outcome=='retry':
            return state  # defer committed before the response failed
        if state=='queued' and outcome=='cancelled':
            self.transition(jid,'queued','cancelled',detail)
            return 'cancelled'
        if state in ('completed','failed','cancelled'):
            # A later explicit cancellation wins over an already deferred retry.
            if state != outcome and not (outcome=='retry' and state in ('completed','cancelled')) and not (outcome=='cancelled' and state=='completed'):
                raise ValueError('finished job has a different terminal state')
            record=(jid,row[1],row[2])
            if state=='cancelled':self._sync_cancelled_report(record,row[3] or 'cancelled')
            if state in ('failed','cancelled'):self._sync_catalog_terminal([record],state.upper(),row[3] or state)
            if state=='completed':self._sync_catalog_completed([record])
            self._discard_snapshot(jid)
            self._discard_output_stage(jid)
            return state
        raise ValueError('finished job is in unexpected state '+str(state))

    def reconcile_catalog_history(self, cursor=0, limit=128):
        """Reconcile older receipts in small batches while the machine is idle.

        The immediate restart pass is intentionally bounded. This cursor-based
        pass also reaches records older than that window, without holding a
        full queue history in memory or monopolising a slow controller.
        Queue state remains authoritative; missing user-removed reports are
        left alone by the existing projection functions.
        """
        if type(cursor) is not int or cursor < 0 or type(limit) is not int or not 1 <= limit <= 256:
            raise ValueError('invalid catalog reconciliation cursor')
        if cursor==0:self._catalog_history_latest=None
        with self._connect() as db:
            rows=list(db.execute(
                "SELECT j.rowid,j.id,j.kind,j.payload,j.state,j.detail,coalesce(b.receipt,''),coalesce(b.created,0) "
                "FROM jobs j LEFT JOIN plate_batches b ON b.parent_id=j.id "
                "WHERE j.rowid>? AND j.kind IN ('catalogplan','botanicals','strictsource','bricksplate') "
                "AND j.state IN ('completed','failed','cancelled') "
                "ORDER BY j.rowid LIMIT ?", (cursor,limit)))
        if not rows:return cursor, True
        completed=[]; terminals={}; base=os.path.dirname(self.path)
        from r2_queue_intake import complete_pending_part
        for rowid,jid,kind,text,state,detail,rel,batch_created in rows:
            if state=='completed' and kind in ('catalogplan','botanicals') and rel:
                try:
                    payload=json.loads(text)['data']
                    botanical=kind=='botanicals' and payload.get('values',{}).get('botanical_export_mode')=='PARTS'
                    if (botanical or (kind=='catalogplan' and payload.get('action') in ('gcode','practical','minifig'))) and not payload.get('progress_parent'):
                        candidate=(batch_created,rowid,rel)
                        if self._catalog_history_latest is None or candidate[:2]>self._catalog_history_latest[:2]:
                            self._catalog_history_latest=candidate
                except (ValueError,TypeError,KeyError,AttributeError,RecursionError):pass
            record=(jid,kind,text)
            if state == 'completed':
                if kind in ('strictsource','bricksplate'):completed.append(record)
                elif kind=='catalogplan' and rel:
                    try:
                        payload=json.loads(text)['data'];parent=payload.get('progress_parent')
                        parts=rel.split(os.sep)
                        if not parent or len(parts)<3 or any(p in ('','.','..') for p in parts):continue
                        root=os.path.join(base,parts[0]);child=os.path.abspath(os.path.join(base,rel))
                        if os.path.commonpath((root,child))!=root:continue
                        complete_pending_part(root,parent,[child])
                    except (OSError,ValueError,TypeError,KeyError) as exc:
                        print('[queue] old deferred receipt reconciliation skipped: %s'%exc,flush=True)
            else:
                terminals.setdefault((state,detail),[]).append(record)
        if completed:self._sync_catalog_completed(completed)
        for (state,detail),records in terminals.items():
            if state=='cancelled':self._sync_cancelled_reports(records,detail or 'cancelled')
            self._sync_catalog_terminal(records,state.upper(),detail or state)
        return rows[-1][0], len(rows)<limit

    def reconcile_catalog_pointer(self):
        """Restore the latest top-level receipt lost between commit and UI save.

        A bounded history sweep supplies the candidate. Never replace a newer
        pointer, an unrecognised user selection, or a symlinked/removed plan.
        """
        import re, tempfile
        candidate=getattr(self,'_catalog_history_latest',None)
        if not candidate:return False
        created,rowid,rel=candidate
        root=os.path.basename(os.path.abspath(self.output_root))
        pattern=r'(?:Bricks/Teileplan|BricksPractical/Batch)-[0-9a-f]{32}/manifest\.json'
        prefix=root+os.sep
        if not rel.startswith(prefix):return False
        plan=rel[len(prefix):].replace(os.sep,'/')
        if not re.fullmatch(pattern,plan):return False
        if os.path.islink(self.output_root):return False
        pieces=plan.split('/');path=self.output_root
        for piece in pieces:
            path=os.path.join(path,piece)
            if os.path.islink(path):return False
        if not os.path.isfile(path):return False
        pointer=os.path.join(os.path.dirname(self.path),'.r2-catalog-current.json')
        if os.path.islink(pointer):return False
        if os.path.exists(pointer):
            try:
                fd=os.open(pointer,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0))
                with os.fdopen(fd,'rb') as stream:
                    before=os.fstat(stream.fileno())
                    if not stat.S_ISREG(before.st_mode) or before.st_size>4096:return False
                    raw=stream.read(4097)
                    after=os.fstat(stream.fileno())
                    identity=lambda st:(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
                    if (len(raw)!=before.st_size or identity(before)!=identity(after) or
                            identity(os.stat(pointer,follow_symlinks=False))!=identity(before)):
                        return False
                current=json.loads(raw)
                if current.get('root')!=root or not re.fullmatch(pattern,str(current.get('plan',''))):return False
                old=root+os.sep+current['plan'].replace('/',os.sep)
                if old==rel:return False
                with self._connect() as db:
                    row=db.execute('SELECT b.created,j.rowid FROM plate_batches b JOIN jobs j ON j.id=b.parent_id WHERE b.receipt=? ORDER BY b.created DESC,j.rowid DESC LIMIT 1',(old,)).fetchone()
                # Preserve an unrecognised selection or a more recently committed plan.
                if not row or tuple(row)>=(created,rowid):return False
            except (OSError,ValueError,TypeError,AttributeError):return False
        data=(json.dumps({'root':root,'plan':plan})+'\n').encode()
        fd,tmp=tempfile.mkstemp(prefix='.catalog-current-',dir=os.path.dirname(pointer))
        try:
            with os.fdopen(fd,'wb') as stream:
                stream.write(data);stream.flush();os.fsync(stream.fileno())
            os.replace(tmp,pointer)
            dfd=os.open(os.path.dirname(pointer),os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
            try:os.fsync(dfd)
            finally:os.close(dfd)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
        return True

    def reconcile_deferred_plans(self):
        """Finish receipt updates if power failed after a child-batch commit."""
        from r2_queue_intake import complete_pending_part
        with self._connect() as db:
            rows=list(db.execute("SELECT j.payload,b.receipt FROM jobs j JOIN plate_batches b ON b.parent_id=j.id "
                                 "WHERE j.kind='catalogplan' AND j.state='completed' AND b.receipt!='' "
                                 "ORDER BY j.updated DESC LIMIT 1000"))
        base=os.path.dirname(self.path)
        for text,rel in rows:
            try:
                payload=json.loads(text)['data'];parent=payload.get('progress_parent')
                parts=rel.split(os.sep)
                if not parent or len(parts)<3 or any(p in ('','.','..') for p in parts):continue
                root=os.path.join(base,parts[0]);child=os.path.abspath(os.path.join(base,rel))
                if os.path.commonpath((root,child))!=root:continue
                complete_pending_part(root,parent,[child])
            except (OSError,ValueError,TypeError,KeyError) as exc:
                print('[queue] deferred receipt reconciliation skipped: %s'%exc,flush=True)

    def _sync_catalog_terminal(self, records, state, detail):
        from r2_queue_intake import sync_catalog_terminal
        roots = {}
        for record in records:
            try:
                payload=json.loads(record[2])['data']
                root=payload.get('plan_root','gcodes')
                if not isinstance(root,str) or root in ('','.','..') or os.path.basename(root)!=root:
                    raise ValueError('invalid catalog root')
                roots.setdefault(root,[]).append(record)
            except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
                print('[queue] invalid catalog status reference',flush=True)
        for root,items in roots.items():
            sync_catalog_terminal(os.path.join(os.path.dirname(self.path),root),items,state,detail)

    def reconcile_catalog_terminal(self):
        with self._connect() as db:
            rows=list(db.execute("SELECT id,kind,payload,state,detail FROM jobs WHERE kind IN ('catalogplan','strictsource','bricksplate') AND state IN ('failed','cancelled') ORDER BY updated DESC LIMIT 1000"))
        for jid,kind,text,state,detail in rows:
            self._sync_catalog_terminal([(jid,kind,text)],state.upper(),detail)

    def _sync_catalog_completed(self, records):
        from r2_queue_intake import sync_catalog_completed
        roots={}
        for record in records:
            try:
                payload=json.loads(record[2])['data'];root=payload.get('plan_root','gcodes')
                if not isinstance(root,str) or root in ('','.','..') or os.path.basename(root)!=root:
                    raise ValueError('invalid catalog root')
                roots.setdefault(root,[]).append(record)
            except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
                print('[queue] invalid completed catalog reference',flush=True)
        for root,items in roots.items():
            sync_catalog_completed(os.path.join(os.path.dirname(self.path),root),items)

    def reconcile_catalog_completed(self):
        with self._connect() as db:
            rows=list(db.execute("SELECT id,kind,payload FROM jobs WHERE kind IN ('strictsource','bricksplate') AND state='completed' ORDER BY updated DESC LIMIT 1000"))
        self._sync_catalog_completed(rows)

    def _sync_strict_resumed(self, records):
        from r2_queue_intake import sync_strict_states
        groups = {}
        for jid, kind, text in records:
            try:
                root = json.loads(text)['data'].get('plan_root', 'gcodes')
                if not isinstance(root, str) or root in ('', '.', '..') or os.path.basename(root) != root:
                    raise ValueError('invalid plan root')
                groups.setdefault(root, []).append((jid,kind,text))
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                print('[queue] invalid strict report recovery reference', flush=True)
        for root, items in groups.items():
            sync_strict_states(os.path.join(os.path.dirname(self.path),root),items,'QUEUED',None)

    def reconcile_strict_reports(self):
        """Repair recent cancellation/interruption receipts after a crash.

        A committed queue transition can precede its filesystem receipt. The
        bounded recent set keeps startup work independent of unlimited history.
        """
        from r2_queue_intake import sync_strict_states
        with self._connect() as db:
            rows = list(db.execute("SELECT id,kind,payload,state FROM jobs WHERE kind='strictsource' "
                                   "AND state IN ('cancelled','interrupted') ORDER BY updated DESC LIMIT 1000"))
        groups = {}
        for jid, kind, text, state in rows:
            try:
                root = json.loads(text)['data'].get('plan_root', 'gcodes')
                if not isinstance(root, str) or root in ('', '.', '..') or os.path.basename(root) != root:
                    raise ValueError('invalid plan root')
                groups.setdefault((root,state), []).append((jid,kind,text))
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                print('[queue] invalid strict report recovery reference', flush=True)
        for (root,state), records in groups.items():
            sync_strict_states(os.path.join(os.path.dirname(self.path),root),records,
                               state.upper(),None)

    def _sync_cancelled_report(self, record, detail):
        self._sync_cancelled_reports([record], detail)

    def _sync_cancelled_reports(self, records, detail):
        from r2_queue_intake import sync_strict_cancels
        groups = {}
        for record in records:
            if record[1] != 'strictsource': continue
            try:
                payload = json.loads(record[2])['data']
                root = payload.get('plan_root', 'gcodes')
                if not isinstance(root, str) or root in ('', '.', '..') or os.path.basename(root) != root:
                    raise ValueError('invalid strict plan root')
                groups.setdefault(root, []).append(record)
            except (ValueError, TypeError, KeyError, AttributeError, RecursionError):
                print('[queue] invalid strict cancellation report reference', flush=True)
        for root, items in groups.items():
            sync_strict_cancels(os.path.join(os.path.dirname(self.path), root), items, detail)

    def _discard_snapshot(self, jid):
        try:
            from r2_queue_intake import discard_snapshot
            discard_snapshot(os.path.dirname(self.path), jid)
        except OSError as exc:
            print('[queue] snapshot cleanup failed: %s' % exc, flush=True)

    def upgrade_intake(self, jid, kind, payload):
        """Atomically replace a raw intake snapshot with its executable data."""
        if kind not in ('range', 'blocks', 'texture', 'scale', 'twist', 'mirror', 'cake', 'mold', 'toolchain', 'stencil', 'litho', 'colorpic', 'plot', 'stringart', 'giftbox', 'shape', 'seal', 'ties', 'angles', 'moldblank', 'frame', 'framelist', 'bricks', 'figures', 'brickkit', 'labels', 'botanicals', 'filefix', 'obj', 'optimized', 'statusplot', 'plotcal', 'resonance', 'bridge'):
            raise ValueError('unsupported intake kind')
        text = json.dumps({'schema': self.SCHEMA, 'data': payload},
                          ensure_ascii=True, sort_keys=True, allow_nan=False)
        if len(text.encode('utf-8')) > self.MAX_PAYLOAD:
            raise ValueError('generator request too large')
        with self._connect() as db:
            cur = db.execute("UPDATE jobs SET kind=?, payload=?, updated=? "
                             "WHERE id=? AND kind=? AND state='queued'",
                             (kind, text, time.time(), jid, 'intake:' + kind))
            if cur.rowcount != 1:
                raise ValueError('intake no longer queued')

    def ids_through(self, cutoff):
        with self._connect() as db:
            return {row[0] for row in db.execute('SELECT id FROM jobs WHERE rowid<=?', (cutoff,))}

    def cancel_unclaimed(self, owned, cutoff=None):
        """Cancel waiting jobs not yet transferred to this process's worker."""
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            sql = "SELECT id,kind,payload FROM jobs WHERE state='queued'"
            params = ()
            if cutoff is not None:
                sql += ' AND rowid<=?'
                params = (cutoff,)
            records = [row for row in db.execute(sql, params) if row[0] not in owned]
            ids = [row[0] for row in records]
            for jid in ids:
                db.execute("UPDATE jobs SET state='cancelled',updated=?,detail=? "
                           "WHERE id=? AND state='queued'",
                           (time.time(), 'removed before watcher transfer', jid))
                db.execute('DELETE FROM job_retries WHERE job_id=?',(jid,))
        self._sync_cancelled_reports(records, 'removed before watcher transfer')
        self._sync_catalog_terminal(records,'CANCELLED','removed before watcher transfer')
        for jid in ids:
            self._discard_snapshot(jid)
            self._discard_output_stage(jid)
        return len(ids)

    def interrupted_count(self):
        with self._connect() as db:
            return db.execute("SELECT count(*) FROM jobs WHERE state='interrupted'").fetchone()[0]


def main():
    """Read-only inspection; the live watcher retains its exclusive owner lock."""
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description='Show persistent generator jobs (read only)')
    parser.add_argument('--data-dir', default=os.path.expanduser('~/printer_data'))
    args = parser.parse_args()
    path = Path(args.data_dir).expanduser().resolve() / '.r2-generator-queue.sqlite3'
    if not path.is_file() or path.is_symlink():
        parser.error('queue database missing or unsafe: %s' % path)
    import urllib.parse
    uri = 'file:' + urllib.parse.quote(str(path)) + '?mode=ro'
    db = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        rows = db.execute('SELECT id,kind,state,created,detail,payload FROM jobs ORDER BY rowid DESC LIMIT 100').fetchall()
        for jid, kind, state, created, detail, text in rows:
            try:
                source = json.loads(text)['data'].get('source', '?')
            except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
                source = '?'
            print('%s  %-8s %-11s %s  %s%s' %
                  (jid, kind, state, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(created)),
                   source, ('  ' + detail) if detail else ''))
    finally:
        db.close()


if __name__ == '__main__':
    main()
