#!/usr/bin/env python3
"""Structured synthetic native-handler evidence; never physical extrusion."""
from pathlib import Path
import json,sys,tempfile
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
from test_release90_retraction_interceptor import Rig,install,historical
rows=[]
for mask in range(8):
    with tempfile.TemporaryDirectory()as d:
        r=Rig(d);fr=install(r);r.p['gcode_macro _STATE']['mode']='printing';sv=r.p['save_variables']['variables']
        for bit,(pref,val)in enumerate((('ov_retract_len',1.2),('ov_retract_speed',25.),('ov_unretract_speed',28.))):sv[pref+'_on']=bool(mask&(1<<bit));sv[pref]=val
        before=fr.get_status(0);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05');after=fr.get_status(0);r.cmd('G10\nG11')
        assert after['unretract_extra_length']==.05
        assert after['unretract_speed']==(28. if mask&4 else before['unretract_speed'])
        rows.append(dict(case='override_mask',mask=mask,before=before,after=after,native_calls=[p for n,p in r.events if n=='SET_RETRACTION_BASE'],emitted_relative_e_feed=[dict(E=float(m['E']),F=float(m['F']))for m in r.moves]))
with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);historical(r);r.cmd('SET_RETRACTION UNRETRACT_EXTRA_LENGTH=0.05');assert fr.unretract_extra_length==.08
    rows.append(dict(case='historical_extra_lost',requested_extra=.05,actual_extra=fr.unretract_extra_length))
(root/'docs-notes/verification-26.88/native-handler-cases.json').write_text(json.dumps(dict(synthetic_recording_only=True,physical_extrusion_verified=False,cases=rows),separators=(',',':'))+'\n')
print('9 structured native-handler cases PASS; synthetic recording only')
