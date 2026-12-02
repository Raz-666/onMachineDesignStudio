"""Whole original-parts-list G-code jobs, bounded batches, one atomic release.

This is NOT a substitute slicer and never fills missing source geometry.
All child output stays hidden until quantities, colors and file hashes agree.
A rejected row yields a diagnosis, never a successful partial set. No printer
commands, second queue, reboot replay or implicit print selection here.
"""
from collections import Counter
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
              'Keine druckbare Teilausgabe freigegeben. Alte Ausgaben bleiben unverändert.',
              'Alle Teilepositionen geprüft: %d. Gesperrt: %d.'%(checked,len(failures)),'']
        for f in failures:
            text.append('- Position %d: %s, Farbe %s, Anzahl %d: %s'%
                        (f['row']+1,f['part'],f['color'],f['quantity'],f['category']))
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
    with Path(path).open() as stream:
        for number,line in enumerate(stream):
            if number%1024==0:tick()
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
                    printed[active]+=1
    if (len(defined)!=len(expected) or set(defined)!=expected or set(printed)!=expected or starts!=1 or ends!=1):
        raise CatalogError('Bricks: G-Code-Objekt-/Start-/Endabgleich fehlgeschlagen')
    return dict(objects=len(expected),extrusion_segments=sum(printed.values()),exact=True)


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


