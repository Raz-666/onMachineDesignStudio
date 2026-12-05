"""Losslessly compact only finished-phase .95 metadata, retaining every byte."""
from common import *
import sys
names={'prepare':['golden-stamp-proof','pdf-build-results','pdf-stamps','producer-menu-equality','macro-scope-fidelity','reuse-prepare'],'dual':['dual-environment-results','native-dual-logs-index','reuse-dual']}[sys.argv[1]]
for name in names:
 p=E/(name+'.json');raw=p.read_bytes();q=E/(name+'.json.meta.xz');q.write_bytes(lzma.compress(raw,preset=9));assert lzma.decompress(q.read_bytes())==raw;p.unlink()
print('All metadata bytes retained and roundtripped',flush=True)
