#!/usr/bin/env python3
"""Restore a COMPLETE workflow log from its lossless .87-based delta (stdlib).
Usage: python restore-log.py 6 /path/to/workflow-06.txt
Both immutable base bytes and full reconstructed bytes are SHA256-checked.
"""
import argparse
import gzip
import hashlib
import json
import lzma
from pathlib import Path

HERE=Path(__file__).resolve().parent
from evidence import read

def restore(number):
    name='workflow-%02d.txt'%number
    data=json.loads(lzma.decompress(read(name+'.delta.xz')))
    base=HERE.parent/'verification-26.87'/(name+'.gz')
    raw=base.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==data['base_gzip_sha256']
    lines=gzip.decompress(raw).decode('utf-8').splitlines(keepends=True)
    pieces=[]
    for op in data['ops']:
        if isinstance(op,str):pieces.append(op)
        else:
            assert len(op)==2 and all(type(n)is int for n in op) and 0<=op[0]<=op[1]<=len(lines)
            pieces.append(''.join(lines[op[0]:op[1]]))
    raw=''.join(pieces).encode('utf-8')
    assert len(raw)==data['bytes'] and hashlib.sha256(raw).hexdigest()==data['sha256']
    return raw

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('number',type=int,choices=range(1,9));p.add_argument('output',type=Path)
    a=p.parse_args();data=restore(a.number)
    with a.output.open('xb')as f:f.write(data)
    print('Restored %d bytes; base and output SHA256 PASS'%len(data))
