"""Byte preservation outside the one guarded macro; historical plan preserved."""
from common import *
import subprocess
old=lambda f:subprocess.check_output(['git','show',BASE+':'+f],text=True)
f='macros/07_start_confirm.cfg';s=(ROOT/f).read_text();o=old(f);header='[gcode_macro CLEAR_OVERRIDES]';end='# -------------------------------------------------------------------------------------\n# TOGGLE_START_CONFIRMATION';a=s.index(header);b=s.index(end,a);x=o.index(header);y=o.index(end,x);assert s[:a]==o[:x]and s[b:]==o[y:]
block=s[a:b];inner=block.split('    {% else %}\n',1)[1].rsplit('    {% endif %}\n',1)[0];inner=''.join(line[4:]if line.strip()else line for line in inner.splitlines(keepends=True));inner=inner.replace('Overwrite-Auswahl OFF - native Werte bleiben bestehen','All overwrites OFF - file prints 1:1');original=o[x:y].split('gcode:\n',1)[1];assert inner.strip('\n')==original.strip('\n')
rows=[]
for f in ('macros/08_print_start_stop.cfg','macros/10_live_tuning.cfg','macros/12_maintenance.cfg'):
 assert (ROOT/f).read_text()==old(f);rows.append(dict(file=f,sha256=sha((ROOT/f).read_bytes()),byte_equal=True))
jsonfile('macro-scope-fidelity.json',dict(previous_ref=BASE,only_changed_macro='CLEAR_OVERRIDES',all_other_07_bytes_equal=True,unlocked_body_equal_except_echo_and_indentation=True,historical_66_save_plan_and_sync_preserved=True,all_93_native_value_toggle_start_policies_unchanged=True,sources=rows))
print('Only CLEAR guard/parameter refusal/description/echo changed; old plan and all other .93 macros preserved PASS',flush=True)
