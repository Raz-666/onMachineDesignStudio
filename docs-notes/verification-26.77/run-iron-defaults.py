import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'tools')
from test_release79_iron_sd import artifact,Rig
import r2_iron_sd as iron

def join(self):
 self.thread.join(90)
 if self.thread.is_alive():raise AssertionError('Actual Iron SD worker exceeded 90s')
Rig.join=join
root=Path('releases/iron77/actual-iron').resolve();root.mkdir(exist_ok=True);rows=[]
for options in ({},{'cards':6,'base':3},{'cards':1,'base':2,'layer':.16,'depth':17.3,'f1':12.345,'s1':37.333}):
 s,req,raw,body=artifact(**options);path,_=iron.publish(root,s,req);r=Rig(root);r.start(path);r.body();r.finish()
 assert r.stats.state=='complete'and not r.f['active'],getattr(r.stats,'message',None)
 assert r.f['test_line']==s.cards and r.stats.current_layer==s.layers
 assert r.p['heater_bed']['target']==r.p['extruder']['target']==0
 assert r.p['toolhead']['minimum_cruise_ratio']==.37
 before=json.dumps(r.p['save_variables']['variables'],sort_keys=True)
 for i in range(1,int(s.cards)+1):r.cmd('IRON_SD_RESULT CARD=%d'%i)
 assert json.dumps(r.p['save_variables']['variables'],sort_keys=True)==before
 rows.append(dict(options=options,file=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),print_stats=r.stats.state,layers=r.stats.current_layer,measuring_cards=r.f['test_line'],stripe_rows_per_card=s.stripe_rows,actual_dispatched_moves=len(r.moves),result=r.p['save_variables']['variables']['iron_sd_result'],heaters_off=True,mcr_restored=.37,report_only=True,hardware_acceptance=False))
 (root/'receipt.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows[-1]),flush=True)
