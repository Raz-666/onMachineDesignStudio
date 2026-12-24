"""Collect actual complete jobs, preserve provenance, wrap real moves, make print ZIP.
Not a software-source archive; the numbered UPDATE ZIP is built from Git later.
"""
import hashlib,json,lzma,shutil,sys,zipfile
from pathlib import Path
sys.path.insert(0,'tools')
import r2_practical as p
ROOT=Path.cwd();E=ROOT/'docs-notes/verification-26.106';L=ROOT/'releases/practical106'
output=L/'print-package';output.mkdir(exist_ok=True)
records=[]
jobs=json.loads((L/'delivery/jobs.json').read_text())
for entry in jobs:
    entry['label']=Path(entry['manifest']).parts[3]
progress=json.loads((L/'sets/progress.json').read_text())
for entry in progress['results']:
    if entry['status']=='GENERATED' and entry['set_num']!='6569161-1':
        jobs.append(dict(label=entry['set_num']+'-Nozzle-0.2',manifest=entry['manifest']))
for job in jobs:
    source=Path(job['manifest']);data=json.loads(source.read_text());dest=output/job['label']
    assert data['complete_requested_bom'] and data['requested_instances']==data['generated_instances']
    shutil.copytree(source.parent,dest)
    # Pre-final background jobs get the final standard layer/type wrappers.
    # Toolpath XYZ/E is reused verbatim; the actual move scan runs again.
    for plate in data['plates']:
        path=dest/plate['file'];assert p.sha(path.read_bytes())==plate['actual_gcode']['sha256']
        lines=path.read_text().splitlines();body=[];active=False
        for line in lines:
            if line.startswith(';LAYER:'):active=True
            if not active or line.strip()=='PRINT_END':continue
            if line.startswith(('APPLY_TYPE ','LAYER_MARK',';LAYER_CHANGE')):continue
            body.append(line)
        raw=dest/'publication.raw';raw.write_text(';LAYER_COUNT:%d\n'%plate['actual_gcode']['layers']+'\n'.join(body)+'\n')
        plate['actual_gcode']=p.wrap_gcode(raw,path,data['settings'],plate['instances']);raw.unlink()
    data['publication_wrapper_sha256']=p.PRODUCER_SHA
    (dest/'manifest.json').write_text(json.dumps(data,indent=2)+'\n')
    # Attribution was retained in every LDraw provenance record even in the
    # first production jobs, and is rendered readably here for ALL jobs.
    notice=['# Model attribution','',
            'Rigid placement, single body-color rendering, support generation and slicing are modifications.',
            'Original licenses remain; no endorsement implied.',
            'https://creativecommons.org/licenses/by/4.0/',
            'https://creativecommons.org/licenses/by/2.0/',
            'https://creativecommons.org/licenses/by-nc-sa/4.0/',
            'https://creativecommons.org/publicdomain/zero/1.0/','']
    seen=set()
    for row in data['rows']:
        g=row['geometry']
        if 'source' in g:
            for dep,info in g['source']['dependencies'].items():
                if info['url'] in seen:continue
                seen.add(info['url']);notice+=['## '+dep,info['url']]+info.get('notices',[])+['']
        else:notice+=['## '+row['id'],g.get('attribution','thall72'),g['license'],g.get('url','See supplied-source attribution below'),g['sha256'],'']
    notice+=['Supplied CC0 STL sources by thall72:',
        'https://www.printables.com/model/452260-lego-compatible-32607dat-plate-1-x-1-round-with-3-',
        'https://www.printables.com/model/982872-lego-compatible-93061dat-arm-skeleton-with-vertica']
    (dest/'ATTRIBUTION.md').write_text('\n'.join(notice)+'\n')
    # Logs and local engine paths are diagnostics, not portable print inputs.
    for file in dest.glob('*.slicer.txt'):file.unlink()
    for file in dest.glob('*.request.json'):file.unlink()
    records.append(dict(job=job['label'],parts=data['requested_instances'],rows=len(data['rows']),plates=len(data['plates']),
       nozzle=data['settings']['nozzle'],layer_h=data['settings']['layer_h'],bed=data['settings']['bed'],
       actual_gcode=[dict(file=x['file'],**x['actual_gcode']) for x in data['plates']],
       geometry=[dict(id=r['id'],source=r['geometry'].get('kind'),sha256=r['geometry'].get('sha256')) for r in data['rows']],
       complete_requested_bom=True,physical_fit_verified=False))