def build(http,basket,output,batch_builder,settings,tick=lambda:None):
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
    request=dict(parts=deepcopy(rows),settings=deepcopy(settings));request_hash=digest(request)
    parent=Path(output)/'Bricks';parent.mkdir(parents=True,exist_ok=True)
    target=Path(tempfile.mkdtemp(prefix='.original-gcode-',dir=parent))
    work=target/'.batches';work.mkdir()
    plates=[];failures=[];receipts=[];source_versions={};first_manifest=None;total_bytes=0;pair_copies=Counter()
    try:
        for index,row in enumerate(rows):
            tick();done=0;chunk=min(row['quantity'],MAX_INSTANCES);fingerprint=None;row_receipt=None
            while done<row['quantity']:
                tick()
                if len(plates)>=MAX_PLATES:raise CatalogError('Bricks: Plattenbudget erreicht - keine Teilausgabe')
                if shutil.disk_usage(target).free<DISK_RESERVE_BYTES:
                    raise CatalogError('Bricks: zu wenig freier Speicher - keine Teilausgabe')
                amount=min(chunk,row['quantity']-done)
                selection=deepcopy(row);selection['quantity']=amount
                try:
                    files=batch_builder(http,[selection],work,tick=tick,**settings)
                except BatchCapacityError:
                    if amount==1:raise
                    chunk=max(1,amount//2);continue
                except (CatalogError,KeyError,TypeError,ValueError) as error:
                    failures.append(dict(row=index,part=str(row['id']),color=str(row['color']),
                        quantity=row['quantity'],category='Quelle oder Druckbarkeit nicht freigegeben',
                        error_type=type(error).__name__,detail=str(error)[:2000]))
                    break
                child=Path(files[-1]);data=json.loads(child.read_text())
                part=data['parts'][0];current=digest(part['geometry'])
                if (fingerprint is not None and fingerprint!=current) or (str(row['id']) in source_versions and source_versions[str(row['id'])]!=current):
                    failures.append(dict(row=index,part=str(row['id']),color=str(row['color']),quantity=row['quantity'],
                        category='Quellgeometrie zwischen Chargen geaendert',error_type='SourceChanged',detail='Keine gemischte Quellrevision freigegeben'))
                    shutil.rmtree(child.parent);break
                fingerprint=current;source_versions[str(row['id'])]=current
                if first_manifest is None:first_manifest=deepcopy(data)
                if row_receipt is None:
                    row_receipt=deepcopy(part);row_receipt['quantity']=row['quantity']
                if len(plates)+len(data['plates'])>MAX_PLATES:raise CatalogError('Bricks: Plattenbudget erreicht - keine Teilausgabe')
                for record in data['plates']:
                    tick();src=child.parent/record['file']
                    if file_sha256(src)!=record['gcode_sha256']:raise CatalogError('Bricks: Chargen-Dateihash stimmt nicht')
                    record['extrusion_check']=verify_plate(src,record,tick)
                    name='plate-%05d.gcode'%(len(plates)+1)
                    total_bytes+=src.stat().st_size
                    if total_bytes>MAX_OUTPUT_BYTES:raise CatalogError('Bricks: Ausgabe-Speicherbudget erreicht - keine Teilausgabe')
                    src.rename(target/name);record['file']=name
                    for item in record['instances']:
                        item['row']=index;item['row_copy']=done+item['copy']
                        item['copy']=pair_copies[(str(row['id']),str(row['color']))]+item['row_copy']
                    plates.append(record)
                shutil.rmtree(child.parent)
                done+=amount
            if row_receipt is not None:receipts.append((index,row_receipt))
            pair_copies[(str(row['id']),str(row['color']))]+=row['quantity']
        if failures:
            report=write_failure(parent,request,failures,len(rows),tick)
            raise BricksJobError(report,len(failures))
        parts=[p for _,p in receipts]
        if len(parts)!=len(rows):raise CatalogError('Bricks: fehlender Quellnachweis')
        summary=reconcile(rows,plates)
        shutil.rmtree(work)
        manifest=first_manifest
        manifest.update(schema='r2-original-bricks-gcode/2',parts=parts,plates=plates,
                        request_sha256=request_hash,complete_parts_list=True,
                        quantity_check=summary,actual_gcode=True,autostart=False,
                        assembled_set=False,physical_fit_verified=False,
                        section_material_rule='strict contours with bounded positive-winding union for intersecting or same-oriented nested source contours',
                        batching=dict(max_instances_per_batch=MAX_INSTANCES,
                                      max_live_part_plans=1,output_bytes=total_bytes,
                                      optimized_across_part_rows=False))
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
                files.append(name)
            # Auditable per-row exact BOM and explicit manual per-plate color plan.
            stream=io.StringIO(newline='');writer=csv.writer(stream)
            writer.writerow(['position','part','color','requested','generated','source_sha256','contributions_json'])
            for i,row in enumerate(parts):
                writer.writerow([i+1,row['id'],row['color'],row['quantity'],row['quantity'],
                                 digest(row['geometry']),json.dumps(row['data'].get('contributions',{}),sort_keys=True)])
            atomic(target/'BOM.csv',stream.getvalue().encode())
            plan=['# Bricks-Druckplan','',
                  'Vollständige Teileliste, kein montierter Satz und keine physische Passungsfreigabe.',
                  'Alle Platten einzeln bewusst auswählen/starten. Kein automatischer Folgeplattenstart.',
                  'Vor jeder Platte angegebene Original-Farb-ID als Filament laden. Stützen ggf. entfernen.',
                  'Keine Zuordnung von RGB zu einem ungeprüften Werkzeug.','',
                  'Mengenabgleich: %d / %d Exemplare, %d Teilepositionen.'%
                  (summary['generated_instances'],summary['requested_instances'],summary['requested_rows']),'',
                  '| Platte | Datei | Original-Farb-ID | Exemplare |','|---|---|---|---|']
            for n,p in enumerate(plates,1):plan.append('| %d | %s | %s | %d |'%(n,p['file'],p['requested_color'],len(p['instances'])))
            atomic(target/'DRUCKPLAN.md',('\n'.join(plan)+'\n').encode())
            manifest['documents']={name:file_sha256(target/name) for name in ('BOM.csv','DRUCKPLAN.md')}
            atomic(target/'manifest.json',(json.dumps(manifest,indent=2)+'\n').encode())
            fsync_dir(target);tick();target.rename(destination);fsync_dir(parent)
        return [str(destination/name) for name in files]+[str(destination/'manifest.json')]
    finally:
        if target.exists():shutil.rmtree(target)
