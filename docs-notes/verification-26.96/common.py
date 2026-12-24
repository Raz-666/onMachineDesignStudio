"""Reuse .95 helpers with explicit .96 output directory, version and baseline."""
from pathlib import Path
import hashlib
_p=Path(__file__).resolve().parent.parent/'verification-26.95/common.py'
_b=_p.read_bytes();assert hashlib.sha256(_b).hexdigest()=='0d131354669d4648a5d90213cae04a203d1d07d473402c84c6e08adbdcee9f9c'
_s=_b.decode().replace('releases/material95','releases/priority96').replace('verification-26.95','verification-26.96').replace('68dc56b1423b118bdc384880d55f99336280b56c','8479ced353af71841ad2a93d9805dc8a483a37ea').replace("VERSION='2026-11-30.95'","VERSION='2026-11-30.96'")
exec(compile(_s,str(_p),'exec'))
