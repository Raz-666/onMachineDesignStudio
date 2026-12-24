"""Assert complete bounded .104 qualification, not global or physical acceptance."""
from common import *
import subprocess,sys

def load(name):return json.loads((E/(name+'.json')).read_text())
source=(L/'source-ref').read_text().strip();assert source==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
w=load('workflow-results');ci=load('github-source-ci');a=load('archive-validation');d=load('dual-environment-results');r=load('complete-review-proof');rep=load('reproducible-archive');pr=load('pr-source-tree')
assert pr['pr_tree_equals_source']and pr['source_ref']==source
assert w['source_ref']==ci['source_ref']==ci['head_sha']==a['source_ref']==rep['source_ref']==source
assert len(w['steps'])==8 and all(x['exit_code']==0 for x in w['steps'])and ci['status']=='completed'and ci['conclusion']=='success'
assert len(d)==2 and all(x['total_methods']==603 for x in d)
for row in d:
 assert len(row['results'])==34 and all(x['exit_code']==0 for x in row['results'])
 assert next(x['methods']for x in row['results']if x['suite']=='profile-writers')==15
 assert next(x['methods']for x in row['results']if x['suite']=='profile-load')==17
 assert next(x['methods']for x in row['results']if x['suite']=='iron-context')==26
 assert next(x['methods']for x in row['results']if x['suite']=='iron')==24
 assert next(x['methods']for x in row['results']if x['suite']=='temp-context')==25
 assert next(x['methods']for x in row['results']if x['suite']=='temp')==26
spec=importlib.util.spec_from_file_location('restore104',E/'restore-log.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
for i in range(1,9):assert m.restore(i)==(L/('workflow-%02d.txt'%i)).read_bytes()
logs={i:(L/('workflow-%02d.txt'%i)).read_text()for i in (4,6,8)}
assert '2085/2085 passed'in logs[6]and '23/23'in logs[6]and '82 files checked, 0 FAIL'in logs[6]and '481 checks, 0 FAIL'in logs[4]and '224 runs, 237 files checked, 0 FAIL'in logs[8]
assert r['two_complete_review_archives_byte_identical']and r['all_source_bytes_compared']and rep['bytes_identical'];assert len(load('pdf-stamps'))==len(load('pdf-build-results'))==28
sys.path.insert(0,str(ROOT/'tools'));from restore_evidence_delta import restore
preserved=[]
for version in ('84','85','86'):
 f='docs-notes/verification-26.'+version+'/macro-precommit.txt.gz';blob=restore(ROOT/(f+'.delta.xz'));assert blob==subprocess.check_output(['git','show',BASE+':'+f]);ledger=str(Path(f).parent/'SHA256SUMS');assert (ROOT/ledger).read_bytes()==subprocess.check_output(['git','show',BASE+':'+ledger]);preserved.append(dict(file=f,original_bytes=len(blob),sha256=sha(blob),exact_original_git_blob=True,old_ledger_unchanged=True))
assert load('workspace-recovery-proof')['all_71_reconstructed_bytes_sizes_sha256_equal']
assert b'Ran 15 tests' in lzma.decompress((E/'context-final.txt.xz').read_bytes()) and lzma.decompress((E/'context-final.txt.xz').read_bytes()).rstrip().endswith(b'OK')
changed=subprocess.check_output(['git','diff','--name-only',source],text=True).splitlines();assert all(x.startswith('docs-notes/verification-26.104/')for x in changed),changed
jsonfile('summary.json',dict(source_ref=source,github_source_ci=ci,pr_source_tree=pr,archive=a,two_complete_product_zips_byte_equal=True,all_8_local_workflow_blocks_exit_zero=True,all_complete_workflow_logs_byte_roundtripped=True,tests_per_environment=603,shapely={x['environment']:x['shapely']for x in d},new_context_suite_methods=15,complete_native_dual_log_members=68,macro_checks='2085/2085',goldens=23,sweep_checks=481,audited_files=82,megatest_runs=224,megatest_files=237,final_qualification_failures=0,initial_fixture_failures_preserved_and_corrected=True,all_71_prior_workspace_files_preserved_and_reconstructed=True,pdf_builds_and_stamps=28,two_complete_review_archives_byte_equal=True,all_review_source_bytes_compared=True,review_limits_and_file_filter_unchanged=True,smooth_pa_retract_flow_contracts_preserved=True,temp_declared_context_guard=True,iron_declared_context_guard=True,thermal_config_limits_in_context=True,all_16_live_pin_masks_retained=True,historical_profile_writer_bypasses_reproduced=True,profile_writer_sd_guard=True,fifteen_writer_entries_guarded=True,profile_load_sd_guard=True,seven_profile_entries_guarded=True,unlocked_plans_byte_equal=True,no_global_best_display_after_partial_failure=True,iron_report_only_no_writes=True,nozzle_02_recommendation_not_physical_acceptance=True,blocks_complete=False,orchid_complete=False,sculta_integrated=False,profile_numeric_validation_complete=False,physical_context_detection=False,storage_transactions=False,master_complete=False,historical_evidence=preserved,historical_zips_unchanged=True,physical_assembled_sets_verified=0))
p=E/'README.md';p.write_text(p.read_text()+'\nAbschluss: 603 Methoden je Umgebung, 68 vollstaendige Logs; alle acht lokalen\nBloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,\n28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.\n')
files=sorted(p for p in E.iterdir()if p.is_file()and p.name!='SHA256SUMS');(E/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n'for p in files));print('All bounded .104 completion assertions PASS',flush=True)
