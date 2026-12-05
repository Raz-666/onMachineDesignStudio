#!/usr/bin/env python3
"""Structured synthetic native-handler evidence, never physical extrusion."""
from pathlib import Path
import json,sys,tempfile
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'tools'))
from test_release88_unretract_extra import Rig,install,historical
rows=[]
for value in (0.,.05,3.):
    with tempfile.TemporaryDirectory()as d:
        r=Rig(d);fr=install(r);before=fr.get_status(0)
        r.cmd('SET_UNRETRACT_EXTRA EXTRA='+str(value));r.cmd('G10\nG11')
        e=[dict(E=float(m['E']),F=float(m['F']))for m in r.moves]
        assert fr.unretract_extra_length==value and e==[dict(E=-.75,F=2100.),dict(E=round(.75+value,5),F=2400.)]
        rows.append(dict(case='corrected',input_extra=value,before=before,after=fr.get_status(0),saved=r.p['save_variables']['variables']['ov_unretract_extra'],mirrored=r.p['gcode_macro _STATE']['ret_unretx'],emitted_relative_e_feed=e,synthetic_recording_only=True,physical_extrusion_verified=False))
with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);historical(r);r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.05');r.cmd('G10\nG11')
    assert fr.unretract_extra_length==.08 and float(r.moves[-1]['E'])==.83
    rows.append(dict(case='historical_counter_witness',input_extra=.05,native_extra=fr.unretract_extra_length,saved=r.p['save_variables']['variables']['ov_unretract_extra'],emitted_g11_e=float(r.moves[-1]['E']),synthetic_recording_only=True,physical_extrusion_verified=False))
with tempfile.TemporaryDirectory()as d:
    r=Rig(d);fr=install(r);r.p['save_variables']['variables']['ov_unretract_extra']=2.5
    def fail(c):raise r.g.error('injected preference failure')
    r.register('SAVE_VARIABLE',fail,extended=True)
    try:r.cmd('SET_UNRETRACT_EXTRA EXTRA=0.05')
    except r.g.error:pass
    else:raise AssertionError('missing injected SAVE failure')
    start=len(r.events);r.cmd('SET_UNRETRACT_EXTRA');msg=[p['MSG']for n,p in r.events[start:]if n=='RESPOND']
    assert fr.unretract_extra_length==.05 and r.p['save_variables']['variables']['ov_unretract_extra']==2.5 and 'aktuell: 0.05'in msg[0]
    rows.append(dict(case='save_failure_not_device_disk_transaction',native_extra=fr.unretract_extra_length,old_saved=r.p['save_variables']['variables']['ov_unretract_extra'],query=msg,synthetic_recording_only=True,physical_extrusion_verified=False))
(root/'releases/unret86').mkdir(parents=True,exist_ok=True)
(root/'releases/unret86/native-handler-cases.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
print('5 structured native-handler cases PASS; synthetic recording only')
