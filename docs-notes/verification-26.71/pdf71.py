import sys,subprocess,json,time
from pathlib import Path
out=Path('releases/pdf71');out.mkdir(exist_ok=True);rows=[]
for p in sorted(Path('tools').glob('make_*_pdf.py')):
 start=time.monotonic()
 with (out/(p.name+'.txt')).open('w')as log:r=subprocess.run([sys.executable,str(p)],stdout=log,stderr=subprocess.STDOUT)
 rows.append(dict(builder=p.name,rc=r.returncode,seconds=round(time.monotonic()-start,2)))
 (out/'results.json').write_text(json.dumps(rows,indent=2)+'\n');print(p.name,r.returncode,flush=True)
sys.exit(any(r['rc']for r in rows))
