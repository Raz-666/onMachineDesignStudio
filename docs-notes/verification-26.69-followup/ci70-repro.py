import pathlib,re,subprocess,sys,json
s=pathlib.Path('.github/workflows/tests.yml').read_text().split('      - name: Host voice and imported generator contracts',1)[1].split('      - name:',1)[0]
out=pathlib.Path('releases/ci70-repro');out.mkdir(exist_ok=True);rows=[]
for script in re.findall(r'python3 (tools/\S+\.py)',s):
 with (out/(pathlib.Path(script).name+'.txt')).open('w')as log:
  p=subprocess.run([sys.executable,script],stdout=log,stderr=subprocess.STDOUT)
 rows.append(dict(script=script,exit_code=p.returncode));print(script,p.returncode,flush=True);(out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
sys.exit(any(r['exit_code']for r in rows))
