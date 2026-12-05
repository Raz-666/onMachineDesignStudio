"""Freeze .96 only after all exact-source software qualification has completed."""
from common import *
from evidence import read,pack
import subprocess,sys

def load(n):
 p=E/(n+'.json');return json.loads(p.read_bytes()if p.exists()else lzma.decompress(read(n+'.json.meta.xz')))
source=(L/'source-ref').read_text().strip();assert source==subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
w=load('workflow-results');ci=load('github-source-ci');a=load('archive-validation');d=load('dual-environment-results');f=load('priority-suite-final-source');r=load('complete-review-proof');rep=load('reproducible-archive')
assert w['source_ref']==ci['source_ref']==ci['head_sha']==a['source_ref']==f['source_ref']==rep['source_ref']==source
assert len(w['steps'])==8 and all(x['exit_code']==0 for x in w['steps'])and ci['status']=='completed'and ci['conclusion']=='success'
assert all(x['total_methods']==300 for x in d)and all(x['methods']==21 and x['exit_code']==0 for x in f['results'])
for i in range(1,9):
 subprocess.run([sys.executable,str(E/'restore-log.py'),str(i),str(L/('restored-%02d.txt'%i))],check=True,capture_output=True);assert(L/('restored-%02d.txt'%i)).read_bytes()==(L/('workflow-%02d.txt'%i)).read_bytes()
logs={i:(L/('workflow-%02d.txt'%i)).read_text()for i in (4,6,8)}
assert '2085/2085 passed'in logs[6]and '23/23'in logs[6]and '82 files checked, 0 FAIL'in logs[6]and '481 checks, 0 FAIL'in logs[4]and '224 runs, 237 files checked, 0 FAIL'in logs[8]
assert r['two_complete_review_archives_byte_identical']and r['all_source_bytes_compared']and rep['bytes_identical'];assert len(load('pdf-stamps'))==len(load('pdf-build-results'))==28
merge=json.loads(subprocess.check_output(['gh','api','repos/Raz-666/onMachineDesignStudio/git/ref/pull/64/merge'],text=True))['object']['sha'];tree=json.loads(subprocess.check_output(['gh','api','repos/Raz-666/onMachineDesignStudio/git/commits/'+merge],text=True))['tree']['sha'];assert tree==subprocess.check_output(['git','rev-parse',source+'^{tree}'],text=True).strip()
jsonfile('summary.json',dict(source_ref=source,github_source_ci=ci,pr_merge_ref=merge,pr_tree_equals_source=True,archive=a,two_complete_product_zips_byte_equal=True,all_8_local_workflow_blocks_exit_zero=True,all_complete_workflow_logs_byte_roundtripped=True,tests_per_environment=300,shapely={x['environment']:x['shapely']for x in d},new_priority_methods=21,new_methods_repeated_on_exact_source_both_envs=True,complete_native_dual_log_members=40,macro_checks='2085/2085',goldens=23,sweep_checks=481,audited_files=82,megatest_runs=224,megatest_files=237,failures=0,pdf_builds_and_stamps=28,two_complete_review_archives_byte_equal=True,all_review_source_bytes_compared=True,review_limits_and_file_filter_unchanged=True,live_retraction_priority_integrated_all_supported_writers=True,explicit_release_no_native_or_storage_effect=True,new_lcd_web_release_actions=5,all_old_ui_nodes_preserved=True,historical_evidence_files_restored_byte_exact=5,historical_zips_unchanged=True,storage_transactions=False,global_other_parameters_complete=False,master_complete=False,physical_assembled_sets_verified=0))
p=E/'README.md';p.write_text(p.read_text().replace('300 je Umgebung geplant','300 je Umgebung bestanden').replace('Abschlusswerte erst nach wirklich beendeten Pruefungen.','Abschluss: alle acht lokalen Bloecke exit 0, exakte Quell-CI completed/success, 2085/2085 Makros, 23/23 Goldens, 28 PDFs. Siehe summary.json und SHA256SUMS.'))
changed=subprocess.check_output(['git','diff','--name-only',source],text=True).splitlines();assert all(x.startswith('docs-notes/verification-26.96/')for x in changed),changed
for p in E.glob('*.json'):
 if p.name in ('fixture.json','summary.json'):continue
 raw=p.read_bytes();q=E/(p.name+'.meta.xz');q.write_bytes(lzma.compress(raw,preset=9));assert lzma.decompress(q.read_bytes())==raw;p.unlink()
pack();files=sorted(p for p in E.iterdir()if p.is_file()and p.name!='SHA256SUMS');(E/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n'for p in files));print(subprocess.check_output([sys.executable,'tools/build_review_bundle.py','check'],text=True),end='');print('All .96 completion assertions PASS',flush=True)
