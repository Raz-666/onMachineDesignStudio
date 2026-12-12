"""Assert complete bounded .100 qualification; never infer physical or SD provenance."""
from common import *
import subprocess,sys

def load(name):return json.loads((E/(name+'.json')).read_text())
source=(L/'source-ref').read_text().strip();assert source==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
w=load('workflow-results');ci=load('github-source-ci');a=load('archive-validation');d=load('dual-environment-results');r=load('complete-review-proof');rep=load('reproducible-archive');pr=load('pr-source-tree')
assert pr['pr_tree_equals_source']and pr['source_ref']==source
assert w['source_ref']==ci['source_ref']==ci['head_sha']==a['source_ref']==rep['source_ref']==source
assert len(w['steps'])==8 and all(x['exit_code']==0 for x in w['steps'])and ci['status']=='completed'and ci['conclusion']=='success'
assert len(d)==2 and all(x['total_methods']==470 for x in d)
for row in d:
 assert len(row['results'])==28 and all(x['exit_code']==0 for x in row['results'])
 assert next(x['methods']for x in row['results']if x['suite']=='flow-context')==25
spec=importlib.util.spec_from_file_location('restore100',E/'restore-log.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
for i in range(1,9):assert m.restore(i)==(L/('workflow-%02d.txt'%i)).read_bytes()
logs={i:(L/('workflow-%02d.txt'%i)).read_text()for i in (4,6,8)}
assert '2085/2085 passed'in logs[6]and '23/23'in logs[6]and '82 files checked, 0 FAIL'in logs[6]and '481 checks, 0 FAIL'in logs[4]and '224 runs, 237 files checked, 0 FAIL'in logs[8]
assert r['two_complete_review_archives_byte_identical']and r['all_source_bytes_compared']and rep['bytes_identical'];assert len(load('pdf-stamps'))==len(load('pdf-build-results'))==28
sys.path.insert(0,str(ROOT/'tools'));from restore_evidence_delta import restore
preserved=[]
for version in ('80','81'):
 f='docs-notes/verification-26.'+version+'/workflow-06.txt.gz';blob=restore(ROOT/(f+'.delta.xz'));assert blob==subprocess.check_output(['git','show',BASE+':'+f]);ledger=str(Path(f).parent/'SHA256SUMS');assert (ROOT/ledger).read_bytes()==subprocess.check_output(['git','show',BASE+':'+ledger]);preserved.append(dict(file=f,original_bytes=len(blob),sha256=sha(blob),exact_original_git_blob=True,old_ledger_unchanged=True))
# Retain both diagnosed initial failures, not just the final green attempt.
initial=json.loads(lzma.decompress((E/'first-workflow-06-failure.txt.delta.xz').read_bytes()))
base=(ROOT/'docs-notes/verification-26.87/workflow-06.txt.gz').read_bytes();assert sha(base)==initial['base_gzip_sha256']
lines=gzip.decompress(base).decode().splitlines(keepends=True)
raw=''.join(op if isinstance(op,str)else ''.join(lines[op[0]:op[1]])for op in initial['ops']).encode()
assert sha(raw)==initial['sha256']and len(raw)==initial['bytes']and raw==(L/'first-workflow-06-failure.txt').read_bytes()
assert b'2083/2085 passed'in raw
assert b'FAILED (failures=5, errors=1)'in lzma.decompress((E/'first-workflow-02-failure.txt.xz').read_bytes())
changed=subprocess.check_output(['git','diff','--name-only',source],text=True).splitlines();assert all(x.startswith('docs-notes/verification-26.100/')for x in changed),changed
jsonfile('summary.json',dict(source_ref=source,github_source_ci=ci,pr_source_tree=pr,archive=a,two_complete_product_zips_byte_equal=True,all_8_local_workflow_blocks_exit_zero=True,all_complete_workflow_logs_byte_roundtripped=True,tests_per_environment=470,shapely={x['environment']:x['shapely']for x in d},new_context_suite_methods=25,complete_native_dual_log_members=56,macro_checks='2085/2085',goldens=23,sweep_checks=481,audited_files=82,megatest_runs=224,megatest_files=237,final_qualification_failures=0,initial_two_failures_preserved_and_diagnosed=True,pdf_builds_and_stamps=28,two_complete_review_archives_byte_equal=True,all_review_source_bytes_compared=True,review_limits_and_file_filter_unchanged=True,smooth_pa_retract_guards_preserved=True,manual_flow_calculation_context_guard=True,explicit_base_supported=True,manual_calculation_is_not_printed_job_provenance=True,all_16_live_pin_masks_retained=True,historical_material_switch_and_active_apply_reproduced=True,temp_iron_context_complete=False,physical_context_detection=False,storage_transactions=False,master_complete=False,historical_evidence=preserved,historical_zips_unchanged=True,physical_assembled_sets_verified=0))
p=E/'README.md';p.write_text(p.read_text()+'\nAbschluss: 470 Methoden je Umgebung, 56 vollstaendige Logs; alle acht lokalen\nBloecke exit 0, exakte Quell-CI completed/success, 2085 Makros, 23 Goldens,\n28 PDFs. Zahlen/Hashes: summary.json und SHA256SUMS. Kein Gesamtabschluss.\n')
files=sorted(p for p in E.iterdir()if p.is_file()and p.name!='SHA256SUMS');(E/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n'for p in files));print('All bounded .100 completion assertions PASS',flush=True)
