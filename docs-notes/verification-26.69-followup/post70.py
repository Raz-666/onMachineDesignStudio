import sys,subprocess,json
from pathlib import Path
out=Path('releases/post70');out.mkdir(exist_ok=True);rows=[]
for name in ['test_release49_bricks_gcode.py','test_release50_bricks_orientation.py','test_release51_bricks_support.py','test_release52_bricks_whole_job.py','test_release53_bricks_printing.py','test_release54_bricks_boundaries.py','test_release55_bricks_foundation.py','test_release56_bricks_seams.py','test_release57_bricks_junctions.py','test_release58_bricks_removal.py','test_release59_bricks_evidence.py','test_release60_bricks_hatch.py','test_release61_bricks_wall_anchors.py','test_release62_bricks_support_anchors.py','test_release63_botanicals_scope.py','test_release63_bricks_edge_index.py','test_release64_bricks_overlay_budget.py','test_release65_bricks_component_overlays.py','test_release68_bricks_interfaces.py','test_release68_bricks_hole_overlays.py','test_release69_bricks_source_reference.py','test_release70_bricks_disjoint_unions.py','test_review_bundle.py','r165_doc_check.py','r166_template_check.py','r142_spell_lint.py']:
 with (out/(name+'.txt')).open('w')as log:p=subprocess.run([sys.executable,'tools/'+name],stdout=log,stderr=subprocess.STDOUT)
 rows.append(dict(suite=name,exit_code=p.returncode));(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(name,p.returncode,flush=True)
sys.exit(any(r['exit_code']for r in rows))
