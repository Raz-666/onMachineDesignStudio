"""Whole original-parts-list G-code jobs, bounded batches, one atomic release.

This is NOT a substitute slicer and never fills missing source geometry.
All child output stays hidden until quantities, colors and file hashes agree.
Rejected rows are listed explicitly; available rows may form a partial job.
No printer commands, second queue, reboot replay or implicit print selection here.
"""
from collections import Counter,deque
from copy import deepcopy
import csv
import fcntl
import hashlib
import io
import json
import os
import re
from pathlib import Path
import shutil
import tempfile
from r2_catalog import CatalogError, atomic, identifier

MAX_JOB_INSTANCES=100000
MAX_PLATES=4096
MAX_OUTPUT_BYTES=4*1024**3
DISK_RESERVE_BYTES=256*1024**2


class BatchCapacityError(CatalogError):
    """Only quantity/multiple-row path capacity: split, never change geometry."""


class BricksJobError(CatalogError):
    def __init__(self,report,blocked):
        # Only a fixed local label and a number can enter the legacy error UI.
        super().__init__('Bricks: %d Teilepositionen gesperrt - Pruefbericht im Bricks-Ordner'%blocked)
        self.report=str(report)
        self.blocked=blocked


def fsync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def source_identity(geometry):
    # Alpha backing depends on the requested body color, not on source
    # revision. Bind original PNG hashes across batches/colors, retain full
    # rendered derivation in each row's independently hashed provenance.
    data=deepcopy(geometry)
    if 'texture_images' in data:
        data['texture_images']=[dict(url=x['url'],source_sha256=x['source_sha256']) for x in data['texture_images']]
    return data


