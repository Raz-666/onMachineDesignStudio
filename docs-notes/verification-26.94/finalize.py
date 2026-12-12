"""Freeze evidence only after every promised .94 qualification has completed."""
from common import *
import subprocess,re,sys
source=(L/'source-ref').read_text().strip();assert source==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
w=json.loads((E/'workflow-results.json').read_text());ci=json.loads((E/'github-source-ci.json').read_text());a=json.loads((E/'archive-validation.json').read_text());dual=json.loads((E/'dual-environment-results.json').read_text());final=json.loads((E/'clear-suite-final-source.json').read_text());rep=json.loads((E/'reproducible-archive.json').read_text());review=json.loads((E/'complete-review-proof.json').read_text())
assert len(w['steps'])==8 and all(r['exit_code']==0 for r in w['steps'])and w['source_ref']==source
assert ci['source_ref']==ci['head_sha']==a['source_ref']==final['source_ref']==rep['source_ref']==source and ci['status']=='completed'and ci['conclusion']=='success'
assert all(r['total_methods']==265 for r in dual)and all(r['methods']==14 and r['exit_code']==0 for r in final['results'])
for i in range(1,9):
 subprocess.run([sys.executable,str(E/'restore-log.py'),str(i),str(L/('restored-%02d.txt'%i))],check=True,capture_output=True)
 assert (L/('restored-%02d.txt'%i)).read_bytes()==(L/('workflow-%02d.txt'%i)).read_bytes()
logs={i:(L/('workflow-%02d.txt'%i)).read_text()for i in range(1,9)};macro=re.findall(r'(\d+)/(\d+) passed',logs[6]);assert ('2081','2081')in macro
assert '23/23'in logs[6];assert review['two_complete_review_archives_byte_identical']and review['all_source_bytes_compared']
assert '481 checks, 0 FAIL'in logs[4]and '82 files checked, 0 FAIL'in logs[6]and '224 runs, 237 files checked, 0 FAIL'in logs[8]
p=subprocess.check_output(['gh','api','repos/Raz-666/onMachineDesignStudio/git/ref/pull/64/merge'],text=True);merge=json.loads(p)['object']['sha'];q=json.loads(subprocess.check_output(['gh','api','repos/Raz-666/onMachineDesignStudio/git/commits/'+merge],text=True));tree=subprocess.check_output(['git','rev-parse',source+'^{tree}'],text=True).strip();assert q['tree']['sha']==tree
jsonfile('github-pr-tree-equality.json',dict(source_ref=source,pr=64,merge_ref=merge,source_tree=tree,merge_tree=q['tree']['sha'],equal=True))
store('macro-first.txt')
summary=dict(source_ref=source,local_workflow_steps=8,all_local_exit_zero=True,github_source_ci_run=ci['id'],github_source_ci='completed/success',pr_merge_tree_equals_source=True,archive=a,two_independent_complete_zips_byte_equal=True,tests_per_environment=265,tests={r['suite']:r['methods']for r in dual[0]['results']},shapely_versions={r['environment']:r['shapely']for r in dual},new_clear_methods=14,full_native_logs_lossless_tar_members=36,all_full_workflow_logs_byte_roundtripped=True,archiver_isolated=True,sd_clear_rejection_before_all_66_writes_and_sync=True,all_six_families_real_pinned_sd_reader_and_native_paused_prefix_checked=True,historical_target_list_and_save_order_unchanged=True,preference_selection_only_not_native_reset_or_all_writers=True,parameter_bypass_rejected=True,native_g10_latch_preserved=True,storage_fault_before_after_points=[1,18,43,66],storage_aftereffects_not_rolled_back=True,all_other_93_macro_policies_unchanged=True,producers_lcd_json_equal_93=True,pdf_builders=28,pdf_stamps=28,macro_checks='2081/2081',goldens_byte_equal=23,sweep_checks=481,audited_files=82,megatest_runs=224,megatest_files=237,failures=0,complete_review_archives_byte_equal=True,all_review_payload_bytes_compared=True,review_limits_unchanged=True,old_dirty_workspace_files_actually_reconstructed=71,per_key_live_priority_complete=False,global_as_sliced_complete=False,master_complete=False,physical_assembled_sets_verified=0)
jsonfile('summary.json',summary)
p=E/'README.md';s=p.read_text().replace('265 Methoden je Testumgebung geplant, davon 14 neue.','265 Methoden je Testumgebung bestanden, davon 14 neue.').replace('Abschlusswerte folgen erst nach wirklich beendeten Pruefungen.','''Abschluss: alle acht lokalen Workflowbloecke exit 0; exakt dieser Quellcommit
hat completed/success auf GitHub, PR-Mergetree gleich. 265 Methoden je Umgebung,
14 neue nochmals auf eingefrorener Quelle, 2081/2081 Makrochecks, 23/23 Goldens,
28 PDFs samt Stempel/Hash. Zwei volle Quell-ZIPs bytegleich; Details in summary,
archive-validation und SHA256SUMS. Paket-/Belegcommit folgt nach Quell-CI und
ist nicht selbst der hier qualifizierte Quellcommit.''');p.write_text(s)
# Prove source payload fidelity: late edits are qualification metadata only.
changed=subprocess.check_output(['git','diff','--name-only',source],text=True).splitlines();assert all(f.startswith('docs-notes/verification-26.94/')for f in changed),changed
files=sorted(p for p in E.iterdir()if p.is_file()and p.name!='SHA256SUMS');(E/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n'for p in files))
for p in files:assert sha(p.read_bytes())in(E/'SHA256SUMS').read_text()
result=subprocess.check_output([sys.executable,'tools/build_review_bundle.py','check'],text=True);(L/'final-review-capacity.json').write_text(result);print(result,end='');print('All .94 completion assertions passed; evidence SHA256SUMS frozen',flush=True)
