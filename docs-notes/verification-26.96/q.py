"""Execute complete SHA-fixed qualification source, retained losslessly in the evidence pool."""
import hashlib,lzma
from evidence import read
_source=lzma.decompress(read('q-source.py.xz'))
assert hashlib.sha256(_source).hexdigest()=='ee1877106530d0e79e1e72ac93a0a4c1c2e4cb32c0f5bf57659441f929228324'
exec(compile(_source,__file__,'exec'))