readme='''# Praxis-Druckdateien .106 — Beispielprofil, kein Autostart

**Bett 0..220 x 0..220 mm, Z bis 250 mm, PLA, 1.75-mm-Filament.**
Diese Dateien wurden nicht aus Ihrer live verbundenen Druckerkonfiguration
abgeleitet. Vor Verwendung Druckraum und die im Ordnernamen angegebene
physische Duese pruefen. Bei abweichender Maschine ueber den neuen LCD-Pfad
oder die beigefuegte Software mit korrekten Maschinenwerten neu erzeugen.

Jede Datei in einem Job genau einmal drucken. Dateiname/Manifest geben die
Rebrickable-Farbe vor. Farbwechsel geschehen zwischen Dateien, nicht
unbeaufsichtigt im Druck. SuppliedParts-Nozzle-0.2/-0.4/-0.6 sind ALTERNATIVEN,
nicht drei gleichzeitig benoetigte Exemplare.

Alle Mengen eines enthaltenen Jobs sind erzeugt. Kein Nachweis einer
vollstaendigen Sammlung aller61 Sets. Micro Orchid6569161-1 ist vollstaendig
als Praxis-Stueckliste39 Teile/7 Platten enthalten. Minifig LP:9 Teile/3 Platten.
Andere Ordner sind jeweils vollstaendige erzeugte Jobs ihrer vorhandenen BOM.
Eine Stueckliste ist keine bebilderte Set-Aufbauanleitung oder Montagefreigabe.

Bett-/Modellstuetzen und Brim nach dem Abkuehlen entfernen, insbesondere in
Bohrungen, Gelenken und Kupplungen. Anschliessend Passprobe. Quellmassstab
unveraendert, keine absichtliche Bohrungsfuellung oder Passungsoffsets. Sehr
kleine Details koennen fehlen; Dekor ist einfarbig. 0.2mm fuer Feinteile empfohlen.
STL fuer Nacharbeit enthalten; keine physische Druck-/Passungs-/Montageabnahme.

MINIFIG: thall72, Printables457913, CC-BY-NC-SA4.0. Nur nichtkommerziell,
Namensnennung und ShareAlike fuer abgeleitete Modelle. KEINE GPL-Umlizenzierung.
LDraw-Flächen: CC-BY gemaess den Autoren-/Lizenznotizen in jeder ATTRIBUTION.md
und manifest.json. Gelieferte32607/93061-STL: thall72, CC0. Softwarelizenz und
Modelllizenzen sind getrennt. Keine Marken-/Herstellerfreigabe behauptet.
'''
(output/'README-FIRST.md').write_text(readme)
(output/'jobs.json').write_text(json.dumps(records,indent=2)+'\n')
(E/'actual-production.json').write_text(json.dumps(dict(schema='r2-practical-delivery/1',jobs=records,
    complete_generated_jobs=len(records),actual_gcode_files=sum(r['plates']for r in records),
    all_catalogue_sets_complete=False,physical_fit_verified=False),indent=2)+'\n')
(E/'set-progress.json').write_text(json.dumps(progress,indent=2)+'\n')
for name in ('targeted','config','golden','golden-update','tasks'):
    (E/(name+'.txt.xz')).write_bytes(lzma.compress((L/(name+'.txt')).read_bytes(),preset=9))
name='klipper-e3-r2d2-PRAXIS-DRUCKDATEIEN-2026-11-30.106.zip';archive=ROOT/name
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for f in sorted(output.rglob('*')):
        if f.is_file():z.write(f,'R2-Praxis-106/'+str(f.relative_to(output)))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for f in output.rglob('*'):
        if f.is_file():assert z.read('R2-Praxis-106/'+str(f.relative_to(output)))==f.read_bytes()
(archive.with_name(name+'.sha256')).write_text(p.sha(archive.read_bytes())+'  '+name+'\n')
(E/'print-archive.json').write_text(json.dumps(dict(file=name,bytes=archive.stat().st_size,sha256=p.sha(archive.read_bytes()),
     every_payload_byte_and_crc_verified=True,not_software_source_archive=True,jobs=len(records)),indent=2)+'\n')
print(len(records),'complete jobs',sum(r['plates']for r in records),'G-codes',archive.stat().st_size,'bytes')
