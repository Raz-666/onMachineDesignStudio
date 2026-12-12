import json,subprocess,sys
from pathlib import Path
out=Path('releases/release70-gates');out.mkdir(exist_ok=True)
names=['test_release36_names.py','test_release40_catalogues.py']+[p.name for p in sorted(Path('tools').glob('test_release*_*.py'))if any(p.name.startswith('test_release%d_'%n)for n in range(47,72))]
names += ['test_review_bundle.py','test_calibration_and_pause_guards.py','test_release39_calibration_feedback.py','test_release41_flow_plan.py','test_release42_flow_queue.py','test_release43_flow_sd.py','test_override_flow_regressions.py','config_validator.py','macro_render_test.py','r81_golden_check.py','r165_doc_check.py','r166_template_check.py','r142_spell_lint.py','r197_gen_sweep.py','r232_preset_audit.py','r91_simulate.py','audit_sweep.py']
results=[]
for name in names:
 with (out/(name+'.txt')).open('w')as log:run=subprocess.run([sys.executable,'tools/'+name],stdout=log,stderr=subprocess.STDOUT)
 results.append(dict(suite=name,exit_code=run.returncode));(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
 print(name,run.returncode,flush=True)
sys.exit(any(r['exit_code']for r in results))
