"""Restore complete .101 logs from the hash-fixed shared .87 baseline.
Usage: python restore-log.py 6 NEW_OUTPUT
       python restore-log.py macro-initial.txt NEW_OUTPUT
"""
from common import *
import sys,re

def restore_named(name):
 assert name=='macro-initial.txt'or re.fullmatch(r'workflow-0[1-8]\.txt',name)
 d=json.loads(lzma.decompress((E/(name+'.delta.xz')).read_bytes()))
 baseline='workflow-06.txt'if name=='macro-initial.txt'else name
 base=(ROOT/'docs-notes/verification-26.87'/(baseline+'.gz')).read_bytes()
 assert sha(base)==d['base_gzip_sha256']
 lines=gzip.decompress(base).decode().splitlines(keepends=True)
 raw=''.join(op if isinstance(op,str)else ''.join(lines[op[0]:op[1]])for op in d['ops']).encode()
 assert len(raw)==d['bytes']and sha(raw)==d['sha256'];return raw

def restore(number):return restore_named('workflow-%02d.txt'%number)
if __name__=='__main__':
 raw=restore(int(sys.argv[1]))if sys.argv[1].isdigit()else restore_named(sys.argv[1])
 with Path(sys.argv[2]).open('xb')as f:f.write(raw)
