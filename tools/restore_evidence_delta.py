#!/usr/bin/env python3
"""Restore exact original XZ evidence from a lossless shared-base descriptor.
Usage: python tools/restore_evidence_delta.py DESCRIPTOR [NEW_OUTPUT]
No log truncation/reformatting; base, raw output AND original XZ hashes checked.
"""
from pathlib import Path
import difflib,gzip,hashlib,json,lzma,sys,tarfile,io
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def restore(path):
 d=json.loads(lzma.decompress(Path(path).read_bytes()));base=(ROOT/d['base']).read_bytes();assert sha(base)==d['base_sha256'];
 if 'base_member' in d:
  with tarfile.open(fileobj=io.BytesIO(lzma.decompress(base)))as t:source=t.extractfile(d['base_member']).read()
 else:source=gzip.decompress(base)
 lines=source.decode().splitlines(keepends=True);parts=[]
 for op in d['ops']:
  if isinstance(op,str):parts.append(op)
  else:
   assert len(op)==2 and all(type(n)is int for n in op)and 0<=op[0]<=op[1]<=len(lines);parts.append(''.join(lines[op[0]:op[1]]))
 raw=''.join(parts).encode();assert len(raw)==d['raw_bytes']and sha(raw)==d['raw_sha256'];blob=lzma.compress(raw,preset=9);assert len(blob)==d['original_bytes']and sha(blob)==d['original_sha256'];return blob
if __name__=='__main__':
 blob=restore(sys.argv[1])
 if len(sys.argv)>2:
  with Path(sys.argv[2]).open('xb')as f:f.write(blob)
 print('Original XZ reconstructed: %d bytes, SHA256 %s'%(len(blob),sha(blob)))
