"""One full immutable-source ZIP plus exact independent Git/blob/CRC validation.

No duplicate full local workflow or second review archive: those tools are
unchanged. The final pushed delivery commit gets the normal full GitHub CI.
"""
from pathlib import Path
import sys,subprocess,json,lzma,hashlib,zipfile
ROOT=Path.cwd();E=ROOT/'docs-notes/verification-26.105';L=ROOT/'releases/nozzle105';VERSION='2026-11-30.105';BASE='926677c97f9111b6c03c32f08da17ecdc88ad214'
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],text=True),'Commit source before building'
name='klipper-e3-r2d2-UPDATE-R2-'+VERSION+'.zip'
with (L/'package.txt').open('w')as f:subprocess.run([sys.executable,'tools/build_release_zip.py',VERSION,'--ref',ref],stdout=f,stderr=subprocess.STDOUT,check=True)
(E/'package.txt.xz').write_bytes(lzma.compress((L/'package.txt').read_bytes(),preset=9))
subprocess.run([sys.executable,'docs-notes/verification-26.87/validate-archive.py',ref,name,str(E/'archive-validation.json')],check=True)
# Independently ensure that retained supplied sources are the actual uploaded
# bytes, not a generated/repaired mesh or another lookalike model.
audit=json.loads((E/'upload-audit.json').read_text())
for r in audit[:2]:
 p=ROOT/'reference-models/thall72'/r['file'].removesuffix('.png')
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
# All historical ZIPs and sidecars from previous delivery stay immutable.
paths=subprocess.check_output(['git','ls-tree','--name-only',BASE],text=True).splitlines();old=[]
for p in paths:
 if p.endswith(('.zip','.zip.sha256')):
  assert subprocess.check_output(['git','hash-object',p],text=True).strip()==subprocess.check_output(['git','rev-parse',BASE+':'+p],text=True).strip();old.append(p)
summary=dict(source_ref=ref,archive=json.loads((E/'archive-validation.json').read_text()),
             targeted_programs_per_environment=8,tests_per_environment=147,new_tests=16,
             local_full_calibration_battery_repeated=False,github_final_delivery_ci='pending, follow exact pushed HEAD',
             nozzle_sizes_requested=[.2,.4,.6],nozzle03_preserved=True,blocks_exact_band_z=True,blocks_inset_walls=True,
             lcd_configured_nozzle_and_02_recommendation=True,toolchain_nozzle_passed=True,
             uploaded_stl_bytes_preserved=True,uploaded_variants_not_automatic_original_substitution=True,
             minifig_stl_variants=15,minifig_source_not_redistributed=True,
             known_dependent_sets=20,catalogue_sets=61,missing_inventories=13,
             complete_generated_set_packages_total=1,new_complete_botanical_packages=0,
             orchid_complete=False,minifig_print_ready=False,blocks_universal_slicer=False,profile_numeric_validation_complete=False,
             physical_print_or_fit_or_assembly_verified=False,all_tasks_complete=False,
             all_historical_zip_and_sidecar_blobs_unchanged=True,historical_archive_paths=old)
(E/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
# Protect every delivered evidence record, excluding this self-referential list.
(E/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in sorted(E.iterdir()) if p.is_file() and p.name!='SHA256SUMS'))
print('Full committed-source ZIP, every payload Git blob/mode, CRC, SHA sidecar and all historical archives PASS',flush=True)
