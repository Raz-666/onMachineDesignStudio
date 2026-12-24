"""Execute complete SHA-fixed qualification source, retained losslessly in the evidence pool."""
import hashlib,lzma
from evidence import read
_source=lzma.decompress(read('finalize-source.py.xz'))
assert hashlib.sha256(_source).hexdigest()=='5e2c4f1d7427772ef770b767c8b5ec8ea04982cf52c04e2bb837e48b41c5cbce'
exec(compile(_source,__file__,'exec'))