def write_failure(parent,request,failures,checked,tick):
    reports=parent/'Pruefberichte';reports.mkdir(exist_ok=True)
    temp=Path(tempfile.mkdtemp(prefix='.pruefung-',dir=reports))
    try:
        report=dict(schema='r2-bricks-job-check/1',status='BLOCKED',actual_gcode=False,
                    complete=False,autostart=False,request_sha256=digest(request),
                    requested_parts=request['parts'],settings=request['settings'],
                    checked_rows=checked,blocked_rows=len(failures),failures=failures,
                    partial_gcode_published=False,physical_print_verified=False)
        atomic(temp/'pruefung.json',(json.dumps(report,indent=2,ensure_ascii=True)+'\n').encode())
        # Never render arbitrary remote error text as Klipper commands.
        text=['# Bricks: Auftrag nicht erzeugt','',
              'Dieser Versuch hat keine Ausgabe veroeffentlicht. Ein folgender Teilauftrag kann verfuegbare Teile erzeugen.',
              'Alle Teilepositionen geprüft: %d. Gesperrt: %d.'%(checked,len(failures)),'']
        for f in failures:
            text.append('- Position %d: %s, Farbe %s, Anzahl %d: %s'%
                        (f['row']+1,f['part'],f['color'],f['quantity'],f['category']))
            attempts=f.get('pose_attempts',[])
            if attempts:text.append('  Drucklagen geprueft: '+', '.join(a['pose'] for a in attempts)+'. Konkrete Ursachen und Quellhashes: pruefung.json.')
        text+=['','Details und eingefrorene Anforderung: pruefung.json.',
               'Fehlende Quelle/Druckbarkeit wird nicht durch Ersatzgeometrie umgangen.']
        atomic(temp/'PRUEFUNG.md',('\n'.join(text)+'\n').encode())
        fsync_dir(temp)
        with (reports/'.pruefung.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            for n in range(1,1000000):
                dest=reports/('Pruefung-V%04d'%n)
                if not dest.exists():break
            else:raise CatalogError('Bricks: keine freie Pruefversion')
            tick();temp.rename(dest);fsync_dir(reports)
        return dest/'pruefung.json'
    finally:
        if temp.exists():shutil.rmtree(temp)


def verify_plate(path,record,tick=lambda:None):
    """Read emitted bytes independently of the quantity manifest before accepting."""
    expected={item['name'] for item in record['instances']}
    if len(expected)!=len(record['instances']):raise CatalogError('Bricks: doppelte Objektnamen')
    defined=[];printed=Counter();active=None;starts=ends=0
    layer=0;changes=[];pending_color=False
    with Path(path).open() as stream:
        for number,line in enumerate(stream):
            if number%1024==0:tick()
            if line.strip()==';LAYER_CHANGE':layer+=1
            if line.startswith('_BRICKS_COLOR_CHANGE'):
                match=re.fullmatch(r'_BRICKS_COLOR_CHANGE COLOR=(RB_[0-9]{1,6}|RGB_[0-9A-F]{6})\n?',line)
                if not match or active not in expected or pending_color:
                    raise CatalogError('Bricks: Farbwechsel ohne sichere Instanz/Extrusion')
                changes.append(dict(before_layer=layer,object=active,color=match[1]));pending_color=True
            if line.startswith('EXCLUDE_OBJECT_DEFINE NAME='):defined.append(line.split('NAME=')[1].split()[0])
            if line.startswith('EXCLUDE_OBJECT_START NAME='):
                active=line.split('NAME=')[1].strip()
                if active not in expected:raise CatalogError('Bricks: unbekannte extrudierte Instanz')
            if line.startswith('EXCLUDE_OBJECT_END NAME='):active=None
            if line.startswith('PRINT_START '):starts+=1
            if line.strip()=='PRINT_END':ends+=1
            if line.startswith('G1 ') and re.search(r'\b[XY]-?[0-9]',line):
                e=re.search(r'\bE(-?[0-9.]+)',line)
                if e and float(e[1])>0:
                    if active not in expected:raise CatalogError('Bricks: Extrusion ohne Originalteil-Instanz')
                    printed[active]+=1;pending_color=False
    if (len(defined)!=len(expected) or set(defined)!=expected or set(printed)!=expected or starts!=1 or ends!=1):
        raise CatalogError('Bricks: G-Code-Objekt-/Start-/Endabgleich fehlgeschlagen')
    if pending_color or changes!=record.get('filament_plan',{}).get('changes',[]):
        raise CatalogError('Bricks: G-Code-Farbwechselplan stimmt nicht mit echter Ausgabe ueberein')
    return dict(objects=len(expected),extrusion_segments=sum(printed.values()),exact=True,manual_color_changes=len(changes))


def reconcile(rows,plates):
    """Independent multiset and per-row copy completeness; no success by count only."""
    expected=Counter();actual=Counter();copies=set();per_row=Counter()
    for index,row in enumerate(rows):expected[(index,str(row['id']),str(row['color']))]+=row['quantity']
    for plate in plates:
        for item in plate['instances']:
            key=(item['row'],str(item['part']),str(item['color']))
            if str(item['color'])!=str(plate['requested_color']):raise CatalogError('Bricks: Farbplatten-Abgleich fehlgeschlagen')
            token=key+(item['row_copy'],)
            if token in copies:raise CatalogError('Bricks: doppelte Originalteil-Instanz')
            copies.add(token);actual[key]+=1;per_row[item['row']]+=1
            if type(item['row_copy']) is not int or not 1<=item['row_copy']<=rows[item['row']]['quantity']:
                raise CatalogError('Bricks: ungueltige Originalteil-Kopiennummer')
    if actual!=expected:raise CatalogError('Bricks: Mengen-/Teile-/Farbabgleich fehlgeschlagen')
    return dict(requested_instances=sum(expected.values()),generated_instances=sum(actual.values()),
                requested_rows=len(rows),generated_rows=len(per_row),exact=True)


def _build_complete(http,basket,output,batch_builder,settings,tick=lambda:None,missing_parts=None,original_basket=None,failed_parts=None,flat_output=False):
    from r2_bricks_gcode import MAX_INSTANCES,file_sha256
    if not isinstance(basket,(list,tuple)) or not basket:
        raise CatalogError('Bricks: leere/ungueltige Teileliste')
    if len(basket)>MAX_PLATES:raise CatalogError('Bricks: mehr Teilepositionen als Plattenbudget')
    rows=deepcopy(basket);settings=deepcopy(settings)
    for row in rows:
        if not isinstance(row,dict) or type(row.get('quantity')) is not int or row['quantity']<1:
            raise CatalogError('Bricks: ungueltige Originalteil-Menge')
        if not isinstance(row.get('id'),str):raise CatalogError('Bricks: Originalteil-ID fehlt')
        identifier(row['id'])
        if not isinstance(row.get('data'),dict):raise CatalogError('Bricks: Originalteil-Quelldaten fehlen')
        if str(row['data'].get('part_num',''))!=row['id']:raise CatalogError('Bricks: Teilelisten-ID passt nicht zur Quelle')
        color=str(row.get('color',''))
        if not color.isascii() or not color.isdecimal() or not 1<=len(color)<=6:
            raise CatalogError('Bricks: ungueltige Quell-Farb-ID')
    if sum(row['quantity'] for row in rows)>MAX_JOB_INSTANCES:
        raise CatalogError('Bricks: Teileliste ueber 100000 Exemplaren')
    request=dict(parts=deepcopy(original_basket if original_basket is not None else rows),settings=deepcopy(settings));request_hash=digest(request)
    missing_parts=list(missing_parts or []);failed_parts=list(failed_parts or [])
    # R30: a strict plate folder is already the plate itself; flat_output writes its
    # OriginalGcode-V folder directly there instead of a second Bricks level.
    parent=Path(output) if flat_output else Path(output)/'Bricks';parent.mkdir(parents=True,exist_ok=True)
    target=Path(tempfile.mkdtemp(prefix='.original-gcode-',dir=parent))
    work=target/'.batches';work.mkdir()
    plates=[];failures=[];receipts={};source_versions={};row_versions={};blocked=set()
    first_manifest=None;total_bytes=0;copy_offsets={};pair_copies=Counter()
    for i,row in enumerate(rows):
        pair=(str(row['id']),str(row['color']));copy_offsets[i]=pair_copies[pair];pair_copies[pair]+=row['quantity']
    # Cursor ranges, not 100000 expanded instance objects. Keep normal mixed
    # part packing inside each bounded chunk, including old <=32-part jobs.
    pending=deque();group=[];used=0
    for index,row in enumerate(rows):
        offset=0
        while offset<row['quantity']:
            n=min(MAX_INSTANCES-used,row['quantity']-offset)
            group.append((index,offset,n));used+=n;offset+=n
            if used==MAX_INSTANCES:pending.append(group);group=[];used=0
    if group:pending.append(group)
    try:
        while pending:
            tick();selection=[r for r in pending.popleft() if r[0] not in blocked]
            if not selection:continue
            if len(plates)>=MAX_PLATES:raise CatalogError('Bricks: Plattenbudget erreicht - keine Teilausgabe')
            if shutil.disk_usage(target).free<DISK_RESERVE_BYTES:
                raise CatalogError('Bricks: zu wenig freier Speicher - keine Teilausgabe')
            batch=[]
            for index,offset,n in selection:
                r=deepcopy(rows[index]);r['quantity']=n;batch.append(r)
            try:
                files=batch_builder(http,batch,work,tick=tick,**settings)
            except BatchCapacityError:
                size=sum(n for _,_,n in selection)
                if size==1:raise
                left=[];right=[];remaining=size//2
                for index,offset,n in selection:
                    take=min(n,remaining)
                    if take:left.append((index,offset,take))
                    if take<n:right.append((index,offset+take,n-take))
                    remaining-=take
                pending.appendleft(right);pending.appendleft(left);continue
            except (CatalogError,KeyError,TypeError,ValueError) as error:
                from r2_retry_policy import is_transient
                if is_transient(error): raise
                if len(selection)>1:
                    # Locate every rejected row without repeatedly regrouping
                    # the same failing batch or hiding later bad originals.
                    pending.extendleft(reversed([[item] for item in selection]));continue
                index,offset,n=selection[0];row=rows[index];blocked.add(index)
                failures.append(dict(row=index,part=str(row['id']),color=str(row['color']),
                    quantity=row['quantity'],category='Quelle oder Druckbarkeit nicht freigegeben',
                    error_type=type(error).__name__,detail=str(error)[:2000],
                    source=getattr(error,'bricks_source',None),
                    pose_attempts=getattr(error,'bricks_pose_attempts',[]),
                    geometry_evidence=getattr(error,'bricks_geometry_evidence',None)))
                continue
            child=Path(files[-1]);data=json.loads(child.read_text());changed=False
            for local,(index,offset,n) in enumerate(selection):
                row=rows[index];part=data['parts'][local];current=digest(source_identity(part['geometry']));ident=str(row['id'])
                if ((index in row_versions and row_versions[index]!=current)
                        or (ident in source_versions and source_versions[ident]!=current)):
                    blocked.add(index);changed=True
                    failures.append(dict(row=index,part=ident,color=str(row['color']),quantity=row['quantity'],
                        category='Quellgeometrie zwischen Chargen geaendert',error_type='SourceChanged',detail='Keine gemischte Quellrevision freigegeben'))
                    continue
                row_versions[index]=current;source_versions[ident]=current
                if index not in receipts:
                    receipts[index]=deepcopy(part);receipts[index]['quantity']=row['quantity']
            if changed:shutil.rmtree(child.parent);continue
            if first_manifest is None:first_manifest=deepcopy(data)
            if len(plates)+len(data['plates'])>MAX_PLATES:raise CatalogError('Bricks: Plattenbudget erreicht - keine Teilausgabe')
            for record in data['plates']:
                tick();src=child.parent/record['file']
                if file_sha256(src)!=record['gcode_sha256']:raise CatalogError('Bricks: Chargen-Dateihash stimmt nicht')
                record['extrusion_check']=verify_plate(src,record,tick)
                name='plate-%05d.gcode'%(len(plates)+1)
                total_bytes+=src.stat().st_size
                if total_bytes>MAX_OUTPUT_BYTES:raise CatalogError('Bricks: Ausgabe-Speicherbudget erreicht - keine Teilausgabe')
                src.rename(target/name);record['file']=name
                proof=record.get('independent_original_source_check')
                if proof:
                    # Child proof rows use the child batch's local indices;
                    # bind them to the final manifest exactly like instances.
                    proof['mesh_audits']={str(selection[int(local)][0]):audit for local,audit in proof['mesh_audits'].items()}
                    for field_record in proof['source_fields']:
                        field_record['row']=selection[field_record['row']][0]
                for item in record['instances']:
                    index,offset,n=selection[item['row']]
                    item['row']=index;item['row_copy']=offset+item['copy']
                    item['copy']=copy_offsets[index]+item['row_copy']
                plates.append(record)
            shutil.rmtree(child.parent)
        if failures:
            report=write_failure(parent,request,failures,len(rows),tick)
            raise BricksJobError(report,len(failures))
        parts=[receipts[i] for i in sorted(receipts)]
        if len(parts)!=len(rows):raise CatalogError('Bricks: fehlender Quellnachweis')
        summary=reconcile(rows,plates)
        omitted=missing_parts+failed_parts
        if omitted:
            summary['requested_instances'] += sum(item['quantity'] for item in omitted)
            summary['requested_rows'] += len(omitted)
            summary['exact'] = False
        unknown_sets = sum(item['quantity'] for item in omitted if item.get('quantity_unit') == 'sets')
        if unknown_sets:
            summary.update(unknown_inventory_sets=unknown_sets, requested_count_is_mixed_units=True)
        shutil.rmtree(work)
        manifest=first_manifest
        manifest.update(schema='r2-original-bricks-gcode/2',parts=parts,plates=plates,
                        request_sha256=request_hash,complete_parts_list=not omitted,
                        missing_parts=missing_parts,failed_parts=failed_parts,quantity_check=summary,actual_gcode=True,autostart=False,
                        assembled_set=False,physical_fit_verified=False,
                        section_material_rule='strict contours with bounded positive-winding union for intersecting or same-oriented nested source contours',
                        batching=dict(max_instances_per_batch=MAX_INSTANCES,
                                      max_part_types_per_batch=MAX_INSTANCES,output_bytes=total_bytes,
                                      mixed_part_packing_within_batch=True,global_packing_optimum=False))
        # One shared version namespace with the old batch producer, no overwrite.
        with (parent/'.original-gcode.lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            for version in range(1,1000000):
                destination=parent/('OriginalGcode-V%04d'%version)
                if not destination.exists():break
            else:raise CatalogError('Bricks: keine freie Ausgabeversion')
            files=[]
            for number,record in enumerate(plates,1):
                tick();old=target/record['file'];name='V%04d_Bricks_C%s_P%04d.gcode'%(version,record['requested_color'],number)
                old.rename(target/name);record['file']=name
                if file_sha256(target/name)!=record['gcode_sha256']:raise CatalogError('Bricks: Enddateihash stimmt nicht')
                # The plate bytes and independent geometry proof are sealed.
                # Render a sibling without rewriting the already hashed G-code;
                # the private directory is renamed as one durable unit.
                from r2_preview_publish import prepare as prepare_previews
                with tempfile.TemporaryDirectory(prefix='.r2-preview-',dir=target) as preview_dir:
                    pairs,notes=prepare_previews([(str(target/name),str(target/name))],preview_dir,
                                                 tick=tick,embed_metadata=False)
                    if len(pairs)>1:
                        os.link(pairs[1][0],pairs[1][1],follow_symlinks=False)
                        record['preview_file']=name+'.png.gcode'
                        record['preview_sha256']=file_sha256(target/record['preview_file'])
                    record['preview_status']=('omitted' if len(pairs)==1 else
                                              'partial' if any(x[0]=='partial' for x in notes) else 'complete')
                    for status,_,reason in notes:
                        print('[preview] %s: %s (%s)'%(name,status,reason),flush=True)
                files.append(name)
            # Auditable per-row exact BOM and explicit manual per-plate color plan.
            stream=io.StringIO(newline='');writer=csv.writer(stream)
            writer.writerow(['position','part','color','requested','generated','source_sha256','contributions_json'])
            missing_positions={item['position'] for item in omitted}
            positions=[i+1 for i in range(len(original_basket if original_basket is not None else rows)) if i+1 not in missing_positions]
            for i,row in enumerate(parts):
                writer.writerow([positions[i],row['id'],row['color'],row['quantity'],row['quantity'],
                                 digest(row['geometry']),json.dumps(row['data'].get('contributions',{}),sort_keys=True)])
            for item in missing_parts:
                writer.writerow([item['position'],item['part'],item['color'],item['quantity'],0,'',json.dumps({'missing_reason':item['reason']},ensure_ascii=True)])
            for item in failed_parts:
                writer.writerow([item['position'],item['part'],item['color'],item['quantity'],0,'',json.dumps({'failure_reason':item['reason']},ensure_ascii=True)])
            atomic(target/'BOM.csv',stream.getvalue().encode())
            plan=['# Bricks-Druckplan','',
                  ('Teilauftrag: nicht erzeugte Positionen siehe unten.' if omitted else 'Vollständige Teileliste.'),
                  'Kein montierter Satz und keine physische Passungsfreigabe.',
                  'Alle Platten einzeln bewusst auswählen/starten. Kein automatischer Folgeplattenstart.',
                  'Vor jeder Platte angegebene Original-Farb-ID als Filament laden. Stützen ggf. entfernen.',
                  'Keine Zuordnung von RGB zu einem ungeprüften Werkzeug.',
                  'Dekorwechsel: bei jeder angekuendigten Farbe normal pausieren, manuell laden/primen, Austritt entfernen und RESUME bestaetigen. Kein automatisches Entladen/Purgen.','',
                  'Mengenabgleich: %d / %d Exemplare, %d Teilepositionen.'%
                  (summary['generated_instances'],summary['requested_instances'],summary['requested_rows']),'',
                  '| Platte | Datei | Original-Farb-ID | Exemplare |','|---|---|---|---|']
            for n,p in enumerate(plates,1):plan.append('| %d | %s | %s | %d |'%(n,p['file'],p['requested_color'],len(p['instances'])))
            if missing_parts:
                plan.extend(['', '## Fehlende / nicht erzeugte Teile'] + ['- %(quantity)s x %(part)s, Farbe %(color)s: %(reason)s' % item for item in missing_parts] + [''])
            if failed_parts:
                plan.extend(['', '## Nicht verarbeitbare Teile'] + ['- %(quantity)s x %(part)s, Farbe %(color)s: %(reason)s' % item for item in failed_parts] + [''])
            for n,p in enumerate(plates,1):
                for change in p.get('filament_plan',{}).get('changes',[]):
                    plan.append('- Platte %d, vor Schicht %d, %s: %s manuell laden/primen, dann RESUME.'%(n,change['before_layer'],change['object'],change['color']))
            atomic(target/'DRUCKPLAN.md',('\n'.join(plan)+'\n').encode())
            manifest['documents']={name:file_sha256(target/name) for name in ('BOM.csv','DRUCKPLAN.md')}
            atomic(target/'manifest.json',(json.dumps(manifest,indent=2)+'\n').encode())
            fsync_dir(target);tick();target.rename(destination);fsync_dir(parent)
        return [str(destination/name) for name in files]+[str(destination/'manifest.json')]
    finally:
        if target.exists():shutil.rmtree(target)


def write_empty_gcode(path, settings, *, explicit_empty=False):
    """Write a deliberately empty manual print using the normal start/end macros."""
    from r2_bricks_gcode import validate_settings
    checked_settings = dict(orientation='ORIGINAL', support_mode='OFF', color_mode='OFF')
    checked_settings.update(settings)
    validate_settings(**checked_settings)
    material = settings['material']
    layer_h = settings['layer_h']
    nozzle = settings['nozzle']
    reason = ('; R2 Bricks: EXPLICIT EMPTY REQUEST - NO PARTS\n'
              if explicit_empty else '; R2 Bricks: NO PART GEOMETRY AVAILABLE\n')
    instructions = ('; Select and start manually; this file contains no part geometry.\n'
                    if explicit_empty else '; Select and start manually; see accompanying missing-parts report.\n')
    body = (reason +
            '; Explicit empty job: normal PRINT_START purge, then PRINT_END.\n' +
            instructions +
            '; R2-POSTPROC v5\n'
            '_FILE_INFO MATERIAL=%s LAYER_HEIGHT=%.5f TOTAL_LAYERS=1 '
            'LINE_WIDTH=%.4f NOZZLE=%g BY_OBJECT=0\n'
            'PRINT_START MATERIAL=%s LAYER_HEIGHT=%.5f TOTAL_LAYERS=1\n'
            'PRINT_END\n' % (material, layer_h, nozzle * 1.08, nozzle, material, layer_h))
    atomic(Path(path), body.encode('ascii'))


def _publish_missing_only_job(output, original, settings, missing_parts, tick, flat_output=False):
    """Publish a manual, explicitly empty job; never fabricate part geometry.

    PRINT_START owns the normal configured purge sequence. No second purge is
    injected here. This path is reached only after validated rows all failed
    because their source was unavailable; transient failures still propagate.
    """
    from r2_bricks_gcode import file_sha256, validate_settings
    checked_settings = dict(orientation='ORIGINAL', support_mode='OFF', color_mode='OFF')
    checked_settings.update(settings)
    validate_settings(**checked_settings)
    parent = Path(output) if flat_output else Path(output) / 'Bricks'
    parent.mkdir(parents=True, exist_ok=True)
    target = Path(tempfile.mkdtemp(prefix='.original-gcode-', dir=parent))
    try:
        tick()
        with (parent / '.original-gcode.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for version in range(1, 1000000):
                destination = parent / ('OriginalGcode-V%04d' % version)
                if not os.path.lexists(destination):
                    break
            else:
                raise CatalogError('Bricks: keine freie Ausgabeversion')
            name = 'V%04d_Bricks_Empty.gcode' % version
            write_empty_gcode(target / name, settings)
            plan = ['# Bricks: keine Teile verfuegbar', '',
                    'Nur normaler Start mit Purge und Druckende; keine Teile.',
                    'Datei manuell auswaehlen und starten. Kein automatischer Start.', '']
            plan += ['- %(quantity)s x %(part)s, Farbe %(color)s: %(reason)s' % x
                     for x in missing_parts]
            atomic(target / 'DRUCKPLAN.md', ('\n'.join(plan) + '\n').encode('utf-8'))
            manifest = dict(schema='r2-original-bricks-gcode/2', status='NO_PARTS',
                empty_job=True, actual_gcode=True, autostart=False,
                complete_parts_list=False, physical_fit_verified=False,
                request_sha256=digest(dict(parts=original, settings=settings)),
                missing_parts=missing_parts, failed_parts=[], parts=[],
                quantity_check=dict(requested_instances=sum(x['quantity'] for x in missing_parts),
                                    generated_instances=0, requested_rows=len(missing_parts),
                                    generated_rows=0, exact=False,
                                    unknown_inventory_sets=sum(x['quantity'] for x in missing_parts if x.get('quantity_unit') == 'sets'),
                                    requested_count_is_mixed_units=any(x.get('quantity_unit') == 'sets' for x in missing_parts)),
                plates=[dict(file=name, requested_color=None, instances=[],
                             gcode_sha256=file_sha256(target / name), empty_job=True)])
            atomic(target / 'manifest.json', (json.dumps(manifest, indent=2, ensure_ascii=True)+'\n').encode())
            fsync_dir(target)
            tick()
            target.rename(destination)
            fsync_dir(parent)
        return [str(destination / name), str(destination / 'manifest.json')]
    finally:
        if target.exists():
            shutil.rmtree(target)


def build(http,basket,output,batch_builder,settings,tick=lambda:None,allow_partial=True,flat_output=False):
    """Produce every usable row; list omitted rows explicitly, never invent parts."""
    original=deepcopy(basket);settings=deepcopy(settings)
    remaining=[(i,deepcopy(row)) for i,row in enumerate(original)]
    missing=[];failed=[]
    while remaining:
        tick()
        try:
            return _build_complete(http,[row for _,row in remaining],output,batch_builder,settings,tick,
                                   missing_parts=missing,original_basket=original,failed_parts=failed,flat_output=flat_output)
        except BricksJobError as exc:
            if not allow_partial:raise
            with open(exc.report,encoding='utf8') as stream:failure=json.load(stream)
            bad={int(item['row']):item for item in failure['failures']}
            if not bad or any(i<0 or i>=len(remaining) for i in bad):raise
            next_rows=[]
            for index,(position,row) in enumerate(remaining):
                if index in bad:
                    item=bad[index]
                    issue=dict(position=position+1,part=str(row['id']),color=str(row['color']),
                               quantity=row['quantity'],reason=str(item.get('detail') or item.get('category') or 'Verarbeitung fehlgeschlagen')[:500])
                    if item.get('error_type') in ('CatalogSourceMissing','CatalogInventoryUnavailable'):
                        if item.get('error_type')=='CatalogInventoryUnavailable':
                            issue.update(source_status='inventory-unknown',quantity_unit='sets',
                                         set_num=row['data']['source_set'])
                        missing.append(issue)
                    else:failed.append(issue)
                else:next_rows.append((position,row))
            if not next_rows:
                # Explicitly requested all-missing jobs may still contain the
                # standard start/purge/end; never turn unsafe geometry or
                # failed validation into an apparently successful print.
                if missing and not failed:
                    return _publish_missing_only_job(output, original, settings, missing, tick, flat_output=flat_output)
                raise
            remaining=next_rows
    raise CatalogError('Bricks: kein Teil konnte erzeugt werden')
