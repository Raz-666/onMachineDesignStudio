"""Re-run the new suite on the exact immutable package/CI source in both envs."""
from common import *
import subprocess,concurrent.futures
ref=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
def one(args):
 env,python=args;name='clear-final-'+env+'.txt'
 with (L/name).open('w')as f:r=subprocess.run([python,'tools/test_release96_clear_overrides.py'],stdout=f,stderr=subprocess.STDOUT)
 raw=(L/name).read_bytes();assert r.returncode==0 and b'Ran 14 tests'in raw and raw.rstrip().endswith(b'OK');store(name);return dict(environment=env,methods=14,exit_code=0,log_sha256=sha(raw))
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as p:rows=list(p.map(one,[('default',str(ROOT/'.venv/bin/python')),('shapely18',str(ROOT/'.cache/venv18/bin/python'))]))
jsonfile('clear-suite-final-source.json',dict(source_ref=ref,results=rows));print('Exact frozen source: new suite 14/14 in both environments PASS',flush=True)
