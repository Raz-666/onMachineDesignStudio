#!/usr/bin/env python3
"""Two native recordings, no installed-firmware or physical-print claim."""
import json,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
from test_release92_drive_profile import Rig,install
rows=[]
for typ,length,speed in (('DIRECT',.6,40),('BOWDEN',4.5,30)):
 with tempfile.TemporaryDirectory()as d:
  r=Rig(d);fr=install(r);r.p['save_variables']['variables'].update(zh_on=True,zh_height=.7)
  before=fr.get_status(0);r.cmd('SET_EXTRUDER_DRIVE TYPE='+typ+'\nG10\nG11')
  assert [float(m['E'])for m in r.moves]==[-length,round(length+.08,5)]
  assert [int(m['F'])for m in r.moves]==[speed*60]*2
  rows.append(dict(preset=typ,before=before,after=fr.get_status(0),native_calls=[p for n,p in r.events if n=='SET_RETRACTION_BASE'],e_words=[m['E']for m in r.moves],feed_words=[m['F']for m in r.moves],saved=r.p['save_variables']['variables']))
(root/'docs-notes/verification-26.90/native-handler-cases.json').write_text(json.dumps(dict(synthetic_recording_only=True,physical_extrusion_verified=False,global_priority_accepted=False,cases=rows),separators=(',',':'))+'\n')
print('2 preset recordings PASS; E/feed words not physical extrusion')
