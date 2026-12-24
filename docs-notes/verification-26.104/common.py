"""Release .104 qualification helpers; run scripts from repository root."""
from pathlib import Path
import gzip,lzma,json,hashlib,difflib,importlib.util
ROOT=Path.cwd();L=ROOT/'releases/writers104';E=ROOT/'docs-notes/verification-26.104';L.mkdir(parents=True,exist_ok=True)
BASE='a09aecdc0844884e39f568838d5758ebbfaaae56';VERSION='2026-11-30.104'
def sha(b):return hashlib.sha256(b).hexdigest()
def store(name):(E/(name+'.xz')).write_bytes(lzma.compress((L/name).read_bytes(),preset=9))
def jsonfile(name,obj):(E/name).write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False)+'\n')
def delta(number):
 name='workflow-%02d.txt'%number;raw=(L/name).read_bytes();base=(ROOT/'docs-notes/verification-26.87'/(name+'.gz')).read_bytes();a=gzip.decompress(base).decode().splitlines(keepends=True);b=raw.decode().splitlines(keepends=True);ops=[]
 for tag,i,j,k,m in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
  if tag=='equal':ops.append([i,j])
  elif tag in ('insert','replace'):ops.append(''.join(b[k:m]))
 data=dict(base_gzip_sha256=sha(base),sha256=sha(raw),bytes=len(raw),ops=ops);(E/(name+'.delta.xz')).write_bytes(lzma.compress(json.dumps(data,separators=(',',':'),ensure_ascii=False).encode(),preset=9))
 spec=importlib.util.spec_from_file_location('restore_log',E/'restore-log.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);assert mod.restore(number)==raw
 return dict(log=name+'.delta.xz',complete_bytes=len(raw),sha256=sha(raw),lossless_roundtrip=True)
