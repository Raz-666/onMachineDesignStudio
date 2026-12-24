#!/usr/bin/env python3
"""Structured native recording evidence; not physical extrusion or print-start approval."""
from pathlib import Path
import json,sys,tempfile
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
from test_release91_apply_retraction import Rig,install,arm,historical,FIELDS
rows=[]
for mask in range(8):
    with tempfile.TemporaryDirectory()as d:
        r=Rig(d);fr=install(r);arm(r,mask);before=fr.get_status(0);fr.is_retracted=True
        r.cmd('_APPLY_OV_RETRACT');after=fr.get_status(0);selected={key:str(value)for bit,(key,pref,value)in enumerate(FIELDS)if mask&(1<<bit)}
        assert [p for n,p in r.events if n=='SET_RETRACTION_BASE']==([selected]if mask else[])
        assert fr.is_retracted==(mask==0)and after['unretract_extra_length']==.08
        rows.append(dict(case='armed_mask',mask=mask,before=before,after=after,retracted_after_apply=fr.is_retracted,native_calls=[p for n,p in r.events if n=='SET_RETRACTION_BASE']))
with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);historical(r);arm(r,0);fr.is_retracted=True;r.cmd('_APPLY_OV_RETRACT');assert not fr.is_retracted
    rows.append(dict(case='historical_noop_resets_retracted',retracted_before=True,retracted_after=fr.is_retracted))
(root/'docs-notes/verification-26.89/native-handler-cases.json').write_text(json.dumps(dict(synthetic_recording_only=True,physical_extrusion_verified=False,printstart_caller_priority_accepted=False,cases=rows),separators=(',',':'))+'\n')
print('9 structured native cases PASS; synthetic recording only')
