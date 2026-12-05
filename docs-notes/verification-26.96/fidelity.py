"""Execute complete SHA-fixed qualification source, retained losslessly in the evidence pool."""
import hashlib,lzma
from evidence import read
_source=lzma.decompress(read('fidelity-source.py.xz'))
assert hashlib.sha256(_source).hexdigest()=='57e5a4061a34a7a7619c75ff5a899b16f42277a9c66fdbb979d1c87a5ac8321e'
exec(compile(_source,__file__,'exec'))
