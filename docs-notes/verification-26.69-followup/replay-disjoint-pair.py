#!/usr/bin/env python3
"""Replay the actual failed support operands using the current guarded union."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from shapely import wkb
from r2_bricks_overlay_budget import SupportOverlays,coordinates,MAX_PAIR_COORDINATES

folder=Path(__file__).resolve().parent/'original-failed-overlay'
left,right=(wkb.loads((folder/name).read_bytes())for name in ('left.wkb','right.wkb'))
assert coordinates(left)*coordinates(right)>MAX_PAIR_COORDINATES
before=left.wkb,right.wkb
guard=SupportOverlays();result=guard.apply('union',left,right)
assert result.equals(left.union(right))
assert tuple(p.wkb for p in result.geoms)==before
assert (left.wkb,right.wkb)==before
assert guard.calls==0 and guard.disjoint_unions==1
assert guard.work==6406
print('PASS exact original failed union pair; every input ring unchanged; no native arrangement')
print(guard.receipt())
