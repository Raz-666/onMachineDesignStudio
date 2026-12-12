"""Lossless shared .95 evidence container; no original compressed byte is lost.
Usage: python evidence.py pack | list | restore NAME OUTPUT
Restores the exact original XZ, not a reformatted/reduced log or JSON.
"""
from pathlib import Path
import hashlib,io,json,lzma,sys,tarfile,subprocess
HERE=Path(__file__).resolve().parent;ARCHIVE=HERE/'evidence.tar.xz'
def sha(b):return hashlib.sha256(b).hexdigest()
def contents():
 if not ARCHIVE.exists():return {},{}
 with tarfile.open(fileobj=io.BytesIO(lzma.decompress(ARCHIVE.read_bytes())))as t:
  index=json.loads(t.extractfile('INDEX.json').read());data={name:t.extractfile(name).read()for name in index}
 for name,raw in data.items():assert sha(lzma.compress(raw,preset=9))==index[name]['sha256']
 return index,data
def read(name):
 p=HERE/name
 if p.exists():return p.read_bytes()
 index,data=contents();raw=lzma.compress(data[name],preset=9);assert len(raw)==index[name]['bytes']and sha(raw)==index[name]['sha256'];return raw
def pack():
 index,data=contents();originals={}
 for p in sorted(HERE.glob('*.xz')):
  if p==ARCHIVE:continue
  blob=p.read_bytes();raw=lzma.decompress(blob);assert lzma.compress(raw,preset=9)==blob
  if p.name in index:assert sha(blob)==index[p.name]['sha256']
  index[p.name]=dict(bytes=len(blob),sha256=sha(blob));data[p.name]=raw;originals[p.name]=blob
 b=io.BytesIO()
 with tarfile.open(fileobj=b,mode='w',format=tarfile.USTAR_FORMAT)as t:
  for name,raw in sorted(dict(data,**{'INDEX.json':json.dumps(index,separators=(',',':'),sort_keys=True).encode()}).items()):
   info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o644;t.addfile(info,io.BytesIO(raw))
 target=ARCHIVE.with_suffix('.pending');target.write_bytes(lzma.compress(b.getvalue(),preset=9));target.replace(ARCHIVE)
 check,restored=contents();assert check==index and restored==data
 for name,blob in originals.items():assert lzma.compress(restored[name],preset=9)==blob
 # Delete duplicate NEW .95 representations only after exact reconstruction.
 for name in originals:(HERE/name).unlink()
 # Keep the review path set accurate after replacing duplicate representations.
 subprocess.run(['git','add','--',str(HERE)],check=True)
 print('Retained %d complete originals, %d compressed bytes -> %d shared bytes; all original bytes reconstructed'%(len(index),sum(x['bytes']for x in index.values()),ARCHIVE.stat().st_size))
if __name__=='__main__':
 if sys.argv[1]=='pack':pack()
 elif sys.argv[1]=='list':print(json.dumps(contents()[0],indent=2))
 elif sys.argv[1]=='restore':
  with Path(sys.argv[3]).open('xb')as f:f.write(read(sys.argv[2]))
 else:raise SystemExit('pack | list | restore NAME OUTPUT')
