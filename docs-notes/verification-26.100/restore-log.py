"""Restore complete .100 workflow log from hashed shared .87 baseline."""
from common import *
import sys

def restore(number):
 d=json.loads(lzma.decompress((E/('workflow-%02d.txt.delta.xz'%number)).read_bytes()))
 base=(ROOT/'docs-notes/verification-26.87'/('workflow-%02d.txt.gz'%number)).read_bytes()
 assert sha(base)==d['base_gzip_sha256']
 lines=gzip.decompress(base).decode().splitlines(keepends=True)
 raw=''.join(op if isinstance(op,str)else ''.join(lines[op[0]:op[1]])for op in d['ops']).encode()
 assert len(raw)==d['bytes']and sha(raw)==d['sha256'];return raw
if __name__=='__main__':
 with Path(sys.argv[2]).open('xb')as f:f.write(restore(int(sys.argv[1])))
