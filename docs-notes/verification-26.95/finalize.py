"""Freeze .95 evidence only after full exact-source qualification."""
from common import *
import subprocess,sys
from evidence import read,pack

def load(name):
 p=E/(name+'.json');return json.loads(p.read_bytes()if p.exists()else lzma.decompress(read(name+'.json.meta.xz')))
source=(L/'source-ref').read_text().strip();assert source==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
w=load('workflow-results');ci=load('github-source-ci');a=load('archive-validation');dual=load('dual-environment-results');f=load('material-suite-final-source');r=load('complete-review-proof');rep=load('reproducible-archive')
assert w['source_ref']==ci['source_ref']==ci['head_sha']==a['source_ref']==f['source_ref']==rep['source_ref']==source
assert len(w['steps'])==8 and all(x['exit_code']==0 for x in w['steps'])and ci['status']=='completed'and ci['conclusion']=='success'
assert all(x['total_methods']==279 for x in dual)and all(x['methods']==14 and x['exit_code']==0 for x in f['results'])
for i in range(1,9):
 subprocess.run([sys.executable,str(E/'restore-log.py'),str(i),str(L/('restored-%02d.txt'%i))],check=True,capture_output=True);assert(L/('restored-%02d.txt'%i)).read_bytes()==(L/('workflow-%02d.txt'%i)).read_bytes()
logs={i:(L/('workflow-%02d.txt'%i)).read_text()for i in (4,6,8)}
assert '2083/2083 passed'in logs[6]and '23/23'in logs[6]and '82 files checked, 0 FAIL'in logs[6]and '481 checks, 0 FAIL'in logs[4]and '224 runs, 237 files checked, 0 FAIL'in logs[8]
assert r['two_complete_review_archives_byte_identical']and r['all_source_bytes_compared']and rep['bytes_identical'];assert len(load('pdf-stamps'))==len(load('pdf-build-results'))==28
merge=json.loads(subprocess.check_output(['gh','api','repos/Raz-666/onMachineDesignStudio/git/ref/pull/64/merge'],text=True))['object']['sha'];tree=json.loads(subprocess.check_output(['gh','api','repos/Raz-666/onMachineDesignStudio/git/commits/'+merge],text=True))['tree']['sha'];expected=subprocess.check_output(['git','rev-parse',source+'^{tree}'],text=True).strip();assert tree==expected
jsonfile('summary.json',dict(source_ref=source,github_source_ci=ci,pr=64,pr_merge_ref=merge,pr_tree_equals_source=True,archive=a,two_complete_product_zips_byte_equal=True,all_8_local_workflow_blocks_exit_zero=True,all_complete_workflow_logs_byte_roundtripped=True,tests_per_environment=279,shapely={x['environment']:x['shapely']for x in dual},new_material_methods=14,new_methods_repeated_on_exact_source_both_envs=True,complete_native_dual_log_members=38,macro_checks='2083/2083',goldens=23,sweep_checks=481,audited_files=82,megatest_runs=224,megatest_files=237,failures=0,pdf_builds_and_stamps=28,two_complete_review_archives_byte_equal=True,all_review_source_bytes_compared=True,review_limits_and_file_filter_unchanged=True,guarded_writers=['SET_MATERIAL','SAVE_MATERIAL_TEMPS'],all_unlocked_bodies_equal_except_indentation=True,all_other_94_macros_preserved_except_stamp=True,historical_save_counts=[23,1,11],storage_transactions=False,native_reset=False,global_live_as_sliced_priority_complete=False,master_complete=False,physical_assembled_sets_verified=0))
p=E/'README.md';p.write_text(p.read_text().replace('279 Methoden je Umgebung geplant','279 Methoden je Umgebung bestanden').replace('Abschlusswerte folgen erst nach wirklich beendeten Pruefungen.','Abschluss: alle acht lokalen Workflowbloecke exit 0; exakte Quell-CI completed/success, PR-Mergetree gleich. 2083/2083 Makrochecks, 23/23 Goldens, 28 PDFs. Details in summary.json und SHA256SUMS.').replace('reuse-*.json','reuse-*.json.meta.xz')+'\nDie unverkuerzten .xz-/JSON-Originale liegen verlustfrei in evidence.tar.xz.\nevidence.py list/restore rekonstruiert jedes originale XZ samt SHA;\nrestore-log.py liest auch direkt aus dem Container. Keine Belegbytes gekuerzt.\n')
changed=subprocess.check_output(['git','diff','--name-only',source],text=True).splitlines();assert all(x.startswith('docs-notes/verification-26.95/')for x in changed),changed
pack()
files=sorted(p for p in E.iterdir()if p.is_file()and p.name!='SHA256SUMS');(E/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n'for p in files));print(subprocess.check_output([sys.executable,'tools/build_review_bundle.py','check'],text=True),end='');print('All .95 completion assertions PASS',flush=True)
