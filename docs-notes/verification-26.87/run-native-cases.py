#!/usr/bin/env python3
"""Rebuild structured synthetic current-state evidence; no physical extrusion."""
from pathlib import Path
import json,sys,tempfile
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
from test_release89_live_retraction import Rig,install,historical,FIELDS
rows=[]
for key,(native,value)in FIELDS.items():
    with tempfile.TemporaryDirectory()as d:
        r=Rig(d);fr=install(r);before=fr.get_status(0)
        r.cmd('SET_LIVE_RETRACTION '+key+'='+str(value));after=fr.get_status(0)
        assert after==dict(before,**{native:value})
        calls=[p for n,p in r.events if n=='SET_RETRACTION_BASE']
        assert calls==[{native.upper():str(value)}]
        r.cmd('G10\nG11')
        rows.append(dict(case='single_field',input={key:value},before=before,after=after,native_calls=calls,emitted_relative_e_feed=[dict(E=float(m['E']),F=float(m['F']))for m in r.moves]))
with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);historical(r)
    try:r.cmd('SET_LIVE_RETRACTION LENGTH=2 SPEED=0')
    except r.g.error:pass
    else:raise AssertionError('expected native exception')
    assert fr.retract_length==2 and r.p['gcode_macro _STATE']['ret_spd']==0
    rows.append(dict(case='historical_partial_effect_despite_error',native=fr.get_status(0),ram_speed=r.p['gcode_macro _STATE']['ret_spd']))
with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);fr.is_retracted=True;r.cmd('SET_LIVE_RETRACTION')
    assert fr.is_retracted and not any(n=='SET_RETRACTION_BASE'for n,p in r.events)
    rows.append(dict(case='read_only_query_preserves_retracted',is_retracted=fr.is_retracted,messages=[p['MSG']for n,p in r.events if n=='RESPOND']))
output={'pinned_original_handlers':True,'synthetic_recording_only':True,'physical_extrusion_verified':False,'cases':rows}
(root/'docs-notes/verification-26.87/native-handler-cases.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
print('6 structured native-handler cases PASS; synthetic recording only')
