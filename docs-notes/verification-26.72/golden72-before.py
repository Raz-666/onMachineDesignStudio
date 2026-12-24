import sys,tempfile,json
from pathlib import Path
sys.path.insert(0,'tools')
import r81_golden_check as golden
import r2_postproc as engine
engine.POSTPROC_RELEASE='R2-2026-11-26.71'
with tempfile.TemporaryDirectory()as tmp:
 golden.build_fixtures(tmp);results=golden.run_battery(engine,tmp)
 assert len(results)==23
 for name,(md5,summary)in results.items():
  assert md5==golden.REF_MD5[name],name
  ref=golden.REF_SUMMARY[name]
  assert {k:v for k,v in summary.items()if k in ref}==ref,name
print('PASS23/23 .71 frozen bytes+summaries reproduced; only POSTPROC_RELEASE reset in memory; no geometry or motion golden relaxed')
