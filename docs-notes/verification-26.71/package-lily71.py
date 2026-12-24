import pathlib,json,hashlib,zipfile,csv,io,shutil,sys,subprocess
R=pathlib.Path.cwd()
source_ref=subprocess.check_output(['git','rev-parse','--verify',sys.argv[1]+'^{commit}'],text=True).strip()
for p in [*pathlib.Path('tools').glob('r2_bricks*.py'),pathlib.Path('tools/r2_postproc.py')]:
 assert p.read_bytes()==subprocess.check_output(['git','show',source_ref+':'+str(p)])
out=R/'releases/micro-peace-lily-6614217-1-26.71-nozzle-0.3mm';out.mkdir(exist_ok=False)
src=R/'releases/set-proof72-lily/6614217-1/6614217-1/Bricks/OriginalGcode-V0001'
m=json.loads((src/'manifest.json').read_text());check=json.loads((R/'releases/set72-lily-independent-check.json').read_text())
assert check['complete_original_inventory_gcode'] and check['outside_body_centerlines']==0
assert len(m['plates'])==15 and sum(int(p['quantity'])for p in m['parts'])==46
assert m['quantity_check']['exact'] and m['quantity_check']['generated_instances']==46
assert not m['autostart'] and m['settings']['nozzle']==.3
assert set(p['file'] for p in m['plates'])==set(p['file']for p in check['proofs'])
for plate in m['plates']:
 data=(src/plate['file']).read_bytes();assert hashlib.sha256(data).hexdigest()==plate['gcode_sha256']
 assert data.splitlines()[0]==b'; R2-GEN core R2-2026-11-26.71 (R285)'
 assert next(p for p in check['proofs']if p['file']==plate['file'])['gcode_sha256']==plate['gcode_sha256']
for p in src.iterdir():
 if p.suffix=='.gcode' or p.name=='manifest.json':shutil.copy2(p,out/p.name)
shutil.copy2(R/'releases/set72-lily-independent-check.json',out/'independent-check.json')
colors={r['id']:r['name']for r in csv.DictReader((R/'.cache/inventory63/colors.csv').open())}
with (out/'STUECKLISTE.csv').open('w',newline='')as f:
 w=csv.writer(f);w.writerow(['original_part','color_id','color_name','quantity']);w.writerows((p['id'],p['color'],colors[str(p['color'])],p['quantity'])for p in m['parts'])
text='''# Micro Peace Lily 6614217-1 – vollständiges Originalinventar als G-Code

## STOP: Voraussetzung ist eine tatsächlich montierte 0,3-mm-Düse

Nicht mit unverändertem 0,4-mm-Druckerprofil starten! Vorher die physische Düse
wechseln und die passende Klipper-/Filamentkonfiguration sowie sichere
Druckergrenzen selbst prüfen. Keine automatische Installation oder Druckstart.
PLA, 1,75-mm-Filament, Referenzbett 220 × 220 mm, Z-Grenze 250 mm.
Angeforderte Schichthöhe 0,2 mm; tatsächliche Schichten stehen im Manifest.
Das Manifest nennt auch Geschwindigkeit und Beschleunigung. Gerät, Firmware,
Start-/Endsequenz, Temperatur und Materialtauglichkeit vor dem Druck prüfen.

Alle 16 Originalpositionen / 46 Exemplare sind in den 15 Dateien enthalten.
Originalfarben und Mengen stehen in STUECKLISTE.csv. Farben je Druckdatei:

| Platte | Datei | Original-Farb-ID / Name |
|---|---|---|
'''
for i,p in enumerate(m['plates'],1):
 fn=pathlib.Path(p['file']).name;text+=f"| {i} | `{fn}` | {p['requested_color']} / {colors[str(p['requested_color'])]} |\n"
text+='''
Jede Datei separat drucken, die angegebene Filamentfarbe vorher manuell laden.
Innerhalb der Dateien sind keine weiteren Filamentwechsel vorgesehen. Die
Dateinamen enthalten Farb- und Plattennummer. Die tatsächlich erforderliche
Kühlung/Haftung am Gerät prüfen. Stützen vorsichtig entfernen; keine Original-
geometrie abschleifen oder skalieren, um fehlende Passung zu kaschieren.
Für den Zusammenbau die Bauanleitung des Originalsets verwenden. Hier wird
keine ungetestete Ersatz-Montageanleitung erfunden.

## Nachweis und Grenzen

15 tatsächliche finale Dateihashes, Originalquellen, IDs/Farben/Mengen und alle
{body_count} ganzen Bauteil-Bahnmittellinien unabhängig geprüft: 0 außerhalb der
Originalreferenz ohne Abstandstoleranz. Stützen und Brim sind getrennt davon.
Der Beleg liegt in independent-check.json, der vollständige Erzeugungsbeleg
im manifest.json. SHA256SUMS.txt bindet alle gelieferten Dateien.

Nur für 53451 ausdrücklich genehmigt: eindeutige gegenüberliegende Randkanten
bis 0,013 mm, tatsächliche Originalpunktverschiebung maximal 0,0065 mm. Für
alle anderen Teile bleiben 0,01 mm. Keine Skalierung, keine Ersatzteile,
keine hinzugefügten/gelöschten Originaldreiecke.

KEINE physische Druck-, Passungs-, Stützenentfernungs- oder Montageabnahme!
Die Mittellinienprüfung ist kein Nachweis des gesamten extrudierten Volumens.
Dieses vollständige Druckinventar ist nicht die Behauptung eines bereits
physisch aufgebauten Sets. Alle übrigen Botanicals bleiben offen.

Quell-Freeze: {source_ref}. Geometrie-Fix e0e4b59 plus neue Release-Stempel.
Neuer vollständiger .71-Druckauftrag; NICHT bytegleich zum alten .69-Paket.
Das alte Archiv bleibt unverändert. Schlussprüfung erst nach finaler
Chargenzusammenführung, einschließlich erneuter Originalquellhash-Prüfung.
'''
text=text.replace('{body_count}',str(check['actual_whole_body_centerlines'])).replace('{source_ref}',source_ref)
(out/'BITTE-ZUERST-LESEN.md').write_text(text)
hashes=[]
for p in sorted(out.iterdir()):
 if p.is_file()and p.name!='SHA256SUMS.txt':hashes.append(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}')
(out/'SHA256SUMS.txt').write_text('\n'.join(hashes)+'\n')
zpath=R/(out.name+'.zip')
assert not zpath.exists() and not zpath.with_suffix('.zip.sha256').exists()
with zipfile.ZipFile(zpath,'x',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(out.iterdir()):
  zi=zipfile.ZipInfo(out.name+'/'+p.name,(2026,11,30,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;zi.external_attr=0o100644<<16;z.writestr(zi,p.read_bytes())
with zipfile.ZipFile(zpath)as z:assert z.testzip()is None;assert len(z.namelist())==20
sha=hashlib.sha256(zpath.read_bytes()).hexdigest();zpath.with_suffix('.zip.sha256').open('x').write(sha+'  '+zpath.name+'\n');print(zpath.name,zpath.stat().st_size,sha)
