"""Queued immutable FLOW requests through the existing FIFO.

Schema 1 remains .42 non-executable preflight. Explicit schema 2 delegates to
r2_flow_sd for .43 executable file generation, NEVER selection or autostart.
Both use bounded, atomic no-clobber publication and the same ACK/no-replay gates.
"""
import ast
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import time
import zipfile

from r2_flow_plan import Machine, canonical, freeze, manifest, serialize_preview

NAME = re.compile(r'FlowPlan-V([0-9]+)a-Cube--S[0-9.]+-H[0-9.]+-F[0-9.]+\.plan\.zip')
MAX_REQUEST = 8192
MAX_BUNDLE = 1024 * 1024


class FlowPlanError(ValueError):
    """Fixed local messages/status only: safe for queue and LCD display."""
    def __init__(self,message,status='Ungueltiger Auftrag'):
        super().__init__(message)
        self.status = status


def parse_request(raw):
    """Accept only the small literal numeric snapshot emitted by our macro."""
    try:
        if not isinstance(raw, str) or len(raw.encode()) > MAX_REQUEST:
            raise ValueError()
        data = ast.literal_eval(raw)
        if not isinstance(data, dict) or set(data) != {'schema','machine','explicit','saved'}:
            raise ValueError()
        if type(data['schema']) is not int or data['schema'] != 1:
            raise ValueError()
        if not all(isinstance(data[k],dict) for k in ('machine','explicit','saved')):
            raise ValueError()
        # No unused fields/strings in the durable request or its provenance.
        from r2_flow_plan import SAVED_KEYS, DEFAULTS
        if set(data['saved']) - set(SAVED_KEYS.values()):
            raise ValueError()
        if set(data['explicit']) - (set(DEFAULTS)|{'width'}):
            raise ValueError()
        try:
            spec = freeze(Machine(**data['machine']), data['explicit'], data['saved'])
        except ValueError as exc:
            # Only fixed, local validation categories reach the LCD. Never the
            # original parser/path exception (which may contain user text).
            message = str(exc)
            status = 'Parameter pruefen'
            if '1..400 layers' in message:status = 'Layerzahl 1..400'
            elif 'exceeds bed' in message:status = 'Brim ausser Bett'
            elif message.startswith(('hotend:','bed:')):status = 'Temperaturlimit'
            elif message.startswith(('speed:','accel:')):status = 'Bewegungslimit'
            elif message.startswith('flow:'):status = 'Flow 50..300'
            elif message.startswith('size:'):status = 'Size 10..120'
            elif 'machine snapshot' in message:status = 'Hardware pruefen'
            raise FlowPlanError('Invalid FLOW preflight snapshot - no file published',status) from None
        # Saved fields not selected by explicit overrides must also be valid
        # numbers. No arbitrary user text may enter the bundle or a queue key.
        for section in ('machine','explicit','saved'):
            for value in data[section].values():
                if type(value) not in (int,float):
                    raise ValueError()
                if not (-10000 <= value <= 10000):
                    raise ValueError()
        return spec, canonical(data)
    except FlowPlanError:
        raise
    except (ValueError, TypeError, SyntaxError, RecursionError, OverflowError):
        raise FlowPlanError('Invalid FLOW preflight snapshot - no file published') from None


