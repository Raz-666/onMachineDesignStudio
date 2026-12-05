"""Reuse immutable .95 evidence logic, rooted at this .96 directory."""
from pathlib import Path
import hashlib
_p=Path(__file__).resolve().parent.parent/'verification-26.95/evidence.py'
_b=_p.read_bytes();assert hashlib.sha256(_b).hexdigest()=='a195a7ba8d9266bfe10c3025d4229c19dec2f8eb12a19822b6e2eb8269f93026'
exec(compile(_b,str(_p),'exec'))

# Concurrent qualification phases must never race archive replacement.
import fcntl
_original_pack=pack
def pack():
 p=HERE.parents[1]/'releases/priority96/.evidence.lock';p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w')as f:
  fcntl.flock(f,fcntl.LOCK_EX);return _original_pack()
