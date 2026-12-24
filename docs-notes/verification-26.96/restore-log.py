"""Reuse immutable .95 evidence logic, rooted at this .96 directory."""
from pathlib import Path
import hashlib
_p=Path(__file__).resolve().parent.parent/'verification-26.95/restore-log.py'
_b=_p.read_bytes();assert hashlib.sha256(_b).hexdigest()=='9b48d3266dd510a2f26507e532b77497646f7084b830c2277af0a04ea3b14394'
exec(compile(_b,str(_p),'exec'))
