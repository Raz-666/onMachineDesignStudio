import json,hashlib,subprocess
from pathlib import Path
records=[]
for label,root in [('26.70 geometry baseline','actual72-production-baseline-shapely18'),('new mesh identity fix','actual72-production-shapely18')]:
 root=Path('releases')/root/'original-30093'
 reports=list(root.rglob('pruefung.json'));assert len(reports)==1
 data=json.loads(reports[0].read_text());failures=data['failures']
 assert len(failures)==1 and failures[0]['part']=='30093'
 assert failures[0]['detail']=='Bricks: freier Ueberhang ohne zwei Anker - Supports noch nicht erzeugt'
 assert not list(root.rglob('*.gcode'))
 records.append(dict(version=label,source_report=str(reports[0]),source_report_sha256=hashlib.sha256(reports[0].read_bytes()).hexdigest(),failures=failures,emitted_gcode_files=0))
for name in ['r2_bricks_mesh_seams.py','r2_bricks_source_check.py']:
 raw=subprocess.check_output(['git','show','dd83f1e:tools/'+name]);assert raw==Path('releases/mesh72-baseline',name).read_bytes()
for path in Path('tools').glob('r2_bricks*.py'):
 if path.name not in ['r2_bricks_mesh_seams.py','r2_bricks_source_check.py']:
  assert path.read_bytes()==subprocess.check_output(['git','show','dd83f1e:'+str(path)])
flower=json.loads(Path('releases/actual72-flower-production-shapely18-proof.json').read_text())
assert sum(p['checked_body_centerline_segments']for p in flower['independent_proofs'])==8908
assert all(p['outside_segments']==0 for p in flower['independent_proofs'])
result=dict(shapely_version='1.8.5.post1',current_shapely_version='2.2.0',all_compatibility_jobs_passed=False,
    original_30093_complete_production_shapely18='BLOCKED before and after fix; same support guard; no gcode',
    baseline_ref='dd83f1ef8c1533ec545bc6c9c110fd71a2543c85',baseline_geometry_modules_authenticated=True,
    remaining_geometry_modules_identical_to_baseline=True,legacy_engine_diff_release_stamp_only=True,
    original_24866_complete_production_shapely18=dict(quantity=4,actual_body_segments=8908,outside=0,pass_=True),
    unit_mesh_identity_tests_shapely18='8/8 PASS',baseline_and_new_30093=records,
    note='Earlier Shapely1.8 disjoint union operand replay/13 unit cases were NOT complete 30093 production proof. No support threshold relaxed; not a new resolved Orchid set or physical result.')
Path('releases/mesh72-compat-check.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS classification only: 30093 production Shapely1.8 BLOCKED both baseline and new; actual24866 Shapely1.8 PASS. Not all compatibility jobs pass.')