def make_bundle(spec, request_json, tick=lambda:None):
    """Bounded, independently readable evidence; comments remain non-executable."""
    tick()
    receipt = manifest(spec)
    receipt['queue_contract'] = dict(kind='preflight-only', print_ready=False,
                                    immutable_request_sha256=hashlib.sha256(request_json.encode()).hexdigest(),
                                    request=json.loads(request_json))
    # The geometry receipt has its own hash. Seal the complete queue envelope too.
    receipt['bundle_manifest_sha256'] = hashlib.sha256(canonical(receipt).encode()).hexdigest()
    contents = {'manifest.json': (json.dumps(receipt,sort_keys=True,indent=2)+'\n').encode(),
                'preview.txt': serialize_preview(spec).encode()}
    if sum(map(len,contents.values())) > MAX_BUNDLE:
        raise FlowPlanError('FLOW preflight exceeds bundle limit')
    out = io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name,data in contents.items():
            tick()
            entry = zipfile.ZipInfo(name, (1980,1,1,0,0,0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            z.writestr(entry,data)
    raw = out.getvalue()
    # Read back both entries before publication, not just a zipfile exit code.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if z.testzip() is not None or set(z.namelist()) != set(contents):
            raise FlowPlanError('FLOW preflight bundle verification failed')
        for name,data in contents.items():
            if z.read(name) != data:
                raise FlowPlanError('FLOW preflight bundle verification failed')
    tick()
    return raw


def publish(directory, spec, request_json, tick=lambda:None):
    """Single-file commit point; concurrent writers never replace an old bundle.

    Symlink output directory rejected, including a pre-existing FlowPlan link.
    In-process cancellation may happen before commit, never in the few ops
    between successful link and return. Crash after link leaves a complete ZIP,
    not an unfinished ready marker. Unsupported hard links fail closed.
    """
    raw = make_bundle(spec,request_json,tick)
    return publish_bytes(directory, 'FlowPlan', NAME,
                         lambda v: 'FlowPlan-V%04da-Cube--S%g-H%g-F%g.plan.zip' % (v,spec.size,spec.height,spec.flow),
                         raw, tick)


def publish_bytes(directory, folder, pattern, name_for, raw, tick):
    """Shared pinned-directory, no-clobber commit for bounded verified artifacts."""
    root = Path(directory).resolve(strict=True)
    output = root/folder
    if output.is_symlink():
        raise FlowPlanError('FLOW preflight symlink output refused')
    output.mkdir(exist_ok=True)
    if output.resolve().parent != root or not output.is_dir():
        raise FlowPlanError('FLOW preflight output escapes gcode root')
    # Pin the real directory inode; subsequent operations must not follow a
    # swapped FlowPlan symlink. Pi/Linux supports O_DIRECTORY and O_NOFOLLOW.
    dfd = os.open(output,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    tmp = '.flow-plan-'+secrets.token_hex(16)+'.tmp'
    created = False
    try:
        # Serialize numbering across watcher processes too, without an uncancellable
        # blocking lock or a stale on-disk lock marker after a crash.
        for attempt in range(200):
            tick()
            try:
                fcntl.flock(dfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if attempt == 199:
                    raise FlowPlanError('FLOW preflight publication lock busy') from None
                time.sleep(0.02)
        version = 1+max((int(m[1]) for name in os.listdir(dfd)
                        if (m:=pattern.fullmatch(name))),default=0)
        fd = os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=dfd)
        created = True
        with os.fdopen(fd,'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        # Bounded conflict retries: do not spin forever under adversarial writers.
        for _ in range(100):
            tick()
            name = name_for(version)
            try:
                os.link(tmp,name,src_dir_fd=dfd,dst_dir_fd=dfd,follow_symlinks=False)
            except FileExistsError:
                version += 1
                continue
            os.fsync(dfd)
            return output/name,version
        raise FlowPlanError('FLOW preflight output collision limit reached')
    finally:
        try:
            if created:
                os.unlink(tmp,dir_fd=dfd)
        finally:
            os.close(dfd)


def _send(push,script):
    # The real Moonraker adapter returns False on timeout/HTTP failure; it does
    # not raise. Test/dict sinks commonly return None after successful delivery.
    if push(script) is False:
        raise FlowPlanError('FLOW UI unavailable - retry handshake')


def _ui(push, status, pending=False, extra=()):
    commands = ["SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=status VALUE='\"%s\"'" % status,
                'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=pending VALUE=%s' % pending]
    commands.extend(extra)
    _send(push,'\n'.join(commands))


def run(spec, request_json, directory, push, tick):
    success = False
    try:
        _ui(push,'Plan wird gebaut',True)
        target,version = publish(directory,spec,request_json,tick)
        success = True  # Publication is complete, even if the following UI push fails.
        ready_commands = [
            'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=version VALUE=%d' % version,
            'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=layers VALUE=%d' % spec.layers,
            'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=flow VALUE=%g' % spec.flow,
            'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=speed VALUE=%g' % spec.speed,
            'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=hotend VALUE=%g' % spec.hotend,
            'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=bed VALUE=%g' % spec.bed,
            'RESPOND MSG="FlowPlan/%s: preflight only - no print selected or started"' % target.name,
            'M117 Flow plan: NO print']
        try:
            _ui(push,'Plan bereit - KEIN Druck',False,ready_commands)
        except Exception:
            pass  # A presentation failure cannot un-publish or fail a committed bundle.
        return [str(target)]
    except BaseException as exc:
        if not success:
            try:
                _ui(push,'Abbruch oder Fehler')
            except Exception:
                pass
        # Preserve the actual queue cancellation type/STOP semantics. Every
        # other message is fixed; filesystem exceptions may contain user paths.
        if type(exc).__name__ == '_JobCancelled' or not isinstance(exc,Exception):
            raise
        raise FlowPlanError('FLOW preflight failed - no print job created') from None


def _ack(state,push):
    if 'ack_wait' not in state:
        return
    try:
        _send(push,'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=ack_nonce VALUE=%d' % int(state['ack_wait']))
    except Exception:
        return  # Retry ACK only, never repeat generation after a temporary UI failure.
    state.pop('ack_wait',None)


def poll(state, values, directory, enqueue, push, tick=lambda:None):
    nonce = values.get('flow_plan_nonce')
    hello_nonce = values.get('flow_plan_hello_nonce')
    if hello_nonce != state.get('hello_nonce'):
        state.update(hello_nonce=hello_nonce,hello_sent=False)
    if not state.get('hello_sent'):
        # Producer/consumer update order: no output until the new macro object
        # accepts our capability signal. ACK the primed (discarded, not replayed)
        # boot nonce, so a request lost during restart can be manually unlocked.
        primed = state.get('nonce',nonce) or '0'
        primed = int(primed) if str(primed).isdigit() and len(str(primed))<=20 else 0
        try:
            _send(push,'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=service_ready VALUE=True\n'
                 'SET_GCODE_VARIABLE MACRO=_FLOW_PLAN_UI VARIABLE=ack_nonce VALUE=%d' % primed)
        except Exception:
            return
        state['hello_sent'] = True
    _ack(state,push)
    if not state.get('started'):
        state.update(started=True,nonce=nonce)
        return
    if not nonce or nonce == state.get('nonce'):
        return
    state['nonce'] = nonce  # Invalid/rejected requests are not replayed on every pass.
    try:
        if not str(nonce).isdigit() or len(str(nonce)) > 20:
            raise FlowPlanError('Invalid FLOW preflight nonce')
        state['ack_wait'] = nonce
        raw = values.get('flow_plan_request')
        # Schema 2 is an explicitly requested executable FLOW job; schema 1
        # remains the unchanged comments-only preflight compatibility contract.
        from r2_flow_sd import is_print_request, parse_print_request, run as run_print
        from r2_smooth_sd import is_request as is_smooth, parse_request as parse_smooth, run as run_smooth
        from r2_pa_sd import is_request as is_pa, parse_request as parse_pa, run as run_pa
        from r2_retract_sd import is_request as is_retract, parse_request as parse_retract, run as run_retract
        from r2_temp_sd import is_request as is_temp, parse_request as parse_temp, run as run_temp
        from r2_iron_sd import is_request as is_iron, parse_request as parse_iron, run as run_iron
        producer = run
        job_kind = 'FlowPlan'
        parser = parse_request
        for matches, candidate_parser, candidate_run, kind in (
                (is_iron, parse_iron, run_iron, 'IronSD'),
                (is_temp, parse_temp, run_temp, 'TempSD'),
                (is_retract, parse_retract, run_retract, 'RetractSD'),
                (is_pa, parse_pa, run_pa, 'PASD'),
                (is_smooth, parse_smooth, run_smooth, 'SmoothSD'),
                (is_print_request, parse_print_request, run_print, 'FlowSD')):
            if matches(raw):
                parser, producer, job_kind = candidate_parser, candidate_run, kind
                break
        spec,request_json = parser(raw)
        try:
            _ui(push,'Wartet in globaler Queue',True)
        except Exception:
            pass
        accepted = enqueue(job_kind,'flow-plan:'+str(nonce),
                           lambda:producer(spec,request_json,directory,push,tick),ram_min=60)
        if not accepted:
            _ui(push,'Queue hat Plan abgelehnt')
    except Exception as exc:
        try:
            _ui(push,exc.status if isinstance(exc,FlowPlanError) else 'Queue/Auftrag Fehler')
        except Exception:
            pass
    finally:
        # Enqueue and its global queue count happen BEFORE acknowledgment.
        _ack(state,push)
