"""Exact bounded legacy-engine source diff, not a global geometry relaxation."""
from pathlib import Path
import subprocess,hashlib,json
BASE='926677c97f9111b6c03c32f08da17ecdc88ad214'

def verify():
    root=Path.cwd();rows=[]
    for name in ('r2_postproc.py','r2_postproc_next.py'):
        p=root/'tools'/name
        old=subprocess.check_output(['git','show',BASE+':tools/'+name]).decode()
        old=old.replace('R2-2026-11-30.104','R2-2026-11-30.105')
        old=old.replace('''                    _extra_nozzle = _gen_nozzle(directory)''','''                    if _extra_kind == 'blocks':
                        from r2_nozzle import configured_nozzle
                        _extra_nozzle = configured_nozzle(directory)
                    else:
                        _extra_nozzle = _gen_nozzle(directory)''')
        old=old.replace('''                    _runner259 = _tcst.plan_step_runner(_plan259,
                                                        bed=_bed259)''','''                    _chain_nozzle259 = .4
                    if any(s['tool'] == 'blocks' for s in _plan259['steps']):
                        from r2_nozzle import configured_nozzle
                        _chain_nozzle259 = configured_nozzle(directory)
                    _runner259 = _tcst.plan_step_runner(_plan259,
                                                        bed=_bed259, nozzle=_chain_nozzle259)''')
        assert old.encode()==p.read_bytes(),name
        rows.append(dict(file='tools/'+name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    assert (root/'tools/r2_postproc.py').read_bytes()==(root/'tools/r2_postproc_next.py').read_bytes()
    proof=dict(previous_ref=BASE,only_release_stamp_and_strict_blocks_host_nozzle_wiring_changed=True,engines=rows,
               all_legacy_generator_geometry_and_parser_bodies_byte_equal=True,no_unknown_nozzle_fallback_for_blocks=True)
    (root/'docs-notes/verification-26.105/engine-fidelity.json').write_text(json.dumps(proof,indent=2)+'\n')
    return proof

if __name__=='__main__':verify()
