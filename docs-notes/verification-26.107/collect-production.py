"""Collect complete current jobs, retain .106 payload bytes, independently audit moves.

Only generated print data goes to ignored releases/. Separate full-source UPDATE
is built from the committed source ref. No partial set exported as a print job.
"""
from collections import Counter
import hashlib
import json
import lzma
from pathlib import Path
import shutil
import sys
import zipfile
sys.path.insert(0,'tools')
import r2_practical as p
from r2_practical_batch import read_snapshot,rows_key

E=Path('docs-notes/verification-26.107');L=Path('releases/practical107')
output=L/'print-package';output.mkdir(exist_ok=True)
_,snapshot=read_snapshot(E/'botanicals-snapshot.json.xz')
progress=json.loads(Path('releases/practical106/sets/progress.json').read_text())
# .106 already delivered full print jobs are preserved byte-for-byte.
jobs=[dict(label=folder.name,manifest=folder/'manifest.json')for folder in sorted(Path('releases/practical106/print-package').iterdir())if folder.is_dir()]
old_set_ids={'6569161-1','6614216-1','6614217-1','BLACKROSE-1','PINKROSE-1','REDROSE-1','30701-1'}
for result in progress['results']:
    if result['status']=='GENERATED' and result['set_num']not in old_set_ids:
        jobs.append(dict(label=result['set_num']+'-Nozzle-0.2',manifest=Path(result['manifest']),set_num=result['set_num']))
cosmos=sorted((L/'cosmos/BricksPractical').glob('Praxis-*/manifest.json'))
if cosmos and not any(j.get('set_num')=='11514-1'for j in jobs):
    jobs.append(dict(label='11514-1-Nozzle-0.2',manifest=cosmos[-1],set_num='11514-1'))
records=[];checks=[]
for job in jobs:
    source=job['manifest'];data=json.loads(source.read_text());dest=output/job['label']
    assert data['complete_requested_bom'] and data['requested_instances']==data['generated_instances']
    if job.get('set_num'):assert rows_key(data['rows'])==rows_key(snapshot['requested'][job['set_num']])
    expected=Counter((i,r['id'],str(r['color']))for i,r in enumerate(data['rows'])for _ in range(r['quantity']))
    actual=Counter();copies=set()
    shutil.copytree(source.parent,dest)
    for plate in data['plates']:
        path=dest/plate['file'];assert p.sha(path.read_bytes())==plate['actual_gcode']['sha256']
        for item in plate['instances']:
            key=(item['row'],item['row_copy']);assert key not in copies;copies.add(key)
            assert 1<=item['row_copy']<=data['rows'][item['row']]['quantity']
            assert str(item['color'])==str(plate['requested_color'])
            actual[item['row'],item['part'],str(item['color'])]+=1
        # Rebuild a private raw stream from actual moves and independently run
        # the current bed/finite/feedrate/extrusion/coverage/layer scanner.
        body=[];active=False
        for line in path.read_text().splitlines():
            if line.startswith(';LAYER:'):active=True
            if not active or line.strip()=='PRINT_END':continue
            if line.startswith(('APPLY_TYPE ','LAYER_MARK',';LAYER_CHANGE')):continue
            body.append(line)
        raw=dest/'verification.raw';raw.write_text(';LAYER_COUNT:%d\n'%plate['actual_gcode']['layers']+'\n'.join(body)+'\n')
        scanned=dest/'verification.gcode';proof=p.wrap_gcode(raw,scanned,data['settings'],plate['instances'])
        assert proof['extrusion_moves']==plate['actual_gcode']['extrusion_moves']
        assert proof['layers']==plate['actual_gcode']['layers']
        assert proof['instances_with_extrusion']==len(plate['instances'])
        checks.append(dict(job=job['label'],file=path.name,published_sha256=p.sha(path.read_bytes()),
                           actual_move_scan=proof,original_published_bytes_unchanged=True))
        raw.unlink();scanned.unlink()
    assert actual==expected and len(copies)==data['requested_instances']
    for file in dest.glob('*.slicer.txt'):file.unlink()
    for file in dest.glob('*.request.json'):file.unlink()
    records.append(dict(job=job['label'],set_num=job.get('set_num'),parts=data['requested_instances'],rows=len(data['rows']),
        plates=len(data['plates']),nozzle=data['settings']['nozzle'],layer_h=data['settings']['layer_h'],
        bed=data['settings']['bed'],complete_requested_bom=True,physical_fit_verified=False,
        actual_gcode=[dict(file=plate['file'],**plate['actual_gcode'])for plate in data['plates']]))
readme='''# Praxis-Druckdateien .107 — vollständige Jobs, nicht alle61 Sets

**Beispielprofil: Bett0..220×0..220mm, Z250mm, PLA1.75mm.** Vor Benutzung
reale Maschine/Düse prüfen. 0.2mm/0.12mm-Schichten bei neuen Setjobs;
SuppliedParts0.2/0.4/0.6 sind alternative Düsenprofile, keine drei Mengen.
Jede G-Code-Datei eines gewünschten Jobs genau einmal drucken. Farbe steht
im Dateinamen und Manifest. Farben zwischen Dateien bewusst wechseln.

Die bisherigen .106-Jobs bleiben bytegleich enthalten; neue vollständige Jobs
siehe jobs.json. 56 verfügbare Inventare sind NICHT56 fertige Drucksets.
Kein Autostart. Keine physische Druck-, Passungs- oder Montagefreigabe.
Stützen/Brim aus Bohrungen und Gelenken entfernen und Passprobe durchführen.
Quellmaßstab unverändert, kein Bohrungsoffset, kleine Details können fehlen.
Dekoration einfarbig. Praktische unbedruckte Basis-/Formalternativen sind im
jeweiligen Manifest markiert. Nicht als authentifizierte Originale ausgeben.

Lizenzen pro Job in ATTRIBUTION.md und manifest.json. LDraw CC-BY mit
Originalautoren, thall72-Paar32607/93061 CC0. Minifig LP neun Einzelteile:
thall72 Printables457913, CC-BY-NC-SA4.0, nichtkommerziell und ShareAlike.
Keine GPL-Umlizenzierung von Modellen. Keine Herstellerfreigabe behauptet.
'''
(output/'README-FIRST.md').write_text(readme)
(output/'jobs.json').write_text(json.dumps(records,indent=2)+'\n')
(E/'actual-production.json').write_text(json.dumps(dict(schema='r2-practical-delivery/1',jobs=records,
    complete_generated_jobs=len(records),actual_gcode_files=sum(r['plates']for r in records),
    available_inventories=56,catalogue_entries=61,all_catalogue_sets_complete=False,physical_fit_verified=False),indent=2)+'\n')
(E/'actual-move-scan.json.xz').write_bytes(lzma.compress((json.dumps(checks,indent=2)+'\n').encode(),preset=9))
(E/'set-progress.json').write_text(json.dumps(progress,indent=2)+'\n')
name='klipper-e3-r2d2-PRAXIS-DRUCKDATEIEN-2026-11-30.107.zip';archive=L/name
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
    for file in sorted(output.rglob('*')):
        if file.is_file():z.write(file,'R2-Praxis-107/'+str(file.relative_to(output)))
with zipfile.ZipFile(archive)as z:
    assert z.testzip()is None
    for file in output.rglob('*'):
        if file.is_file():assert z.read('R2-Praxis-107/'+str(file.relative_to(output)))==file.read_bytes()
archive.with_name(name+'.sha256').write_text(p.sha(archive.read_bytes())+'  '+name+'\n')
(E/'print-archive.json').write_text(json.dumps(dict(file=name,workspace_path=str(archive),bytes=archive.stat().st_size,
    sha256=p.sha(archive.read_bytes()),every_payload_byte_and_crc_verified=True,actual_moves_rescanned=True,
    previous_print_job_bytes_preserved=True,not_software_source_archive=True,jobs=len(records)),indent=2)+'\n')
print(len(records),'complete jobs',sum(r['plates']for r in records),'G-codes',archive.stat().st_size,'bytes',flush=True)
